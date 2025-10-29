import hashlib, math, logging
from urllib.parse import urlparse
from dateutil import parser as dtparser
import dateparser
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

log = logging.getLogger(__name__)

def parse_date_any(s):
    if not s:
        return None
    try:
        return dtparser.parse(s)
    except Exception:
        try:
            return dateparser.parse(s)
        except Exception:
            return None

def domain(url: str) -> str:
    try:
        return urlparse(url).netloc.lower().replace("www.","")
    except Exception:
        return ""

def hash_text(*parts):
    t = " ".join([p or "" for p in parts]).strip().lower()
    return hashlib.sha1(t.encode("utf-8")).hexdigest()

def de_dup(records, title_key="title", url_key="url", threshold=0.82):
    # Deduplicate by URL exact & fuzzy title similarity.
    if not records:
        return records
    seen = set()
    uniq = []
    for r in records:
        u = r.get(url_key,"")
        if u and u not in seen:
            seen.add(u)
            uniq.append(r)
        elif not u:
            uniq.append(r)

    titles = [str(x.get(title_key,"")) for x in uniq]
    if len(titles) <= 1:
        return uniq

    vec = TfidfVectorizer(min_df=1, stop_words="english").fit_transform(titles)
    sim = cosine_similarity(vec)

    keep = []
    dropped = set()
    for i in range(len(uniq)):
        if i in dropped:
            continue
        for j in range(i+1, len(uniq)):
            if sim[i,j] >= threshold:
                dropped.add(j)
        keep.append(uniq[i])
    return keep

def recent_weight(published_at, now=None, half_life_days=30):
    ts = parse_date_any(published_at)
    if ts is None:
        return 0.5
    import datetime as dt
    now = now or dt.datetime.utcnow()
    days = (now - ts).days
    return math.exp(-math.log(2)*days/half_life_days)

POPULAR_SOURCES = {
    "reuters.com": 1.0,
    "apnews.com": 0.95,
    "bloomberg.com": 0.95,
    "wsj.com": 0.9,
    "cnn.com": 0.8,
    "bbc.com": 0.85,
}

def source_weight(url):
    d = domain(url)
    return POPULAR_SOURCES.get(d, 0.7)

def safe_get(d, *keys, default=None):
    for k in keys:
        if d is None:
            return default
        d = d.get(k, None)
    return d if d is not None else default
