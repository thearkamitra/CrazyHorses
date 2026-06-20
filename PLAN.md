### Stack Components
*   **Frontend:** Next.js (TypeScript, Tailwind CSS). Contains the RM Dashboard, live client DNA view, portfolio swap panel, narrative composer, and active voice streamer.
*   **Backend:** Python 3.11+ (FastAPI). Selected for native async compatibility with LangGraph and low-latency WebSocket connections.
*   **Orchestration Framework:** **LangGraph**. Coordinates state-machine driven multi-agent loops required by banking environments.
*   **Voice/STT Engine:** `whisperx` running natively on the macOS host engine to leverage Apple Silicon (MPS) hardware acceleration, with a local simulation fallback.
*   **Reference Codebase (`external_codebase/`):** 
    *   `external_codebase/data/`: Official SwissHacks CRM and Portfolio Excel workbooks.
    *   `external_codebase/docs/`: PDF deep-dive decks and SIX MCP developer reference documentation.
    *   `external_codebase/demo/`: TS/Express starter wireframe demonstrating tools usage for Phoeniqs LLM, SIX streamable-http MCP (`tools/call` JSON-RPC), and Event Registry news REST API (`/article/getArticles`).

---

## 2. Phase-by-Phase Implementation Plan

### Phase 1: Environment Setup & Infrastructure (Hours 0 - 4)
*   [x] **1.1. Host Configuration:** Ensure `Ollama` is shut down to free up unified memory. Configure Python virtual environment on the macOS host system for native execution of audio tools.
*   [x] **1.2. API Validation:** Validate credentials from `demo/.env.example` inside the Python backend config (`PHOENIQS_API_KEY`, `SIX_MCP_BEARER_TOKEN`, `EVENT_REGISTRY_API_KEY`).
*   [x] **1.3. Mock Data Ingestion:** Convert `SwissHacks CRM.xlsx` and `SwissHacks Portfolio Construction.xlsx` into JSON structures within the backend directory (`crm_data.json`) for fast agent indexing. Parse the 4 key personas (*Schneider, Huber, Räber, Ammann*).
*   [x] **1.4. Docker Setup:** Scaffold Dockerfiles for the Next.js frontend and the core FastAPI backend, including `docker-compose.yml` for multi-container orchestration.

### Phase 2: Multi-Agent Core Engine (Hours 4 - 14)
Using LangGraph, build a deterministic multi-agent state graph consisting of:
*   [x] **2.1. Client DNA (CRM) Agent:** Parses historical raw logs to compile structured client profiles (values, ESG flags, risk boundaries).
*   [x] **2.2. Portfolio Agent:** Queries current allocations using Valor/MIC keys. Flags mandate drift violations and proposed asset swaps.
*   [x] **2.3. News & Trigger Agent:** Monitors incoming news events and queries transcripts to calculate impact score against holding weights.
*   [x] **2.4. Asset Swap & Message Agent:** Matches flagged holdings, identifies clean asset swaps, and generates two tailored communication narratives (Data-driven vs. Values-led).
*   [x] **2.5. Main Orchestrator Node:** Evaluates the runtime context state and coordinates execution transitions between agents, updating active UI hints.

### Phase 3: Real-Time Voice Processing Pipeline (Hours 14 - 22)
*   [x] **3.1. Web Audio Streamer:** Implement a utility in Next.js using `navigator.mediaDevices.getUserMedia` to chunk raw audio and push it over a WebSocket connection.
*   [x] **3.2. Asynchronous Audio Ingestion:** Build a FastAPI WebSocket route (`/api/stream/call`) that streams incoming audio directly to the local Faster-Whisper/WhisperX pipeline.
*   [x] **3.3. Transcription Trigger:** Emit text phrases on voice pauses or explicit stop signals, feeding them directly into the LangGraph state.
*   [x] **3.4. Dynamic State Push:** When a trigger keyword is intercepted, backend updates active state and pushes structural context hints back up to the frontend UI.

### Phase 4: Frontend Development & RM Dashboard UI (Hours 22 - 34)
Design an clean, trustworthy executive interface:
*   [x] **4.1. Executive Workspace Overview:** High-level list of the 4 client personas showing risk badges and active alert indicators.
*   [x] **4.2. Client DNA Panel:** Deep dive view visualizing parsed CRM records alongside explicit values/mandates.
*   [x] **4.3. Portfolio & Swap Panel:** Interactive table tracking target allocations vs drifted current allocations and proposed swaps.
*   [x] **4.4. Live Call Simulation Widget:** A sidebar interface containing a mic toggle, CSS audio wave animation, and preset simulation text injection buttons.
*   [x] **4.5. Narrative Composer:** Side-by-side drafts of the personalized advisory letter with copy draft buttons.

### Phase 5: Verification, Refinement & Presentation Preparation (Hours 34 - 44)
*   [x] **5.1. End-to-End Stress Testing:** Run through the mock scenarios. Verify that REST APIs and WS sockets connect.
*   [x] **5.2. Audit Trail Integration (Explainability):** Add visual explainability on swaps using raw logs from the LangGraph agent chain.
*   [x] **5.3. Latency Optimization:** Cache reference data lookups from local json database to prevent UI stutters.
*   [/] **5.4. Final Slide Deck Alignment:** Take screen captures and record video snippets of the functional system reacting to audio inputs.

### Phase 6: Chiron Branding & Landing Page (Hours 44 - 48)
*   [ ] **6.1. Root Landing Page:** Create a visual landing page introducing "Chiron" at `/`. Use metallic gradient typography. Explain how Chiron integrates client values, bank mandates, and live news.
*   [ ] **6.2. Start Demo Button:** Add a premium CTA button on the landing page that routes directly to `/dashboard`.
*   [ ] **6.3. Return to Landing Button:** Provide a return navigation button on the dashboard.

### Phase 7: AI Client Conversational Dialogue (Hours 48 - 52)
*   [ ] **7.1. Dialog Simulator Backend:** Rework python LangGraph agents to generate conversational client responses ("voice text") playing the client's persona (Schneider, Huber, Räber, Ammann) in reply to the RM's proposals.
*   [ ] **7.2. Frontend Client Speech Synthesis:** Implement HTML5 Web Speech API integration (`speechSynthesis`) to speak the client's dialogue text aloud in Safari.
*   [ ] **7.3. Dynamic Q&A Pathing:** Add presets simulating conversations between the RM and the AI-client.

---

## 3. Specific Multi-Agent State Definition

The system state tracker inside `state.py` must enforce the following payload layout across nodes:

```python
from typing import TypedDict, List, Dict, Any

class AgentWorkflowState(TypedDict):
    client_id: str
    crm_dna: Dict[str, Any]            # Extracted values, goals, exclusions
    portfolio_holdings: List[Dict]     # Valor, MIC, current weights, drifted status
    active_alerts: List[Dict]          # Triggered news events or mandate violations
    proposed_swaps: List[Dict]         # Stock conflicts linked to replacement recommendations
    generated_narratives: Dict[str, str] # 'analytical' and 'inspiring' generated copy
    call_transcript_buffer: str       # Real-time voice pipeline text feed
    ui_hints: List[str]                # Real-time recommendations pushed to dashboard
    client_verbal_response: str        # Verbal response spoken by the simulated AI-client
```
