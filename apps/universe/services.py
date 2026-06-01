import logging
import requests
from requests.adapters import HTTPAdapter
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from django.conf import settings

logger = logging.getLogger(__name__)

# Character attribute ID to name mapping
ATTRIBUTE_MAP = {164: "charisma", 165: "intelligence", 166: "memory", 167: "perception", 168: "willpower", }


def get_en(value, fallback=""):
    """Extract English text from a multilingual dict or return string as-is."""
    if value is None:
        return fallback
    if isinstance(value, dict):
        return value.get("en") or fallback
    return str(value) if value else fallback


class EveRefClient:
    """Client for the EVE Ref reference data API with parallel fetching."""

    def __init__(self, max_workers=None):
        self.base_url = settings.EVE_REF_BASE_URL
        self.max_workers = max_workers or settings.EVE_REF_IMPORT_WORKERS
        self.session = requests.Session()
        adapter = HTTPAdapter(pool_connections=1, pool_maxsize=self.max_workers + 4)
        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)
        self.session.headers.update({"Accept": "application/json", "User-Agent": "EVE WATCH/1.0 github.com/quagtus/eve-watch", })

    def _get(self, path, retries=3, backoff=1.0):
        """GET request with retry logic."""
        url = f"{self.base_url}{path}"
        for attempt in range(retries):
            try:
                response = self.session.get(url, timeout=30)
                response.raise_for_status()
                return response.json()
            except requests.exceptions.RequestException as e:
                if attempt < retries - 1:
                    wait = backoff * (2 ** attempt)
                    logger.debug("Retry %d for %s in %ss: %s", attempt + 1, path, wait, e)
                    time.sleep(wait)
                else:
                    raise

    def get_all_ids(self, resource):
        """Fetch all IDs for a resource type."""
        return self._get(f"/{resource}")

    def get_item(self, resource, item_id):
        """Fetch a single item by resource type and ID."""
        return self._get(f"/{resource}/{item_id}")

    def get_items_parallel(self, resource, ids, progress_bar=None):
        """Fetch multiple items in parallel using ThreadPoolExecutor.

        Args:
            resource: API resource name (e.g., "types", "skills")
            ids: List of item IDs to fetch
            progress_bar: Optional tqdm progress bar instance

        Returns:
            List of successfully fetched items
        """
        results = []

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_id = {executor.submit(self.get_item, resource, item_id): item_id for item_id in ids}

            for future in as_completed(future_to_id):
                item_id = future_to_id[future]
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    logger.warning("Failed to fetch %s/%s: %s", resource, item_id, e)

                if progress_bar is not None:
                    progress_bar.update(1)

        return results
