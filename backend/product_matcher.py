"""
Product recognition via CLIP embedding + OpenSearch k-NN search.

Flow: YOLO detects generic object (e.g. "bottle") near a person ->
      crop the object from the frame -> CLIP image embedding ->
      OpenSearch k-NN query -> specific SKU match ("Coca-Cola 12oz, 93%")
"""

import os
import time
import logging
from typing import Optional

import numpy as np

logger = logging.getLogger(__name__)

# COCO classes that represent holdable products
PRODUCT_CLASSES: set[int] = {39, 41, 46, 47, 48, 49, 52, 53, 54}

COCO_PRODUCT_NAMES: dict[int, str] = {
    39: "bottle",
    41: "cup",
    46: "banana",
    47: "apple",
    48: "sandwich",
    49: "orange",
    52: "hot dog",
    53: "pizza",
    54: "donut",
}


# ---------------------------------------------------------------------------
# Singleton CLIP model loader
# ---------------------------------------------------------------------------
_clip_model = None
_clip_processor = None


def _get_clip():
    """Load CLIP ViT-B/32 once (singleton). Returns (model, processor)."""
    global _clip_model, _clip_processor
    if _clip_model is None:
        try:
            from transformers import CLIPModel, CLIPProcessor
            model_name = "openai/clip-vit-base-patch32"
            logger.info("Loading CLIP model: %s", model_name)
            _clip_processor = CLIPProcessor.from_pretrained(model_name)
            _clip_model = CLIPModel.from_pretrained(model_name)
            _clip_model.eval()
            logger.info("CLIP model loaded successfully")
        except Exception as e:
            logger.error("Failed to load CLIP model: %s", e)
            raise
    return _clip_model, _clip_processor


# ---------------------------------------------------------------------------
# OpenSearch client helper
# ---------------------------------------------------------------------------
def _get_opensearch_client():
    from opensearchpy import OpenSearch
    url = os.environ.get("OPENSEARCH_URL", "https://localhost:9200")
    username = os.environ.get("OPENSEARCH_USERNAME", "admin")
    password = os.environ.get("OPENSEARCH_PASSWORD", "admin")

    client = OpenSearch(
        hosts=[url],
        http_auth=(username, password),
        use_ssl=url.startswith("https"),
        verify_certs=False,
        ssl_show_warn=False,
    )
    return client


# ---------------------------------------------------------------------------
# ProductMatcher — CLIP embed + OpenSearch k-NN
# ---------------------------------------------------------------------------
class ProductMatcher:
    """Crops a product image, computes CLIP embedding, queries OpenSearch k-NN."""

    def __init__(self):
        self.index = os.environ.get("OPENSEARCH_INDEX", "product_catalog")
        self.min_confidence = float(os.environ.get("PRODUCT_MIN_CONFIDENCE", "0.70"))
        self._client = None
        self._client_failed = False

    def _ensure_client(self):
        if self._client is None and not self._client_failed:
            try:
                self._client = _get_opensearch_client()
                self._client.info()
                logger.info("Connected to OpenSearch")
            except Exception as e:
                logger.warning("OpenSearch unavailable, using mock fallback: %s", e)
                self._client_failed = True
                self._client = None

    def match(
        self, image_crop: np.ndarray, top_k: int = 3, coco_class: int = 39
    ) -> list[dict]:
        """
        Given a BGR numpy crop of a detected product, compute CLIP embedding
        and query OpenSearch for the closest SKU matches.

        Returns list of {sku, product_name, confidence, category, brand, price}.
        Falls back to mock results if OpenSearch is unavailable.
        """
        self._ensure_client()

        if self._client is None:
            return self._mock_results(coco_class)

        try:
            embedding = self._compute_embedding(image_crop)
            return self._query_opensearch(embedding, top_k)
        except Exception as e:
            logger.error("Product match failed, returning mock: %s", e)
            return self._mock_results(coco_class)

    def _compute_embedding(self, image_bgr: np.ndarray) -> list[float]:
        """Compute L2-normalized CLIP image embedding (512-dim)."""
        from PIL import Image
        import torch

        model, processor = _get_clip()

        # Convert BGR (OpenCV) -> RGB (PIL)
        image_rgb = Image.fromarray(image_bgr[:, :, ::-1])

        inputs = processor(images=image_rgb, return_tensors="pt")
        with torch.no_grad():
            image_features = model.get_image_features(**inputs)

        # L2 normalize
        embedding = image_features[0].cpu().numpy()
        norm = np.linalg.norm(embedding)
        if norm > 0:
            embedding = embedding / norm

        return embedding.tolist()

    def _query_opensearch(self, embedding: list[float], top_k: int) -> list[dict]:
        """Run k-NN query against OpenSearch product catalog."""
        query = {
            "size": top_k,
            "query": {
                "knn": {
                    "embedding": {
                        "vector": embedding,
                        "k": top_k,
                    }
                }
            },
            "_source": [
                "sku", "product_name", "brand", "category",
                "ingredients", "claims", "price",
            ],
        }

        response = self._client.search(index=self.index, body=query)
        results = []
        for hit in response["hits"]["hits"]:
            score = hit.get("_score", 0)
            # OpenSearch k-NN scores are similarity (0-1 for cosine)
            confidence = round(score, 3)
            if confidence < self.min_confidence:
                continue

            src = hit["_source"]
            results.append({
                "sku": src.get("sku", ""),
                "product_name": src.get("product_name", "Unknown"),
                "confidence": confidence,
                "category": src.get("category", ""),
                "brand": src.get("brand", ""),
                "price": src.get("price"),
            })

        return results

    def _mock_results(self, coco_class: int) -> list[dict]:
        """Return realistic mock results when OpenSearch is unavailable."""
        mock_catalog = {
            39: [  # bottle
                {"sku": "CLR-001", "product_name": "Coca-Cola Classic 12oz", "confidence": 0.91, "category": "Beverages", "brand": "Coca-Cola", "price": 2.49},
                {"sku": "CLR-002", "product_name": "Dasani Water 16.9oz", "confidence": 0.84, "category": "Beverages", "brand": "Dasani", "price": 1.99},
                {"sku": "CLR-003", "product_name": "Minute Maid Orange Juice 12oz", "confidence": 0.78, "category": "Beverages", "brand": "Minute Maid", "price": 2.99},
            ],
            41: [  # cup
                {"sku": "CLR-010", "product_name": "Starbucks Frappuccino Mocha", "confidence": 0.87, "category": "Beverages", "brand": "Starbucks", "price": 3.49},
                {"sku": "CLR-011", "product_name": "Dunkin Iced Coffee", "confidence": 0.79, "category": "Beverages", "brand": "Dunkin", "price": 2.99},
            ],
            46: [  # banana
                {"sku": "PRD-020", "product_name": "Organic Banana", "confidence": 0.93, "category": "Produce", "brand": "Dole", "price": 0.29},
            ],
            47: [  # apple
                {"sku": "PRD-021", "product_name": "Gala Apple", "confidence": 0.90, "category": "Produce", "brand": "Fresh", "price": 1.29},
            ],
            48: [  # sandwich
                {"sku": "PRD-030", "product_name": "Turkey Club Sandwich", "confidence": 0.85, "category": "Deli", "brand": "Store Brand", "price": 5.99},
            ],
            49: [  # orange
                {"sku": "PRD-022", "product_name": "Navel Orange", "confidence": 0.91, "category": "Produce", "brand": "Sunkist", "price": 0.99},
            ],
            52: [  # hot dog
                {"sku": "PRD-031", "product_name": "Roller Grill Hot Dog", "confidence": 0.88, "category": "Grab-and-Go", "brand": "Store Brand", "price": 1.99},
            ],
            53: [  # pizza
                {"sku": "PRD-032", "product_name": "Pepperoni Pizza Slice", "confidence": 0.86, "category": "Grab-and-Go", "brand": "Store Brand", "price": 2.99},
            ],
            54: [  # donut
                {"sku": "PRD-033", "product_name": "Glazed Donut", "confidence": 0.89, "category": "Bakery", "brand": "Store Brand", "price": 1.49},
            ],
        }

        results = mock_catalog.get(coco_class, [])
        for r in results:
            r["mock"] = True
        return results


# ---------------------------------------------------------------------------
# ProductMatchTracker — debounce logic
# ---------------------------------------------------------------------------
class ProductMatchTracker:
    """
    Tracks (person_id, coco_class) pairs across frames to debounce
    OpenSearch queries. Only queries when:
      1. Pair seen for N+ consecutive frames
      2. Last query for this pair was >T seconds ago
      3. No confirmed high-confidence match already cached
    """

    def __init__(
        self,
        min_consecutive_frames: int = 3,
        debounce_seconds: float = 5.0,
        min_confidence: float = 0.70,
    ):
        self.min_consecutive_frames = min_consecutive_frames
        self.debounce_seconds = debounce_seconds
        self.min_confidence = min_confidence

        # (person_id, coco_class) -> consecutive frame count
        self._streak: dict[tuple[int, int], int] = {}
        # (person_id, coco_class) -> last frame number seen
        self._last_frame: dict[tuple[int, int], int] = {}
        # (person_id, coco_class) -> timestamp of last query
        self._last_query_time: dict[tuple[int, int], float] = {}
        # (person_id, coco_class) -> cached match result
        self._confirmed: dict[tuple[int, int], list[dict]] = {}

    def update_seen(self, person_id: int, coco_class: int, frame_number: int):
        """Mark that this (person, product class) was seen in this frame."""
        key = (person_id, coco_class)
        last = self._last_frame.get(key, -999)
        if frame_number - last <= 2:  # allow 1-frame gap for detection flicker
            self._streak[key] = self._streak.get(key, 0) + 1
        else:
            self._streak[key] = 1
        self._last_frame[key] = frame_number

    def should_query(self, person_id: int, coco_class: int) -> bool:
        """Return True if we should fire an OpenSearch query for this pair."""
        key = (person_id, coco_class)

        # Already have a confirmed match
        if key in self._confirmed:
            return False

        # Need N consecutive frames
        if self._streak.get(key, 0) < self.min_consecutive_frames:
            return False

        # Debounce: don't re-query too soon
        last_q = self._last_query_time.get(key, 0)
        if time.time() - last_q < self.debounce_seconds:
            return False

        return True

    def record_query(self, person_id: int, coco_class: int):
        """Record that we just issued a query."""
        self._last_query_time[(person_id, coco_class)] = time.time()

    def record_match(self, person_id: int, coco_class: int, matches: list[dict]):
        """Cache confirmed match results."""
        if matches and matches[0].get("confidence", 0) >= self.min_confidence:
            self._confirmed[(person_id, coco_class)] = matches

    def get_cached_match(self, person_id: int, coco_class: int) -> Optional[list[dict]]:
        """Return cached match for frame annotation, or None."""
        return self._confirmed.get((person_id, coco_class))

    def cleanup_stale(self, active_person_ids: set[int]):
        """Remove entries for persons no longer tracked."""
        stale_keys = [k for k in self._streak if k[0] not in active_person_ids]
        for k in stale_keys:
            self._streak.pop(k, None)
            self._last_frame.pop(k, None)
            self._last_query_time.pop(k, None)
            self._confirmed.pop(k, None)


# ---------------------------------------------------------------------------
# Spatial overlap helpers
# ---------------------------------------------------------------------------
def check_product_person_overlap(
    product_box: np.ndarray,
    person_box: np.ndarray,
    iomin_threshold: float = 0.15,
    proximity_ratio: float = 0.3,
) -> bool:
    """
    Determine if a detected product is associated with (held by) a person.

    Checks:
    1. Product vertical center is within person bbox height (with 10% margin)
    2a. IoMin (intersection / product_area) >= threshold
    OR
    2b. Centroid distance from product center to person center < ratio * person_height
    """
    px1, py1, px2, py2 = product_box[:4]
    hx1, hy1, hx2, hy2 = person_box[:4]

    person_height = hy2 - hy1
    margin = person_height * 0.10

    # Vertical constraint: product center must be within person bbox height
    product_cy = (py1 + py2) / 2
    if product_cy < (hy1 - margin) or product_cy > (hy2 + margin):
        return False

    # Check IoMin (intersection area / product area)
    ix1 = max(px1, hx1)
    iy1 = max(py1, hy1)
    ix2 = min(px2, hx2)
    iy2 = min(py2, hy2)

    if ix1 < ix2 and iy1 < iy2:
        intersection = (ix2 - ix1) * (iy2 - iy1)
        product_area = max((px2 - px1) * (py2 - py1), 1)
        iomin = intersection / product_area
        if iomin >= iomin_threshold:
            return True

    # Check centroid proximity
    product_cx = (px1 + px2) / 2
    person_cx = (hx1 + hx2) / 2
    person_cy = (hy1 + hy2) / 2
    dist = ((product_cx - person_cx) ** 2 + (product_cy - person_cy) ** 2) ** 0.5
    if dist < proximity_ratio * person_height:
        return True

    return False
