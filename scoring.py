import yaml, os
from utils import recent_weight, source_weight

DEFAULT_WEIGHTS = {
    "high": 1.0,
    "medium": 0.65,
    "low": 0.35
}

def load_categories():
    path = os.path.join(os.path.dirname(__file__), "assets", "categories.yaml")
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

CATS = load_categories()

BUCKET = {}
for bkt, labs in CATS.items():
    for l in labs:
        BUCKET[l.lower()] = bkt

def bucket_for(label: str):
    return BUCKET.get((label or "").lower(), "low")

def risk_score(label: str, published_at: str, url: str, volume_factor: float = 1.0):
    bkt = bucket_for(label)
    sev = DEFAULT_WEIGHTS.get(bkt, 0.3)                # 0..1
    rec = recent_weight(published_at)                   # 0..1
    src = source_weight(url)                            # 0..1
    val = 100.0 * (0.55*sev + 0.25*rec + 0.15*src + 0.05*min(volume_factor, 2.0)/2.0)
    return round(min(max(val, 0.0), 100.0), 1)
