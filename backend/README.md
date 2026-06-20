Backend README
==============

Overview
--------
This backend contains the core data and agent orchestration for the CrazyHorses prototype:

- News ingestion and background news agent (`background_news_agent.py`) that polls EventRegistry/NewsAPI and persists headlines to the local SQLite DB.
- LLM integration via Phoeniqs (`agents.call_llm()` in `agents.py`).
- SIX/fastMCP instrument resolution via `six_mcp_client.py`.
- A minimal LangGraph-style pipeline for per-article processing (`langgraph_pipeline.py`).
- Helpers to suggest and apply client profile updates from transcriptions (`profile_update.py`).

Repository layout (backend)
--------------------------
- `background_news_agent.py` — polling daemon and entry point. Use `--run-once` for one-off runs.
- `news_api.py` — wrapper to call EventRegistry (`/article/getArticles`) and fall back to NewsAPI.
- `agents.py` — LLM helper functions, news evaluation, swap narrative generation.
- `six_mcp_client.py` — wrapper for SIX MCP/fastMCP calls (async helpers + `run_sync`).
- `langgraph_pipeline.py` — minimal pipeline that runs ingest → match profiles → resolve instruments → find impacted assets → propose replacements → persist alerts.
- `profile_update.py` — suggest/apply ClientDNA updates via LLM.
- `database.py` — SQLAlchemy models and local SQLite DB (`crazyhorses.db`).

Environment variables
---------------------
Create a `.env` at repo root or export the following vars in your shell before running the agent:

- `PHOENIQS_API_KEY` — required for LLM calls (Phoeniqs). If not present, LLM calls fall back to offline heuristics.
- `PHOENIQS_API_URL` — default `https://maas.phoeniqs.com/v1`.
- `PHOENIQS_MODEL` — default `inference-gpt-oss-120b`.
- `NEWSAPI_KEY` — EventRegistry / NewsAPI key. The code accepts `NEWSAI_API_URL` pointing to EventRegistry and posts `apiKey` in the body.
- `NEWSAI_API_URL` — if set to EventRegistry URL (e.g. `https://eventregistry.org/api/v1`), the importer will call `/article/getArticles`.
- `SIX_MCP_TOKEN` and `SIX_MCP_URL` — for fastMCP calls (optional). If not provided, instrument resolution falls back to no-op.

How to run (local dev)
----------------------
Activate the backend virtualenv then run once:

```bash
source backend/.venv/bin/activate
# load .env into env (optional)
set -a && source .env && set +a
python backend/background_news_agent.py --run-once
```

Run as a long-lived daemon (polls every ~2 minutes):

```bash
source backend/.venv/bin/activate
set -a && source .env && set +a
python backend/background_news_agent.py
```

Trigger LangGraph pipeline manually (example):

```python
from backend.langgraph_pipeline import run_pipeline
article = {"id":"https://example.com/foo","title":"Sample headline","url":"https://example.com/foo","publishedAt":"2026-06-20T00:00:00Z"}
run_pipeline(article)
```

Database (SQLite) — schema and fields
-------------------------------------
The backend uses `backend/crazyhorses.db` (SQLite). Key tables the frontend will read:

- `clients` — client basic info
  - `id` (TEXT PRIMARY KEY) — client id (e.g. `schneider`)
  - `name` (TEXT)
  - `investment_mandate` (TEXT) — e.g. `Defensive`, `Balanced`, `Growth`

- `client_dna` — client profile used for matching
  - `client_id` (TEXT PRIMARY KEY)
  - `extracted_values` (TEXT) — JSON array of strings
  - `restricted_sectors` (TEXT) — JSON array of strings
  - `restricted_regions` (TEXT) — JSON array of strings
  - `restricted_esg` (TEXT) — JSON array of strings
  - `background` (TEXT)
  - `communication_style` (TEXT) — `analytical` or `inspiring`
  - `last_updated` (DATETIME)

- `portfolios` — portfolio positions
  - `id` (INTEGER PRIMARY KEY)
  - `client_id` (TEXT) — foreign key to `clients.id`
  - `valor` (TEXT) — SIX valor identifier
  - `mic` (TEXT)
  - `ticker` (TEXT)
  - `asset_name` (TEXT)
  - `sector` (TEXT)
  - `sub_asset_class` (TEXT)
  - `region` (TEXT)
  - `current_weight` (REAL)
  - `target_weight` (REAL)
  - `current_value_chf` (REAL)
  - `target_value_chf` (REAL)
  - `isin` (TEXT)
  - `is_conflict` (BOOLEAN)

- `cio_recommendations` — CIO list used to propose replacements
  - `id` (INTEGER PRIMARY KEY)
  - `rating` (TEXT) — `BUY|HOLD|SELL`
  - `asset_class`, `sub_asset_class`, `region`, `industry_group` (TEXT)
  - `issuer_asset` (TEXT) — human-friendly name for replacement
  - `cio_view` (TEXT)
  - `yahoo_ticker` (TEXT)
  - `valor`, `mic` (TEXT)

- `processed_news` — ingested headlines and LLM evaluation results
  - `id` (TEXT PRIMARY KEY) — article `url` when available, otherwise SHA256(title+publishedAt)
  - `title` (TEXT)
  - `source` (TEXT)
  - `timestamp` (DATETIME)
  - `affected_assets` (TEXT) — JSON array of resolved tickers/valors or suggested replacements
  - `sentiment_score` (REAL)
  - `conflict_reason` (TEXT)

Notes for the frontend
----------------------
- The frontend can read `processed_news` to list recent headlines and `affected_assets` to surface alerts.
- Use `portfolios` joined with `client_dna` and `clients` to show why an alert affected a client (e.g., matching `restricted_sectors`).
- For proposed replacements, `processed_news.affected_assets` may contain suggested asset names; additionally the `langgraph_pipeline` provides richer proposals via `proposals` when called directly.

Suggested queries
-----------------
- Recent headlines with alerts:
  ```sql
  SELECT id,title,source,timestamp,affected_assets FROM processed_news ORDER BY timestamp DESC LIMIT 50;
  ```

- Client portfolio and conflicts:
  ```sql
  SELECT * FROM portfolios WHERE client_id = 'schneider' ORDER BY current_value_chf DESC;
  ```

Next steps / TODO
-----------------
- Add an API layer (FastAPI/Flask) exposing the key queries and manager endpoints (apply profile update, review alerts). Currently the backend provides helpers and scripts; a thin HTTP API will make frontend integration straightforward.
- Add tests and a `backend/README.md` example for health checks.

If you want, I can add a minimal FastAPI app exposing these endpoints next.
# CrazyHorses Backend
