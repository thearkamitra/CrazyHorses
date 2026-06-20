equired Inputs for the Backend Core
To make this system functional, the coding agent will require the following raw data points:
	1.	Client Conversation Logs: Transcripts or text exports from SwissHacks CRM.xlsx to initialize the Client DNA profiles.
	2.	Portfolio Baseline Data: Current asset weights, Valors, MICs, and ISINs from SwissHacks Portfolio Construction.xlsx.
	3.	The CIO Universe Document: The curated list of approved target assets and sub-asset-class benchmarks (Growth, Defensive, Balanced).
	4.	Live News Feed Event Objects: Raw JSON items containing a title, text body, and primary tickers/entities (from the Tenity News MCP or Event Registry).
# PLAN.md: Multi-Agent Wealth Advisory Backend Implementation

This blueprint provides the structural execution steps to stand up the asynchronous Python backend using FastAPI, LangGraph, and a relational database (SQLite/PostgreSQL) to power the multi-agent workbench.

## 1. System State & Data Contracts

The orchestration loop relies on a structured, centralized state payload passed between nodes in the graph:

```python
from typing import TypedDict, List, Dict, Any, Optional

class State(TypedDict):
    client_id: str
    client_dna: Dict[str, Any]         # Extracted preferences, restrictions, and core values
    current_portfolio: List[Dict]      # Positions, Valors, MICs, and weights
    incoming_news_item: Optional[Dict] # Active news payload under evaluation
    detected_alerts: List[Dict]        # Compliance/news flags triggered during execution
    valid_swap_options: List[Dict]     # Filtered, compliant CIO alternatives
    rm_interface_response: str         # Generated rationale or interactive query result

2. Phase-by-Phase Backend Implementation
Phase 1: Database Schema & Local Data Ingestion
•	[ ] 1.1. Database Scaffolding: Set up an SQLAlchemy/SQLModel database layer containing four core tables:
•	clients (ID, Name, Investment Mandate)
•	client_dna (Client ID, Extracted Values, Explicit Restrictions, Last Updated)
•	portfolios (Client ID, Valor, MIC, Asset Name, Sector, Weight, Market Value)
•	processed_news (News ID, Title, Source, Timestamp, Affected Assets, Sentiment Score)
•	[ ] 1.2. Ingestion Automation Script: Create a standalone utility to parse the local data sheets. Populate the clients, portfolios, and baseline client profiles into the database to serve as a local cache.
Phase 2: Building the Domain-Specific Agents (LangGraph Nodes)
•	[ ] 2.1. CRM Agent (Client DNA Builder):
•	Read the raw historical conversation logs for the specified client.
•	Execute a structured LLM extraction prompt (via Phoeniqs API) to capture explicit values and structural negative constraints (e.g., Räber: Averse to US Tech, Huber: Strictly Environmentalist/Anti-Deforestation).
•	Save the output object directly into the client_dna table.
•	[ ] 2.2. News Agent (Alert & Impact Evaluator):
•	Build a processing pipeline for newly encountered news items.
•	Use the LLM to cross-reference the text content of the news with the client's current holdings and underlying core values.
•	Output an impact report specifying: Is it relevant? (Yes/No), Which target asset is impacted? (Valor/MIC), and What is the specific conflict? Save this to the database history.
•	[ ] 2.3. Portfolio Agent & CIO Evaluator:
•	Map current allocations against the official CIO target distributions.
•	Identify standard target asset drift breaches exceeding the threshold limit: |Current - Target| > 2.0%.
•	Cross-examine current positions against incoming News Agent flags to verify if an asset has entered a state of conflict with the client's DNA.
•	[ ] 2.4. Strategic Swap Layer (The Custom Filter):
•	When a conflict or drift is detected, pull the official CIO Recommendation List.
•	Enforce Strict Hard-Stop Guardrails: Filter out any asset option that breaches the client's DNA profile first, regardless of its CIO rating. (e.g., If the CIO suggests rebalancing into a US Tech mega-cap, but the profile contains exclude_us_tech: true, the swapper must explicitly drop this candidate and source alternative sector matches).
•	[ ] 2.5. RM Interface Agent (Narrative & Explainability):
•	Construct an LLM synthesis node to draft tailored proposals for the advisor.
•	Generate clear, traceable rationales detailing why an asset is flagged for extraction, why a specific replacement was selected, and how the choice honors the client's personal restrictions.
Phase 3: Live API Endpoints
•	[ ] 3.1. REST Data Layer Enclaves: Build standard CRUD routes within FastAPI to fetch full portfolio views, active news histories, and active alert logs for the Next.js UI dashboard.
3. Strict Compliance Guardrail Implementation Detail
The core filtering logic in your asset allocator must implement a hard programmatic constraint step before calling the LLM synthesis layer, as illustrated below:
def filter_swap_universe(cio_recommendations: List[Dict], client_dna: Dict) -> List[Dict]:
    filtered_list = []
    forbidden_sectors = client_dna.get("restricted_sectors", [])
    forbidden_regions = client_dna.get("restricted_regions", []) # e.g., ["US"]
    
    for asset in cio_recommendations:
        # 1. Check regional exclusions (e.g., Räber's anti-US Tech stance)
        if asset.get("region") in forbidden_regions and asset.get("sector") == "Technology":
            continue
            
        # 2. Check ESG/Value alignment exclusions (e.g., Huber's deforestation check)
        if any(flag in forbidden_sectors for flag in asset.get("esg_flags", [])):
            continue
            
        filtered_list.append(asset)
        
    return filtered_list
