"""Gemini-assisted Knowledge Enrichment & Admin Verification Workflow for FloraCure v2.1.

Strictly operates ONLY on information supplied or explicitly approved inside FloraCure
(canonical herb records, plant pathology guidance, approved community submissions, or
admin-provided source text). Never searches external sites or injects pretrained facts.
Every generated passage stays pending until reviewed & approved by an Admin.
"""

from __future__ import annotations

import hashlib
import json
import re
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from backend.app.agent.providers.router import AIProviderRouter
from backend.app.agent.rag.retriever import APPROVED_KNOWLEDGE_PATH, clear_rag_cache
from backend.app.api.v1.endpoints.guidance import PLANT_PATHOLOGY_TOPICS
from backend.app.models.herb import Herb
from backend.app.models.submission import HerbSubmission

CANDIDATES_PATH = Path(__file__).with_name("knowledge_candidates.json")
_ENRICH_LOCK = threading.Lock()


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load_candidates_unlocked(path: Path = CANDIDATES_PATH) -> List[Dict[str, Any]]:
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return list(data.get("candidates", []))
    except Exception:
        return []


def _save_candidates_unlocked(candidates: List[Dict[str, Any]], path: Path = CANDIDATES_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"schema_version": 1, "candidates": candidates}, indent=2) + "\n", encoding="utf-8")


def _extract_source_text(
    db: Session,
    source_type: str,
    source_ref: str,
    raw_text: Optional[str],
    title: Optional[str],
    publisher: Optional[str],
) -> tuple[str, str, str, str]:
    """Resolve authoritative FloraCure-only input text for enrichment."""
    stype = source_type.strip().lower()

    if stype == "herb":
        herb = (
            db.query(Herb).filter(Herb.id == int(source_ref)).first()
            if source_ref.isdigit()
            else db.query(Herb).filter(Herb.common_name.ilike(source_ref.strip())).first()
        )
        if not herb:
            raise ValueError(f"Herb reference '{source_ref}' not found in FloraCure catalog.")
        resolved_title = title or f"{herb.common_name} ({herb.scientific_name or 'Botanical Record'})"
        resolved_pub = publisher or f"FloraCure Herb Catalog — {herb.attribution or 'Verified Catalog'}"
        body = "\n".join(
            [
                f"Common Name: {herb.common_name}",
                f"Scientific Name: {herb.scientific_name or 'N/A'}",
                f"Family: {herb.family or 'N/A'}",
                f"Description: {herb.description or ''}",
                f"Traditional Uses: {herb.traditional_uses or ''}",
                f"Preparation Methods: {herb.preparation_methods or ''}",
                f"Safety Precautions: {herb.safety_precautions or ''}",
                f"Contraindications: {herb.contraindications or ''}",
            ]
        ).strip()
        if raw_text and raw_text.strip():
            body = f"{body}\nAdditional FloraCure Curator Note: {raw_text.strip()}"
        return resolved_title, resolved_pub, f"internal://floracure/herb/{herb.id}", body

    if stype == "pathology_topic":
        topic = next((t for t in PLANT_PATHOLOGY_TOPICS if t["id"] == source_ref.strip()), None)
        if not topic:
            raise ValueError(f"Plant pathology topic '{source_ref}' not found.")
        resolved_title = title or topic["title"]
        resolved_pub = publisher or "FloraCure Plant Pathology Guidance"
        body = "\n".join(
            [
                f"Topic: {topic['title']} ({topic['category']})",
                f"Description: {topic['description']}",
                f"Symptoms: {'; '.join(topic['plant_symptoms'])}",
                f"Possible Causes: {'; '.join(topic['possible_causes'])}",
                f"Management: {'; '.join(topic['disease_management_guidance'])}",
                f"Prevention: {'; '.join(topic['prevention_and_recovery'])}",
                f"Susceptible Herbs: {', '.join(topic['susceptible_herbs'])}",
            ]
        )
        if raw_text and raw_text.strip():
            body = f"{body}\nCurator Note: {raw_text.strip()}"
        return resolved_title, resolved_pub, f"internal://floracure/disease-guidance/{topic['id']}", body

    if stype == "approved_submission":
        sub = db.query(HerbSubmission).filter(HerbSubmission.id == source_ref.strip()).first()
        if not sub or sub.status != "approved":
            raise ValueError("Only explicitly approved community submissions may enter knowledge enrichment.")
        resolved_title = title or f"Community Approved Specimen: {sub.proposed_name}"
        resolved_pub = publisher or "FloraCure Approved Community Submission"
        body = "\n".join(
            [
                f"Proposed Name: {sub.proposed_name}",
                f"Scientific Name: {sub.scientific_name or 'N/A'}",
                f"Description: {sub.description or ''}",
                f"Usage Notes: {sub.usage_notes or ''}",
                f"Reviewer Notes: {sub.review_notes or ''}",
            ]
        ).strip()
        if raw_text and raw_text.strip():
            body = f"{body}\nCurator Note: {raw_text.strip()}"
        return resolved_title, resolved_pub, f"internal://floracure/submissions/{sub.id}", body

    if stype == "approved_document":
        if not raw_text or len(raw_text.strip()) < 30:
            raise ValueError("Approved document enrichment requires explicit source text (>= 30 characters).")
        if not title or not title.strip():
            raise ValueError("Approved document enrichment requires a document title.")
        resolved_pub = publisher or "FloraCure Admin-Supplied Document"
        return title.strip(), resolved_pub, f"internal://floracure/docs/{source_ref.strip() or 'custom'}", raw_text.strip()

    raise ValueError("Unsupported source_type. Choose herb, pathology_topic, approved_submission, or approved_document.")


def verify_enrichment_grounding(candidate_text: str, source_text: str) -> tuple[bool, float]:
    """Check what share of substantive words in the generated draft come from source_text."""
    src_tokens = set(re.findall(r"[a-z]{4,}", source_text.lower()))
    cand_tokens = [
        t for t in re.findall(r"[a-z]{4,}", candidate_text.lower())
        if t not in {
            "floracure", "summary", "traditional", "precautions", "management",
            "plants", "herb", "herbs", "species", "guidance", "based", "provided",
            "source", "information", "documented", "notes", "use", "uses",
        }
    ]
    if not cand_tokens or not src_tokens:
        return False, 0.0
    matched = sum(1 for tok in cand_tokens if tok in src_tokens)
    ratio = matched / len(cand_tokens)
    # Also reject external named pathogens/chemicals not in source text
    cand_lower = candidate_text.lower()
    src_lower = source_text.lower()
    for term in ("downy mildew", "fusarium", "xanthomonas", "roundup", "glyphosate"):
        if term in cand_lower and term not in src_lower:
            return False, round(ratio, 3)
    return ratio >= 0.45, round(ratio, 3)


def generate_enrichment_candidate(
    db: Session,
    *,
    created_by: str,
    source_type: str,
    source_ref: str,
    raw_text: Optional[str] = None,
    title: Optional[str] = None,
    publisher: Optional[str] = None,
    match_terms: Optional[List[str]] = None,
    preferred_provider: str = "auto",
    candidates_path: Path = CANDIDATES_PATH,
) -> Dict[str, Any]:
    """Generate a draft RAG passage strictly from FloraCure-supplied content and queue for review."""
    resolved_title, resolved_pub, resolved_url, source_body = _extract_source_text(
        db=db,
        source_type=source_type,
        source_ref=source_ref,
        raw_text=raw_text,
        title=title,
        publisher=publisher,
    )

    router = AIProviderRouter(db=db)
    sys_prompt = (
        "You are FloraCure's Knowledge Extraction Engine. Summarize ONLY the supplied FloraCure source text "
        "into one clear, factual 2-to-4 sentence RAG knowledge passage. Preserve scientific names, botanical safety "
        "precautions, and horticultural uncertainty boundaries. STRICT RULE: NEVER add any fact, organism, compound, "
        "distribution, or dosage that does not explicitly appear in the supplied source text."
    )
    user_prompt = (
        f"Title: {resolved_title}\n"
        f"Supplied FloraCure Source Text:\n{source_body}\n\n"
        "Write only the clean factual RAG passage using strictly the facts above."
    )

    provider_used = "deterministic"
    synthesized_text = ""
    if preferred_provider != "deterministic":
        active_name = router.get_active_provider_name(preferred_provider=preferred_provider)
        if active_name in ("gemini", "ollama"):
            try:
                if active_name == "gemini":
                    resp = router.gemini.generate(
                        [{"role": "user", "content": user_prompt}],
                        tools=None,
                        system_prompt=sys_prompt,
                    )
                else:
                    resp = router.ollama.generate(
                        [{"role": "user", "content": user_prompt}],
                        tools=None,
                        system_prompt=sys_prompt,
                    )
                if resp.content and resp.content.strip():
                    synthesized_text = resp.content.strip()
                    provider_used = resp.provider_name
            except Exception:
                synthesized_text = ""

    if not synthesized_text:
        # Clean deterministic normalization directly from supplied source_body
        compact_lines = [line.strip() for line in source_body.splitlines() if line.strip()]
        synthesized_text = " ".join(compact_lines)[:900]
        provider_used = "deterministic"

    grounded_ok, overlap_ratio = verify_enrichment_grounding(synthesized_text, source_body)
    if not grounded_ok:
        # Fall back to verbatim source text so ungrounded additions can never enter queue
        compact_lines = [line.strip() for line in source_body.splitlines() if line.strip()]
        synthesized_text = " ".join(compact_lines)[:900]
        grounded_ok, overlap_ratio = verify_enrichment_grounding(synthesized_text, source_body)
        provider_used = f"{provider_used}->source_sanitized"

    cand_id = f"ENR-{uuid.uuid4().hex[:8].upper()}"
    derived_terms = [t.strip().lower() for t in (match_terms or []) if t.strip()]
    if not derived_terms:
        derived_terms = [w for w in re.findall(r"[a-z]{4,}", resolved_title.lower())[:5]]

    record: Dict[str, Any] = {
        "id": cand_id,
        "source_type": source_type,
        "source_ref": source_ref,
        "title": resolved_title,
        "publisher": resolved_pub,
        "url": resolved_url,
        "source_sha256": hashlib.sha256(source_body.encode("utf-8")).hexdigest()[:16],
        "source_excerpt": source_body[:400],
        "proposed_passage": synthesized_text,
        "match_terms": derived_terms,
        "provider_used": provider_used,
        "evidence_verified": grounded_ok,
        "source_overlap_ratio": overlap_ratio,
        "status": "pending",
        "created_by": created_by,
        "created_at": _utc_now(),
        "reviewed_by": None,
        "reviewed_at": None,
        "review_notes": None,
    }

    with _ENRICH_LOCK:
        items = _load_candidates_unlocked(candidates_path)
        items.insert(0, record)
        _save_candidates_unlocked(items, candidates_path)

    return record


def list_enrichment_candidates(
    status_filter: Optional[str] = None,
    candidates_path: Path = CANDIDATES_PATH,
) -> List[Dict[str, Any]]:
    with _ENRICH_LOCK:
        items = _load_candidates_unlocked(candidates_path)
    if status_filter:
        sf = status_filter.strip().lower()
        items = [c for c in items if c.get("status") == sf]
    return items


def review_enrichment_candidate(
    *,
    candidate_id: str,
    decision: str,
    reviewer_email: str,
    review_notes: Optional[str] = None,
    edited_passage: Optional[str] = None,
    candidates_path: Path = CANDIDATES_PATH,
    approved_path: Path = APPROVED_KNOWLEDGE_PATH,
) -> Dict[str, Any]:
    dec = decision.strip().lower()
    if dec not in ("approved", "rejected"):
        raise ValueError("Decision must be 'approved' or 'rejected'.")

    with _ENRICH_LOCK:
        items = _load_candidates_unlocked(candidates_path)
        target = next((c for c in items if c["id"] == candidate_id), None)
        if not target:
            raise LookupError(f"Knowledge enrichment candidate '{candidate_id}' not found.")

        if edited_passage and edited_passage.strip():
            target["proposed_passage"] = edited_passage.strip()

        target["status"] = dec
        target["reviewed_by"] = reviewer_email
        target["reviewed_at"] = _utc_now()
        target["review_notes"] = review_notes

        if dec == "approved":
            try:
                existing = json.loads(approved_path.read_text(encoding="utf-8")) if approved_path.is_file() else {}
            except Exception:
                existing = {}
            sources = list(existing.get("sources", []))
            source_id = f"APPROVED-{target['id'].replace('ENR-', '')}"
            sources = [s for s in sources if s.get("source_id") != source_id]
            sources.append(
                {
                    "source_id": source_id,
                    "title": target["title"],
                    "publisher": target["publisher"],
                    "url": target["url"],
                    "match_terms": target.get("match_terms", []),
                    "passages": [
                        {
                            "passage_id": "P1",
                            "text": target["proposed_passage"],
                        }
                    ],
                }
            )
            approved_path.parent.mkdir(parents=True, exist_ok=True)
            approved_path.write_text(
                json.dumps({"schema_version": 1, "sources": sources}, indent=2) + "\n",
                encoding="utf-8",
            )
            clear_rag_cache()

        _save_candidates_unlocked(items, candidates_path)
        return target
