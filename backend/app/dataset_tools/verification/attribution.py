"""License compatibility and attribution generator module."""

from typing import Dict, Any


# Standard license classifications
PERMISSIBLE_LICENSES = {
    "cc0",
    "public_domain",
    "cc-by",
    "cc-by-4.0",
    "cc-by-3.0",
    "cc-by-2.0",
    "cc-by-sa",
    "cc-by-sa-4.0",
    "cc-by-sa-3.0",
    "cc-by-sa-2.0",
}

NON_COMMERCIAL_LICENSES = {
    "cc-by-nc",
    "cc-by-nc-4.0",
    "cc-by-nc-sa",
    "cc-by-nc-sa-4.0",
    "cc-by-nc-nd",
    "cc-by-nc-nd-4.0",
}

RESTRICTED_LICENSES = {
    "all_rights_reserved",
    "arr",
    "copyright",
    "proprietary",
    "unknown",
}


def evaluate_license(raw_license: str) -> Dict[str, Any]:
    """Normalize and categorize a raw license string."""
    norm = (raw_license or "unknown").strip().lower().replace("_", "-").replace(" ", "-")

    if "cc0" in norm or "public" in norm:
        category = "public_domain"
        is_permissible = True
        commercial_allowed = True
    elif "nc" in norm:
        category = "non_commercial"
        is_permissible = True  # Permissible for academic / college project research
        commercial_allowed = False
    elif "cc-by" in norm or "by" in norm:
        category = "open_attribution"
        is_permissible = True
        commercial_allowed = True
    elif norm in RESTRICTED_LICENSES or "reserved" in norm:
        category = "restricted"
        is_permissible = False
        commercial_allowed = False
    else:
        category = "unverified"
        is_permissible = False
        commercial_allowed = False

    return {
        "raw_license": raw_license,
        "normalized_license": norm,
        "category": category,
        "is_permissible_for_research": is_permissible,
        "commercial_allowed": commercial_allowed,
    }


def format_attribution(
    photographer: str,
    source: str,
    license_code: str,
    source_url: str,
    observation_id: str = "",
) -> str:
    """Generate standard attribution citation string."""
    creator = photographer or "Unknown Contributor"
    obs_part = f" (Obs #{observation_id})" if observation_id else ""
    return f"Photo by {creator}{obs_part} via {source} under {license_code.upper()} [{source_url}]"
