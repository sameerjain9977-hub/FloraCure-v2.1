"""Grounded botanical & plant-health retrieval and admin-approved enrichment."""

from backend.app.agent.rag.retriever import (
    RetrievedPassage,
    clear_rag_cache,
    format_context,
    format_grounded_response,
    format_source_references,
    get_corpus_stats,
    grounded_response_is_safe,
    requires_verified_evidence,
    retrieve,
)

__all__ = [
    "RetrievedPassage",
    "clear_rag_cache",
    "format_context",
    "format_grounded_response",
    "format_source_references",
    "get_corpus_stats",
    "grounded_response_is_safe",
    "requires_verified_evidence",
    "retrieve",
]
