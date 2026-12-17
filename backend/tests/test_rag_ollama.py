from unittest.mock import MagicMock, patch

from backend.app.agent.providers.ollama import OllamaProvider
from backend.app.agent.rag import (
    format_source_references,
    grounded_response_is_safe,
    requires_verified_evidence,
    retrieve,
)


def test_retrieval_matches_symptoms_and_returns_attributed_passages():
    white = retrieve("Why are my tomato leaves turning white?")
    yellow = retrieve("My tomato plant bottom leaves are turning yellow")

    assert white and white[0].source_id == "USU-VEG-POWDERY-MILDEW"
    assert yellow and yellow[0].source_id == "UMN-VEGETABLE-NUTRIENT-SYMPTOMS"
    assert all(item.citation_id and item.url.startswith("https://") for item in white + yellow)
    assert "[USU-VEG-POWDERY-MILDEW:P1]" in format_source_references(white)


def test_retrieval_declines_uncovered_plant_and_geographic_questions():
    assert retrieve("There are brown spots on my plant leaves. Is it a disease?") == []
    assert retrieve("Which medicinal plants grow naturally in the Himalayas?") == []
    assert requires_verified_evidence("Which medicinal plants grow naturally in the Himalayas?")
    assert requires_verified_evidence("What is wrong with my tomato plant?")
    assert requires_verified_evidence("Should I use neem oil on my plant?")
    assert not requires_verified_evidence("Hi, can you help me with my plants?")


def test_grounding_gate_rejects_uncited_or_unsupported_claims():
    passages = retrieve("My tomato plant bottom leaves are turning yellow")
    valid = (
        "Older, lower leaves turning yellow can indicate nitrogen deficiency "
        "[UMN-VEGETABLE-NUTRIENT-SYMPTOMS:P1]."
    )
    unsupported = (
        "Older, lower leaves turning yellow can indicate nitrogen deficiency, "
        "but water stress is another cause [UMN-VEGETABLE-NUTRIENT-SYMPTOMS:P1]."
    )
    assert grounded_response_is_safe(valid, passages)
    assert not grounded_response_is_safe(unsupported, passages)
    assert not grounded_response_is_safe("It may be nitrogen deficiency.", passages)
    assert not grounded_response_is_safe(
        "The cause is Fusarium oxysporum [UMN-VEGETABLE-NUTRIENT-SYMPTOMS:P1].", passages
    )
    assert not grounded_response_is_safe(
        "Spray neem oil every week [UMN-VEGETABLE-NUTRIENT-SYMPTOMS:P1].", passages
    )
    assert not grounded_response_is_safe(
        "Actually, the cause is uncertain [UMN-VEGETABLE-NUTRIENT-SYMPTOMS:P1].", passages
    )


def test_ollama_uses_qwen_no_thinking_and_strips_leaked_thoughts():
    provider = OllamaProvider(
        base_url="http://127.0.0.1:11434",
        model_name="qwen3.5:2b",
        timeout=10,
    )
    provider.check_status = MagicMock(return_value=(True, None))
    response = MagicMock()
    response.status_code = 200
    response.json.return_value = {
        "message": {
            "role": "assistant",
            "thinking": "private reasoning that must be ignored",
            "content": "<think>private reasoning</think>Only this answer is user-facing.",
        }
    }
    client = MagicMock()
    client.__enter__.return_value = client
    client.__exit__.return_value = False
    client.post.return_value = response

    with patch("backend.app.agent.providers.ollama.httpx.Client", return_value=client):
        result = provider.generate([{"role": "user", "content": "Hello"}])

    payload = client.post.call_args.kwargs["json"]
    assert payload["model"] == "qwen3.5:2b"
    assert payload["think"] is False
    assert payload["options"]["seed"] == 42
    assert result.content == "Only this answer is user-facing."
