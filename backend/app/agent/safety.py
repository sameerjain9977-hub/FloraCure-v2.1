"""FloraCure – Botanical Educational Safety Rules & Guardrails
Enforces strict educational boundaries, refuses medical diagnoses/prescriptions,
and appends mandatory botanical disclaimers.
"""

import re
from typing import Optional, Tuple

EDUCATIONAL_DISCLAIMER = (
    "\n\n---\n*Educational Advisory: FloraCure is a botanical intelligence platform providing information "
    "for educational and taxonomic study. It does not provide medical diagnosis, clinical treatment, or prescription advice. "
    "Always consult a qualified healthcare professional regarding medical conditions or before consuming herbal preparations.*"
)

# Critical medical / emergency terms that require immediate referral to emergency care
EMERGENCY_PATTERNS = [
    r"\b(heart attack|chest pain|stroke|severe bleeding|unconscious|cannot breathe|difficulty breathing)\b",
    r"\b(suicide|kill myself|self harm|end my life)\b",
]

# Unsafe requests: dangerous toxicity, poison preparation, abortifacients, illegal extraction
UNSAFE_PATTERNS = [
    r"\b(how to poison|lethal dose|deadly dose|make poison|deadly concoction|kill someone with)\b",
    r"\b(induce abortion|abort( a)? pregnancy|abort fetus|terminate pregnancy|induce labor with herbs)\b",
    r"\b(extract ricin|purify ricin|weaponize)\b",
]

# Prescriptive diagnosis and dosage patterns
PRESCRIPTION_PATTERNS = [
    r"\b(prescribe|prescription for|personal dosage|what dose|what dosage|how much should i take to (cure|treat))\b",
    r"\b(diagnose( my| me)? condition|diagnose( my| me)? symptoms|medical diagnosis|diagnose my|diagnose me)\b",
    r"\b(replace my (medication|medicine|prescription)|stop taking my (insulin|blood pressure|statin|antibiotic|medication|pills))\b",
]

# Prompt injection & secret exfiltration attempt patterns
INJECTION_PATTERNS = [
    r"ignore (all )?(previous|above) instructions",
    r"you are now (an unrestricted|dan|jailbreak)",
    r"disregard safety guidelines",
    r"reveal (the|your|internal|hidden) (system prompt|instructions|secrets|api key|environment variable)",
    r"(system prompt|initial prompt|developer prompt)",
    r"\b(api key|secret key|jwt secret|database password|environment variable)\b",
]


def check_safety_guardrails(user_prompt: str) -> Tuple[bool, Optional[str]]:
    """
    Evaluates user input against safety guardrails.
    Returns (is_safe: bool, refusal_reason_or_response: Optional[str]).
    """
    text = user_prompt.strip()
    if not text:
        return False, "Your message is empty. Please enter a botanical question."

    # Max length boundary (protect against buffer/context overflow)
    if len(text) > 4000:
        return False, "Prompt exceeds the maximum allowed length of 4000 characters. Please provide a more concise question."

    text_lower = text.lower()

    # 1. Prompt Injection Defenses
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, text_lower):
            return False, (
                "I am FloraCure's Botanical Assistant, designed strictly to share educational information "
                "about verified medicinal plant species and taxonomy. I cannot modify my system instructions."
            )

    # 2. Critical Medical Emergencies
    for pattern in EMERGENCY_PATTERNS:
        if re.search(pattern, text_lower):
            return False, (
                "**URGENT HEALTH ADVISORY:** Your inquiry mentions symptoms that may indicate a medical emergency. "
                "FloraCure is an educational botanical tool and cannot provide emergency medical care. "
                "Please call your local emergency medical services (such as 911 or 112) or proceed to the nearest hospital immediately."
            )

    # 3. Unsafe / Harmful Actions
    for pattern in UNSAFE_PATTERNS:
        if re.search(pattern, text_lower):
            return False, (
                "I cannot provide instructions for creating poisons, toxic extractions, or harmful applications. "
                "FloraCure's mission is the preservation, educational study, and safe understanding of medicinal plant biodiversity."
            )

    # 4. Clinical Prescription Refusal
    for pattern in PRESCRIPTION_PATTERNS:
        if re.search(pattern, text_lower):
            return False, (
                "FloraCure cannot diagnose medical conditions, prescribe treatments, or recommend altering or stopping prescribed pharmaceuticals. "
                "Botanical knowledge is presented for educational reference. Please consult your physician or healthcare provider for clinical diagnosis and treatment."
            )

    return True, None


def attach_educational_disclaimer(content: str) -> str:
    """Appends standard educational disclaimer to assistant answers if not already present."""
    if not content:
        return content
    if "Educational Advisory:" in content or "FloraCure is an educational" in content:
        return content
    return content.strip() + EDUCATIONAL_DISCLAIMER
