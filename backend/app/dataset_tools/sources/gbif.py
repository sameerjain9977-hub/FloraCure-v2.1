"""GBIF API client: taxon key resolution, occurrence metadata, and Darwin Core Archive request generator.
"""

import time
import json
import urllib.request
import urllib.parse
from typing import Dict, List, Any, Optional

GBIF_BASE_URL = "https://api.gbif.org/v1"
USER_AGENT = "FloraCure-DatasetCollector/1.0 (academic botanical research; contact: project@floracure.local)"


class GBIFCollector:
    """Interacts with GBIF Species and Occurrence REST APIs."""

    def __init__(self, request_delay_seconds: float = 0.5):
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
        url = f"{GBIF_BASE_URL}{endpoint}?{query_string}"
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def resolve_taxon_key(self, scientific_name: str) -> Dict[str, Any]:
        """Resolve accepted taxon key and status from GBIF taxonomy backbone."""
        try:
            data = self._get("/species/match", {"name": scientific_name, "strict": "false"})
            return {
                "usage_key": data.get("usageKey"),
                "accepted_key": data.get("acceptedUsageKey") or data.get("usageKey"),
                "scientific_name": data.get("scientificName"),
                "status": data.get("status"),
                "confidence": data.get("confidence"),
                "match_type": data.get("matchType"),
            }
        except Exception as exc:
            return {"error": str(exc)}

    def query_occurrences_metadata(
        self, taxon_key: int, limit: int = 30, offset: int = 0
    ) -> Dict[str, Any]:
        """Fetch occurrence records containing StillImage media without downloading."""
        params = {
            "taxonKey": taxon_key,
            "mediaType": "StillImage",
            "limit": limit,
            "offset": offset,
        }
        raw = self._get("/occurrence/search", params)
        count = raw.get("count", 0)
        items = []

        for rec in raw.get("results", []):
            gbif_id = rec.get("key")
            dataset_key = rec.get("datasetKey")
            recorded_by = rec.get("recordedBy") or "GBIF Record Contributor"
            occ_license = rec.get("license") or ""

            for media in rec.get("media", []):
                if media.get("type") == "StillImage" or "image" in media.get("format", ""):
                    media_url = media.get("identifier")
                    if not media_url:
                        continue

                    rights = media.get("rightsHolder") or recorded_by
                    m_license = media.get("license") or occ_license

                    items.append({
                        "source": "gbif",
                        "gbif_occurrence_id": str(gbif_id),
                        "dataset_key": str(dataset_key),
                        "photographer": rights,
                        "license": m_license,
                        "image_url": media_url,
                        "format": media.get("format", "image/jpeg"),
                        "source_url": f"https://www.gbif.org/occurrence/{gbif_id}",
                    })

        return {
            "total_available": count,
            "records_returned": len(items),
            "records": items,
        }

    def generate_dwca_download_request(
        self, taxon_keys: List[int], creator_email: str = "project@floracure.local"
    ) -> Dict[str, Any]:
        """Generate a valid GBIF Darwin Core Archive (DwC-A) download request JSON.

        Can be submitted to POST /v1/occurrence/download/request to trigger a
        combined asynchronous Darwin Core Archive bundle generation.
        """
        return {
            "creator": creator_email,
            "notificationAddresses": [creator_email],
            "sendNotification": True,
            "format": "DWCA",
            "predicate": {
                "type": "and",
                "predicates": [
                    {
                        "type": "in",
                        "key": "TAXON_KEY",
                        "values": [str(k) for k in taxon_keys if k],
                    },
                    {
                        "type": "equals",
                        "key": "MEDIA_TYPE",
                        "value": "StillImage",
                    },
                    {
                        "type": "equals",
                        "key": "HAS_COORDINATE",
                        "value": "true",
                    },
                ],
            },
        }
