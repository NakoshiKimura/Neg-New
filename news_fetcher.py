import os, requests, logging, json
from bs4 import BeautifulSoup
from utils import domain

log = logging.getLogger(__name__)

USER_AGENT = "VendorRiskBot/1.0 (Hackathon; contact: security@example.com)"

NEGATIVE_KEYWORDS = [
    "fraud", "bankruptcy", "insolvency", "cyber attack", "ransomware", "breach",
    "data leak", "money laundering", "lawsuit", "fine", "sanction", "regulator",
    "corruption", "bribery", "whistleblower", "recall", "outage", "pollution", "environmental"
]

def _headers():
    return {"User-Agent": USER_AGENT, "Accept":"application/json, text/xml, */*"}

def google_news_rss(vendor: str, lang: str = "en"):
    q = requests.utils.quote(f'{vendor} ({" OR ".join(NEGATIVE_KEYWORDS)})')
    url = f"https://news.google.com/rss/search?q={q}&hl={lang}"
    r = requests.get(url, headers=_headers(), timeout=15)
    items = []
    if r.status_code == 200:
        soup = BeautifulSoup(r.text, "xml")
        for it in soup.find_all("item"):
            link_text = it.link.text if it.link else ""
            items.append({
                "vendor": vendor,
                "title": it.title.text if it.title else "",
                "description": it.description.text if it.description else "",
                "url": link_text,
                "published_at": it.pubDate.text if it.pubDate else None,
                "language": lang,
                "source": (it.source.text if it.source else domain(link_text)),
                "region": None
            })
    return items

def newsapi_search(vendor: str, lang: str = "en"):
    key = os.environ.get("NEWSAPI_KEY")
    if not key:
        return []
    query = f'{vendor} AND ({" OR ".join(NEGATIVE_KEYWORDS)})'
    url = "https://newsapi.org/v2/everything"
    params = {"q": query, "language": lang if lang!="auto" else "en", "pageSize": 50, "sortBy": "publishedAt", "apiKey": key}
    r = requests.get(url, params=params, headers=_headers(), timeout=20)
    if r.status_code != 200:
        return []
    data = r.json()
    out = []
    for a in data.get("articles", []):
        out.append({
            "vendor": vendor,
            "title": a.get("title",""),
            "description": a.get("description",""),
            "url": a.get("url",""),
            "published_at": a.get("publishedAt"),
            "language": lang,
            "source": (a.get("source") or {}).get("name"),
            "region": None
        })
    return out

def bing_news(vendor: str, lang: str="en"):
    key = os.environ.get("BINGNEWS_KEY")
    if not key:
        return []
    url = "https://api.bing.microsoft.com/v7.0/news/search"
    headers = _headers()
    headers["Ocp-Apim-Subscription-Key"] = key
    params = {"q": f'{vendor} {" ".join(NEGATIVE_KEYWORDS)}', "mkt":"en-US", "count":50, "freshness":"Month"}
    r = requests.get(url, params=params, headers=headers, timeout=20)
    if r.status_code != 200:
        return []
    data = r.json()
    out = []
    for v in data.get("value", []):
        out.append({
            "vendor": vendor,
            "title": v.get("name",""),
            "description": (v.get("description") or ""),
            "url": v.get("url",""),
            "published_at": (v.get("datePublished") or None),
            "language": lang,
            "source": (v.get("provider",[{}])[0].get("name")),
            "region": None
        })
    return out

def load_demo():
    here = os.path.join(os.path.dirname(__file__), "sample_data", "sample_news.json")
    with open(here, "r", encoding="utf-8") as f:
        return json.load(f)

def fetch_vendor_news(vendor: str, lang_hint: str = "auto", mode: str = "auto"):
    all_items = []
    all_items += newsapi_search(vendor, lang="en")
    all_items += bing_news(vendor, lang="en")
    if not all_items or mode == "rss":
        all_items += google_news_rss(vendor, lang="en")
    return all_items
