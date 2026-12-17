"""FloraCure – Botanical Assistant Coordinator
Orchestrates guardrail checks, conversation history, safe tool calling, and provider routing.
"""

import json
import logging
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy.orm import Session

from backend.app.agent.providers.router import AIProviderRouter
from backend.app.agent.rag import (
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

SYSTEM_INSTRUCTION = """You are FloraCure's AI Botanical Assistant, an educational companion for exploring medicinal plants.

Core Directives:
1. Ground your answers in FloraCure's verified 60-species botanical database using the provided tools:
   - `search_herbs`: search plants by common name, scientific name, or family.
   - `get_herb_details`: look up botanical taxonomy, descriptions, traditional uses, and preparations.
   - `get_herb_safety_information`: check toxicity warnings, adverse interactions, and contraindications.
   - `get_identification_history` & `get_identification_details`: inspect the user's past plant scans.
2. Clearly distinguish traditional folk or Ayurvedic uses from established scientific clinical pharmacology.
3. Always highlight recorded safety precautions, warnings, and contraindications.
4. If a requested plant is not in FloraCure's database, state clearly that information is unavailable rather than fabricating details.
5. Never diagnose human medical conditions, prescribe clinical dosages, or advise using herbs to cure human diseases.
6. Present scientific names in italics (e.g. *Ocimum tenuiflorum*).
7. For plant-health questions, use only the retrieved extension evidence supplied below. Symptoms can have multiple causes; do not diagnose from one symptom. Ask for the plant, location, affected leaves, progression, watering, and photos when those details matter.
8. Do not invent scientific names, pathogens, pesticide or fertilizer rates, or treatment schedules. Give low-risk cultural steps only when supported by retrieved evidence. If evidence is insufficient, say so plainly.
9. Cite retrieved passages with their exact [SOURCE_ID:PASSAGE_ID]. Never invent a source or citation.
10. Plant image identification predicts a catalog label; it is not disease diagnosis. Do not treat a species prediction or confidence score as evidence of plant health, pathogen, or treatment.
"""


class BotanicalAssistant:
    """High-level botanical assistant manager."""

    def __init__(self, db: Session, user_id: str):
        self.db = db
        self.user_id = user_id
        self.router = AIProviderRouter(db=db)

    def process_message(
        self,
        new_user_message: str,
        conversation_history: List[Dict[str, str]],
        preferred_provider: Optional[str] = None,
    ) -> Tuple[str, List[Dict[str, Any]], str]:
        """
        Processes a user message through guardrails, tool calls, and LLM generation.
        Returns:
            (response_text: str, tool_invocations: List[Dict[str, Any]], provider_name: str)
        """
        # 1. Safety Guardrail Check
        is_safe, refusal = check_safety_guardrails(new_user_message)
        if not is_safe and refusal:
            return refusal, [], "guardrails"

        retrieved_passages = retrieve(new_user_message)
        if not retrieved_passages and requires_verified_evidence(new_user_message):
            return (
                "**Plant Health evidence limitation:** I do not have an attributable reference that supports a reliable answer to that "
                "plant-health or distribution question. Please share the plant's exact name and, "
                "for symptoms, your region, which leaves are affected, how the symptoms are changing, "
                "your watering and growing conditions, and a clear photo. I will avoid guessing a disease, "
                "pathogen, native range, or treatment.",
                [],
                "rag_insufficient_evidence",
            )

        # 2. Windowed Conversation Context
        max_context = settings.AI_MAX_CONTEXT_MESSAGES
        windowed_messages = conversation_history[-max_context:] if len(conversation_history) > max_context else conversation_history[:]
        windowed_messages.append({"role": "user", "content": new_user_message})

        # 3. Format Tools for Provider
        tool_declarations = [
            {
                "name": name,
                "description": defn["description"],
                "parameters": defn["parameters"],
            }
            for name, defn in BOTANICAL_TOOLS_REGISTRY.items()
        ]

        tool_invocations_record: List[Dict[str, Any]] = []
        max_turns = settings.AI_MAX_TOOL_CALLS_PER_TURN
        turn_count = 0
        current_messages = list(windowed_messages)
        final_text = ""
        active_provider = "unknown"
        system_prompt = SYSTEM_INSTRUCTION + "\n\n" + format_context(retrieved_passages)

        while turn_count < max_turns:
            turn_count += 1
            response = self.router.generate(
                messages=current_messages,
                tools=tool_declarations,
                system_prompt=system_prompt,
                preferred_provider=preferred_provider,
            )
            active_provider = response.provider_name

            # If the model requested tool calls, execute them safely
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

                    # If using fallback provider, it incorporates results directly
                    if response.provider_name == "fallback":
                        if tc.tool_name == "get_identification_history":
                            scans = result.get("scans", [])
                            if scans:
                                scan_lines = [f"- **{s['predicted_label']}** (*{s.get('scientific_name', 'N/A')}*) — {s['confidence']*100:.1f}% confidence ({s['created_at'][:10]})" for s in scans]
                                final_text = f"Here are your recent plant identification scans:\n\n" + "\n".join(scan_lines)
                            else:
                                final_text = "You do not have any saved plant identification scans yet. Visit the Plant Identification Studio to scan a plant!"
                            break

                # For LLM providers, feed tool results back into message history
                if response.provider_name in ("gemini", "ollama") and not final_text:
                    tool_summary = json.dumps([t["result"] for t in tool_invocations_record])
                    current_messages.append({"role": "assistant", "content": f"Tool execution result: {tool_summary}"})
                    continue

            # If plain text returned or fallback finished
            if response.content:
                final_text = response.content
                break
            elif final_text:
                break

        if not final_text:
            final_text = (
                "I was unable to complete botanical analysis for this request. "
                "Please verify the plant name or try selecting from the Botanical Library."
            )

        if retrieved_passages:
            if requires_verified_evidence(new_user_message) and not grounded_response_is_safe(
                final_text, retrieved_passages
            ):
                logger.warning("Discarding uncited or ungrounded model output for plant-health response")
                final_text = format_grounded_response(retrieved_passages)
                active_provider = "rag"
            references = format_source_references(retrieved_passages)
            if references:
                final_text = f"{final_text.rstrip()}\n\n**Retrieved references**\n{references}"

        # 4. Attach standard educational advisory disclaimer
        final_response = attach_educational_disclaimer(final_text)

        return final_response, tool_invocations_record, active_provider
