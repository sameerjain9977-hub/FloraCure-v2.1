"""FloraCure – Botanical Assistant Coordinator
Orchestrates safety guardrails, strict FloraCure-only grounding, tool execution,
provider routing (Gemini free-tier -> Ollama -> Offline RAG/DB), and citations.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from backend.app.agent.providers.quota import get_quota_tracker
from backend.app.agent.providers.router import AIProviderRouter
from backend.app.agent.rag import (
    RetrievedPassage,
    format_context,
    format_grounded_response,
    format_source_references,
    grounded_response_is_safe,
    requires_verified_evidence,
    retrieve,
)
from backend.app.agent.safety import attach_educational_disclaimer, check_safety_guardrails
from backend.app.agent.tools.registry import BOTANICAL_TOOLS_REGISTRY, execute_tool
from backend.app.core.config import settings

logger = logging.getLogger(__name__)

SYSTEM_INSTRUCTION = """You are FloraCure's AI Botanical & Horticultural Assistant.

Strict Grounding & Safety Rules:
1. EXCLUSIVE SOURCE POLICY: Answer ONLY using FloraCure's verified 60-species catalog tools, FloraCure plant pathology guidance tools, user scan tools, and retrieved FloraCure/approved RAG passages below.
2. NEVER use Google pretrained external knowledge, external websites, or outside facts. If relevant data is missing from the retrieved passages and tool results, state plainly that FloraCure's verified database does not contain enough information to answer reliably.
3. Available verified tools:
   - `search_herbs`: search plants by common name, scientific name, or family.
   - `get_herb_details`: look up taxonomy, traditional uses, and preparations.
   - `get_herb_safety_information`: check toxicity warnings, adverse interactions, and contraindications.
   - `search_plant_pathology`: look up plant disease symptoms, causes, and horticultural care.
   - `get_identification_history` & `get_identification_details`: inspect the current user's plant scans.
4. Distinguish traditional folk/Ayurvedic uses from established scientific clinical evidence.
5. Never diagnose human medical conditions, prescribe clinical dosages, or advise replacing prescribed medications.
6. Present scientific names in italics (e.g. *Ocimum tenuiflorum*).
7. For plant-health questions, cite retrieved passages using exact [SOURCE_ID:PASSAGE_ID] tags. Never invent citations, pathogens, or chemical dosages.
8. Plant image classification is not confirmed disease diagnosis.
"""

_PURE_GREETING_RE = re.compile(
    r"^(hi|hello|hey|good morning|good afternoon|good evening|thanks|thank you|who are you|what can you do)\b",
    re.IGNORECASE,
)


def _passages_to_citations(passages: List[RetrievedPassage]) -> List[Dict[str, Any]]:
    return [
        {
            "citation_id": p.citation_id,
            "source_id": p.source_id,
            "passage_id": p.passage_id,
            "title": p.title,
            "publisher": p.publisher,
            "url": p.url,
            "excerpt": p.text[:220] + ("..." if len(p.text) > 220 else ""),
            "score": round(p.score, 3),
        }
        for p in passages
    ]


def _tool_results_have_verified_match(records: List[Dict[str, Any]]) -> bool:
    for rec in records:
        res = rec.get("result") or {}
        if res.get("found") is True:
            return True
        if isinstance(res.get("count"), int) and res["count"] > 0:
            return True
        if res.get("scans"):
            return True
    return False


class BotanicalAssistant:
    """High-level botanical assistant coordinator."""

    def __init__(self, db: Session, user_id: str):
        self.db = db
        self.user_id = user_id
        self.router = AIProviderRouter(db=db)
        self.last_citations: List[Dict[str, Any]] = []

    def process_message(
        self,
        new_user_message: str,
        conversation_history: List[Dict[str, str]],
        preferred_provider: Optional[str] = None,
    ) -> Tuple[str, List[Dict[str, Any]], str]:
        """Process a user query through safety guardrails, RAG retrieval, tools, and providers."""
        self.last_citations = []
        tracker = get_quota_tracker()

        # 1. Safety Guardrail Check
        is_safe, refusal = check_safety_guardrails(new_user_message)
        if not is_safe and refusal:
            tracker.record_provider_use("guardrails")
            return refusal, [], "guardrails"

        # 2. Retrieve attributable FloraCure RAG passages
        retrieved_passages = retrieve(new_user_message)
        self.last_citations = _passages_to_citations(retrieved_passages)

        if not retrieved_passages and requires_verified_evidence(new_user_message):
            tracker.record_provider_use("rag", fallback_reason="Insufficient verified FloraCure evidence")
            return (
                "**Plant Health & Botanical Evidence Limitation:** FloraCure's verified database and "
                "approved knowledge base do not contain an attributable reference supporting a reliable answer "
                "to that plant-health or geographic distribution question. Please share the plant's exact catalog name "
                "and, for symptoms, which leaves are affected, watering conditions, and a clear photo.",
                [],
                "rag_insufficient_evidence",
            )

        # 3. Build conversation window
        max_context = settings.AI_MAX_CONTEXT_MESSAGES
        windowed_messages = (
            conversation_history[-max_context:]
            if len(conversation_history) > max_context
            else conversation_history[:]
        )
        windowed_messages.append({"role": "user", "content": new_user_message})

        tool_declarations = [
            {
                "name": name,
                "description": defn["description"],
                "parameters": defn["parameters"],
            }
            for name, defn in BOTANICAL_TOOLS_REGISTRY.items()
        ]

        tool_invocations_record: List[Dict[str, Any]] = []
        max_turns = max(2, int(settings.AI_MAX_TOOL_CALLS_PER_TURN))
        turn_count = 0
        current_messages = list(windowed_messages)
        final_text = ""
        active_provider = "unknown"
        system_prompt = SYSTEM_INSTRUCTION + "\n\n" + format_context(retrieved_passages)

        while turn_count < max_turns:
            turn_count += 1
            # Once tool results have been collected, turn off tools on synthesis pass
            # to prevent local lightweight models (e.g. Ollama qwen3.5:2b) from looping empty tool calls.
            pass_tools = None if tool_invocations_record or turn_count >= max_turns else tool_declarations

            response = self.router.generate(
                messages=current_messages,
                tools=pass_tools,
                system_prompt=system_prompt,
                preferred_provider=preferred_provider,
            )
            active_provider = response.provider_name

            if response.tool_calls:
                for tc in response.tool_calls:
                    logger.info("Executing assistant tool call: %s with %s", tc.tool_name, tc.arguments)
                    result = execute_tool(
                        tool_name=tc.tool_name,
                        args=tc.arguments,
                        db=self.db,
                        user_id=self.user_id,
                    )
                    tool_invocations_record.append({
                        "tool": tc.tool_name,
                        "args": tc.arguments,
                        "result": result,
                    })

                    if response.provider_name == "fallback" and tc.tool_name == "get_identification_history":
                        scans = result.get("scans", [])
                        if scans:
                            scan_lines = [
                                f"- **{s['predicted_label']}** (*{s.get('scientific_name', 'N/A')}*) — {s['confidence']*100:.1f}% confidence ({s['created_at'][:10]})"
                                for s in scans
                            ]
                            final_text = "Here are your recent plant identification scans:\n\n" + "\n".join(scan_lines)
                        else:
                            final_text = "You do not have any saved plant identification scans yet. Visit the Plant Identification Studio to scan a plant!"
                        break

                    current_messages.append({
                        "role": "tool",
                        "name": tc.tool_name,
                        "content": json.dumps(result),
                    })

                if response.provider_name == "fallback" and final_text:
                    break
                if response.content and response.content.strip():
                    final_text = response.content.strip()
                    break
                continue

            if response.content and response.content.strip():
                final_text = response.content.strip()
                break

        # 4. Grounding & Empty-Response Enforcement (Never emit external hallucinations)
        has_verified_grounding = bool(retrieved_passages) or _tool_results_have_verified_match(tool_invocations_record)
        query_lower = new_user_message.lower().strip()
        is_meta_or_greeting = bool(_PURE_GREETING_RE.match(query_lower)) or any(
            k in query_lower
            for k in (
                "how many plants",
                "model scope",
                "model limitation",
                "40 classes",
                "60 species",
                "vision model",
                "ai-identifiable",
            )
        )

        if not final_text:
            if retrieved_passages:
                final_text = format_grounded_response(retrieved_passages)
                active_provider = "rag"
            else:
                fb = self.router.fallback.generate(messages=windowed_messages)
                final_text = fb.content
                active_provider = "fallback"

        if (
            active_provider in ("gemini", "ollama")
            and not has_verified_grounding
            and not is_meta_or_greeting
        ):
            # Strict FloraCure-only rule: LLM must not rely on external pretrained facts
            fb = self.router.fallback.generate(messages=windowed_messages)
            final_text = fb.content
            active_provider = "fallback"

        if retrieved_passages:
            if requires_verified_evidence(new_user_message) and not grounded_response_is_safe(
                final_text, retrieved_passages
            ):
                logger.warning("Discarding uncited or ungrounded model output for plant-health response")
                final_text = format_grounded_response(retrieved_passages)
                active_provider = "rag"
                tracker.record_provider_use("rag", fallback_reason="Grounding gate fallback")
            references = format_source_references(retrieved_passages)
            if references and "**Retrieved references**" not in final_text:
                final_text = f"{final_text.rstrip()}\n\n**Retrieved references**\n{references}"

        final_response = attach_educational_disclaimer(final_text)
        return final_response, tool_invocations_record, active_provider
