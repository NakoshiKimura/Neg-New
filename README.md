# Vendor Risk News Monitor (Multilingual) — Hackathon Toolkit

A **Streamlit** dashboard that scans the web for **negative news** about a list of vendors (Fraud, Bankruptcy, Cyber‑crime, etc.),
summarizes headlines **in multiple languages**, assigns a **risk score**, and shows an **interactive dashboard** with drill‑downs,
publication dates, regions, links, and export to Excel.

## Highlights
- **Multilingual**: auto‑detect language; translate to English for summary and scoring.
- **Zero‑Shot Classification** (multilingual) to tag risks like *Fraud*, *Bankruptcy*, *Cyber attack*, *Data breach*, *Corruption*, etc.
- **Explainable Scoring** combining **severity**, **recency**, **source popularity**, and **volume**.
- **Deduplication** by semantic similarity to reduce noise.
- **Demo Mode** with included sample data (no API keys needed).
- **Vendor filters**, **region filters**, **severity buckets**, **time windows**.
- **Export** results to Excel.

## Project Structure
```
vendor-risk-news-tool/
├── app.py
├── nlp.py
├── news_fetcher.py
├── scoring.py
├── utils.py
├── requirements.txt
├── README.md
├── assets/
│   └── categories.yaml
└── sample_data/
    ├── vendors.csv
    └── sample_news.json
```

## Quickstart (Demo Mode — No keys needed)
```bash
pip install -r requirements.txt
streamlit run app.py
```
- In the sidebar, toggle **Demo Mode** to ON. Click **Run Scan**.

## Real Mode (Bring your keys)
Set one or more of these environment variables (or paste into the Streamlit sidebar):
- `NEWSAPI_KEY` — NewsAPI.org
- `BINGNEWS_KEY` — Microsoft Bing News Search
- `SERPAPI_KEY` — SerpAPI (Google News)
- Optional proxies: `HTTP_PROXY`, `HTTPS_PROXY`

Then run:
```bash
streamlit run app.py
```

## How it works (high level)
1. **Fetch News** per vendor with language hints → `news_fetcher.py`
2. **Normalize** & **Deduplicate** (semantic + URL domain + title match) → `utils.py`
3. **Classify** risk category with **zero‑shot** XLM‑RoBERTa → `nlp.py`
4. **Summarize** (mT5 or MBART; falls back to extractive) → `nlp.py`
5. **Score** the severity (0–100) using category weights + recency decay + source popularity → `scoring.py`
6. **Render Dashboard** with KPIs, filters, table, and charts → `app.py`

## Notes
- All models are multilingual. First run downloads models (caches under `~/.cache/huggingface`).
- For hackathon time, the **Demo Mode** lets judges see the full flow offline.
- Replace or add fetchers: GDELT, MediaCloud, web-scrapers (respect robots.txt).
- This is a reference build: adjust thresholds, categories, and scoring for your org.

## Security & Compliance
- Respect terms of service for news APIs. Store only necessary metadata.
- Consider whitelisting domains and profanity/PII filtering for production.
- Add audit logs if used in regulated environments.

## License
MIT — feel free to hack and extend.
