# Chiron Advisory - Wealth Management Co-pilot

**Developed for the Swisshacks Hackathon 2026 — Challenge: SIX Group Financial Data Integration**

Chiron is a hyper-personalized wealth advisory co-pilot that helps Relationship Managers (RMs) scale bespoke client portfolio management while strictly adhering to bank investment mandates and values-led ESG boundaries.

---

## 🌟 The Challenge & Solution

Wealth management relationship managers face a scaling paradox: **true personalization does not scale**. Manually tracking regulatory recalls, geopolitical issues, and ESG controversies across hundreds of stock positions is highly error-prone. Additionally, ensuring every proposed trade aligns with geographical/sector limits (e.g. max 20% US equities) and is selected from compliant CIO recommendation list is complex.

**Chiron bridges this gap by integrating SIX Group's financial data APIs via the Model Context Protocol (MCP)**:
- **Enriched Ingestion**: Auto-resolves Valor codes, Market Identifier Codes (MICs), and ISINs against the live SIX MCP server during client portfolio imports.
- **Dynamic Re-pricing & Compliance Auditing**: Recalculates portfolio drifts dynamically based on live or EOD asset pricing from the SIX MCP snapshot tool.
- **Supervisor-Connected News Agent**: Connects a junior evaluation agent and a compliance supervisor agent to evaluate news impacts against a client's personalized ESG exclusions.
- **Automated Compliant Swaps**: Recommends compliant replacement assets in the exact same sector from the bank's active CIO list.
- **Advisory Narrative Composer**: Generates tailored communication pitches aligned to the client's profile (Analytical vs. Inspiring).

---

## 🛠️ Technical Stack

- **Frontend**: Next.js (React), Tailwind CSS, Lucide icons, WebSockets.
- **Backend**: FastAPI (Python), LangGraph (Multi-Agent framework), SQLite (Database), SQLAlchemy (ORM).
- **LLM/MaaS**: Phoeniqs (inference-gpt-oss-120b model).
- **Data Integration**: FastMCP client connecting to the streamable-http **SIX Group MCP Server**.

---

## 🏗️ Architecture & Multi-Agent Design

Chiron uses a deterministic state graph orchestrator powered by **LangGraph**:

```mermaid
graph TD
    A[CRM Ingestion] -->|Extract DNA Profile| B[Client DNA Node]
    B --> C[Portfolio Re-pricing Node]
    C -->|Fetch SIX MCP Prices & Drifts| D[News Trigger Node]
    D -->|Supervisor-Connected News Agent Checks| E[Asset Swap Node]
    E -->|CIO Recommended Replacement| F[Narrative Node]
    F -->|Generate Analytical & Inspiring Drafts| G[RM Workbench UI]
```

1. **CRM DNA Agent**: Analyzes meeting notes to build a profile of values, background, risk, and exclusions.
2. **Pricing & Drift Audit**: Calls SIX MCP `end_of_day_snapshot` to update current weights and flag target deviations.
3. **Supervisor News Agent**: Inspects global headlines. A Junior News Agent proposes conflicts; a Compliance Supervisor Agent validates/approves the violation before notifying the RM.
4. **Strategic Swapper**: Filters active CIO recommendations for same-sector compliant buy alternatives.
5. **Narrative Composer**: Drafts side-by-side pitches.

---

## 🚀 Getting Started

### Prerequisites
- Python 3.12+
- Node.js 18+
- `uv` (Fast Python package installer)

### 1. Environment Configurations
Configure the `.env` file at the root of the workspace:
```ini
SIX_MCP_TOKEN=your_six_mcp_bearer_token
SIX_MCP_URL=https://ca-mcpwebapi-tools.nicepebble-599ed11f.westeurope.azurecontainerapps.io/mcp
PHOENIQS_API_KEY=your_phoeniqs_key
PHOENIQS_API_URL=https://maas.phoeniqs.com/v1
PHOENIQS_MODEL=inference-gpt-oss-120b
```

### 2. Backend Setup
1. Initialize the virtual environment and install packages:
   ```bash
   cd backend
   uv venv
   source .venv/bin/activate
   uv pip install -r requirements.txt
   ```
2. Ingest the raw data (resolves and enriches files using SIX MCP lookup tools):
   ```bash
   python ingest_data.py
   ```
3. Start the FastAPI backend server:
   ```bash
   python -m uvicorn app:app --port 8000 --reload
   ```

### Backend API (FastAPI)

The backend exposes the HTTP API used by the frontend and admin tools. The server module is `app:app` and must be started from the `backend/` directory (imports are flat, e.g. `from state import ...`):

```bash
cd backend
source .venv/bin/activate
uvicorn app:app --port 8000 --reload
```

Endpoints:
- `GET /api/clients` — list available client personas.
- `GET /api/client/{client_id}` — full CRM + portfolio state for a client (query param `refresh`).
- `POST /api/client/{client_id}/chat` — body `{message}`; appends to the transcript and re-runs the workflow.
- `POST /api/client/{client_id}/reset` — reset the cached state graph for a client.
- `POST /api/client/{client_id}/simulate-news` — body `{headline}`; runs a supervisor compliance check.
- `GET /api/news/recent` — list recent `ProcessedNews` rows (query param `limit`).
- `GET /api/clients/{client_id}/portfolio` — return client profile and portfolio positions.
- `POST /api/profile/suggest?client_id=...` — body `{summary}` (or `{transcription: {summary}}`) returns a suggested `ClientDNA` patch.
- `POST /api/profile/apply?client_id=...` — body `{patch: {...}}` applies the approved profile patch to the DB.
- `GET /api/health` — quick health checks for Phoeniqs, SIX MCP config, and DB connectivity.
- `GET /api/resolve?q=search` — convenience endpoint that calls the SixMcpClient resolver.

The frontend can call these endpoints to populate the RM workbench and to request/apply suggested profile updates.

### 3. Background News Daemon Setup
Start the background daemon process which checks and updates client portfolios for breaking news violations every 2 minutes:
```bash
cd backend
source .venv/bin/activate
PYTHONPATH=. python background_news_agent.py
```

### 4. Frontend Setup
1. Install dependencies:
   ```bash
   cd frontend
   npm install
   ```
2. Launch the Next.js development server:
   ```bash
   npm run dev
   ```
3. Open [http://localhost:3000](http://localhost:3000) (Workbench dashboard runs at [http://localhost:3000/dashboard](http://localhost:3000/dashboard)).

---

## 🧪 Verification & Testing
To test the LangGraph workflow execution directly:
```bash
cd backend
PYTHONPATH=. ./.venv/bin/python test_graph.py
```
This will print out a step-by-step trace of client portfolio pricing, drift evaluations, news supervisor audits, and swap generation.
