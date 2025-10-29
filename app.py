import os, io, json, pandas as pd, streamlit as st
from utils import de_dup, parse_date_any, domain
from news_fetcher import fetch_vendor_news, load_demo
from nlp import classify, summarize, autodetect_lang
from scoring import risk_score, bucket_for

st.set_page_config(page_title="Vendor Risk News Monitor", page_icon="🛰️", layout="wide")

st.markdown("## 🛰️ Vendor Risk News Monitor (Multilingual)")
st.caption("Hackathon-ready demo — scans vendors, classifies negative news, summarizes, and scores risk.")

with st.sidebar:
    st.header("⚙️ Settings")
    demo_mode = st.toggle("Demo Mode (offline sample)", value=True)
    st.caption("Turn OFF to use your API keys and fetch real news.")
    vendors_file = st.file_uploader("Upload Vendors CSV (column: Vendor)", type=["csv"])
    st.divider()
    newsapi_key = st.text_input("NEWSAPI_KEY", os.environ.get("NEWSAPI_KEY",""), type="password")
    bing_key = st.text_input("BINGNEWS_KEY", os.environ.get("BINGNEWS_KEY",""), type="password")
    serp_key = st.text_input("SERPAPI_KEY (optional)", os.environ.get("SERPAPI_KEY",""), type="password")
    if newsapi_key: os.environ["NEWSAPI_KEY"] = newsapi_key
    if bing_key: os.environ["BINGNEWS_KEY"] = bing_key
    if serp_key: os.environ["SERPAPI_KEY"] = serp_key
    max_per_vendor = st.slider("Max articles per vendor (post-dedup)", 1, 50, 10)
    run_scan = st.button("🚀 Run Scan")

def load_vendors(df=None):
    if df is not None and "Vendor" in df.columns:
        return df["Vendor"].dropna().astype(str).str.strip().unique().tolist()
    sample_vendors = pd.read_csv(os.path.join("sample_data","vendors.csv"))
    return sample_vendors["Vendor"].tolist()

def to_excel(df: pd.DataFrame) -> bytes:
    out = io.BytesIO()
    with pd.ExcelWriter(out, engine="openpyxl") as xw:
        df.to_excel(xw, index=False, sheet_name="News")
    return out.getvalue()

@st.cache_data(show_spinner=False)
def classify_and_score(rows):
    out = []
    for r in rows:
        text = " ".join([r.get("title",""), r.get("description","")]).strip()
        lang = r.get("language") or autodetect_lang(text or r.get("title",""))
        cls = classify(text or r.get("title",""))
        label = cls["label"]
        summary = summarize(text or r.get("title",""))
        score = risk_score(label=label, published_at=r.get("published_at"), url=r.get("url"))
        out.append({
            **r,
            "detected_lang": lang,
            "label": label,
            "bucket": bucket_for(label),
            "summary": summary,
            "score": score
        })
    return out

def main():
    if not run_scan:
        st.info("Upload your vendor list and click **Run Scan** to begin. Or try Demo Mode.")
        st.stop()

    # Vendors
    vdf = pd.read_csv(vendors_file) if vendors_file is not None else None
    vendors = load_vendors(vdf)

    # Fetch
    if demo_mode:
        rows = load_demo() * 2
    else:
        rows = []
        for v in vendors:
            items = fetch_vendor_news(v)
            items = de_dup(items)[:max_per_vendor]
            rows.extend(items)

    if not rows:
        st.warning("No articles found. Try Demo Mode or add API keys.")
        st.stop()

    with st.spinner("Running multilingual classification and summarization..."):
        enriched = classify_and_score(rows)

    df = pd.DataFrame(enriched)
    df["Published"] = df["published_at"].apply(lambda x: parse_date_any(x))
    df["SourceDomain"] = df["url"].apply(lambda x: domain(x))

    c1, c2, c3, c4 = st.columns(4)
    with c1: st.metric("Vendors scanned", len(vendors))
    with c2: st.metric("Articles", len(df))
    with c3: st.metric("High Severity (score ≥ 70)", int((df["score"] >= 70).sum()))
    with c4: st.metric("Unique sources", df["SourceDomain"].nunique())

    st.divider()

    f1, f2, f3 = st.columns(3)
    with f1: vendor_filter = st.multiselect("Filter by Vendor", sorted(df["vendor"].dropna().unique().tolist()))
    with f2: bucket_filter = st.multiselect("Filter by Severity Bucket", ["high","medium","low"], default=["high","medium","low"])
    with f3: min_score = st.slider("Minimum Score", 0, 100, 0)

    mask = pd.Series([True]*len(df))
    if vendor_filter: mask &= df["vendor"].isin(vendor_filter)
    if bucket_filter: mask &= df["bucket"].isin(bucket_filter)
    if min_score: mask &= df["score"] >= min_score

    view = df[mask].copy().sort_values(["score","Published"], ascending=[False, False])

    st.subheader("Severity distribution")
    st.bar_chart(view.groupby("bucket")["url"].count())

    st.subheader("Top Vendors by Risk (avg score)")
    top = view.groupby("vendor")["score"].mean().sort_values(ascending=False).head(10)
    st.bar_chart(top)

    st.subheader("Results")
    show_cols = ["vendor","label","bucket","score","title","summary","Published","source","region","url","SourceDomain","detected_lang"]
    st.dataframe(view[show_cols], use_container_width=True)

    excel_bytes = to_excel(view[show_cols])
    st.download_button("⬇️ Download Excel", data=excel_bytes, file_name="vendor_risk_news.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

if __name__ == "__main__":
    main()
