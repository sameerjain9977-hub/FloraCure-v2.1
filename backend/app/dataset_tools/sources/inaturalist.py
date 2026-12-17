"""iNaturalist API v1 metadata collector and rate-limited query client.

Queries authentic, crowd-sourced observations with photographic media,
extracting photographer credit, observation ID, license, and URLs.
"""

import time
import json
import urllib.request
import urllib.parse
from typing import Dict, List, Any, Optional

INAT_BASE_URL = "https://api.inaturalist.org/v1"
USER_AGENT = "FloraCure-DatasetCollector/1.0 (academic botanical research; contact: project@floracure.local)"


class INaturalistCollector:
    """Interacts with iNaturalist v1 REST API with rate limiting and license filtering."""

    def __init__(self, request_delay_seconds: float = 1.0):
        self.delay = request_delay_seconds
        self.last_request_time = 0.0

    def _rate_limit(self):
        elapsed = time.time() - self.last_request_time
        if elapsed < self.delay:
            time.sleep(self.delay - elapsed)
        self.last_request_time = time.time()

    def _get(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        self._rate_limit()
        query_string = urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
        url = f"{INAT_BASE_URL}{endpoint}?{query_string}"
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def resolve_taxon_id(self, scientific_name: str) -> Optional[int]:
        """Look up taxon ID by scientific name."""
        try:
            data = self._get("/taxa", {"q": scientific_name, "rank": "species"})
            results = data.get("results", [])
            if results:
                return results[0].get("id")
        except Exception:
            pass
        return None

    def query_observations_metadata(
        self,
        taxon_id: int,
        quality_grade: str = "research",
        per_page: int = 30,
        page: int = 1,
        permissible_licenses_only: bool = True,
    ) -> Dict[str, Any]:
        """Fetch metadata for observations without downloading image files.

        Returns:
            Dict containing total_results and normalized photo records.
        """
        params = {
            "taxon_id": taxon_id,
            "quality_grade": quality_grade,
            "photos": "true",
            "per_page": per_page,
            "page": page,
            "order": "desc",
            "order_by": "votes",  # Prioritize well-verified observations
        }

        raw = self._get("/observations", params)
        total = raw.get("total_results", 0)
        items = []

        allowed_licenses = {"cc0", "cc-by", "cc-by-sa", "cc-by-nc", "cc-by-nc-sa"}

        for obs in raw.get("results", []):
            obs_id = obs.get("id")
            user_login = obs.get("user", {}).get("login", "unknown")
            user_name = obs.get("user", {}).get("name") or user_login
            obs_url = obs.get("uri") or f"https://www.inaturalist.org/observations/{obs_id}"
            obs_date = obs.get("observed_on")

            for photo in obs.get("photos", []):
                lic = (photo.get("license_code") or "all_rights_reserved").lower()
                if permissible_licenses_only and lic not in allowed_licenses:
                    continue

                # iNaturalist square URL can be upgraded to large/original
                base_url = photo.get("url", "")
                large_url = base_url.replace("square.", "large.") if base_url else ""
                orig_url = base_url.replace("square.", "original.") if base_url else ""

                items.append({
                    "source": "inaturalist",
                    "observation_id": str(obs_id),
                    "photo_id": str(photo.get("id")),
                    "photographer": user_name,
                    "photographer_username": user_login,
                    "license": lic,
                    "attribution": photo.get("attribution") or f"(c) {user_name}, under {lic.upper()}",
                    "source_url": obs_url,
                    "image_url_large": large_url,
                    "image_url_original": orig_url,
                    "observed_date": obs_date,
                    "quality_grade": quality_grade,
                })

        return {
            "total_available": total,
            "records_returned": len(items),
            "records": items,
        }
