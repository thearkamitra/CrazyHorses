import os
import sys
import json
import base64
import hashlib
import tempfile

# Force UTF-8 console so logging/printing non-Latin news headlines never crashes
# on Windows' default cp1252 stdout.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Load .env from the workspace root before importing modules that read env vars
_base_dir = os.path.dirname(os.path.abspath(__file__))
_env_path = os.path.join(os.path.abspath(os.path.join(_base_dir, "..")), ".env")
if os.path.exists(_env_path):
    with open(_env_path, "r") as _f:
        for _line in _f:
            if "=" in _line and not _line.startswith("#"):
                _k, _v = _line.strip().split("=", 1)
                os.environ.setdefault(_k.strip(), _v.strip())

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, List

from state import AgentWorkflowState
from graph import graph_app

app = FastAPI(title="CrazyHorses Backend API")

# Enable CORS for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    import asyncio
    from logger import get_logger
    
    async def preload_all_prices():
        from database import SessionLocal, PortfolioPosition
        from six_mcp_client import SixMcpClient
        session = SessionLocal()
        logger = get_logger("startup_preloader")
        try:
            # 1. Preload schneider first
            schneider_positions = session.query(PortfolioPosition).filter(PortfolioPosition.client_id == "schneider").all()
            schneider_listings = set()
            for pos in schneider_positions:
                is_mock = pos.valor.startswith("VAL") if pos.valor else True
                if not is_mock and pos.valor and pos.mic:
                    schneider_listings.add((pos.valor, pos.mic))
            
            logger.info(f"Preloading {len(schneider_listings)} listings for default client 'schneider'...")
            mcp_client = SixMcpClient()
            for valor, mic in schneider_listings:
                try:
                    await mcp_client.get_stock_price(valor, mic)
                except Exception as e:
                    logger.error(f"Failed to preload {valor}_{mic}: {e}")
            logger.info("Schneider preloading completed.")
            
            # 2. Wait 5 seconds, then preload other positions slowly
            await asyncio.sleep(5.0)
            
            other_positions = session.query(PortfolioPosition).filter(PortfolioPosition.client_id != "schneider").all()
            other_listings = set()
            for pos in other_positions:
                is_mock = pos.valor.startswith("VAL") if pos.valor else True
                if not is_mock and pos.valor and pos.mic:
                    other_listings.add((pos.valor, pos.mic))
            
            # Remove any already loaded listings to avoid duplicate calls
            other_listings = other_listings - schneider_listings
            
            logger.info(f"Preloading remaining {len(other_listings)} unique listings in background...")
            for valor, mic in other_listings:
                try:
                    await mcp_client.get_stock_price(valor, mic)
                    # Add a delay between other preloads to leave rate limit available for user requests
                    await asyncio.sleep(0.5)
                except Exception as e:
                    logger.error(f"Failed to preload {valor}_{mic}: {e}")
            logger.info("All preloading completed successfully.")
        except Exception as e:
            logger.error(f"Preloading error: {e}")
        finally:
            session.close()

    async def seed_vector_store():
        from logger import get_logger
        logger = get_logger("startup_vector_seed")
        try:
            from agents import index_all_clients
            await asyncio.to_thread(index_all_clients)
            logger.info("Vector store seeded with clients (tags + holdings).")
        except Exception as e:
            logger.error(f"Vector store seeding failed: {e}")

    asyncio.create_task(preload_all_prices())
    asyncio.create_task(seed_vector_store())

# In-memory session state dictionary
sessions: Dict[str, AgentWorkflowState] = {}

import datetime
from database import SessionLocal, Client, PortfolioPosition, ProcessedNews, ClientStateCache, NarrativeCache, ClientNewsVerdict
from agents import get_or_build_client_dna, evaluate_news_with_supervisor
from profile_update import suggest_profile_update, apply_profile_update
from six_mcp_client import SixMcpClient, run_sync

class ClientResponse(BaseModel):
    client_id: str
    name: str
    risk_profile: str
    esg_focus: str
    background: str

class ChatPayload(BaseModel):
    message: str

class SimulateNewsPayload(BaseModel):
    headline: str

def format_client_details(client: Client, state: AgentWorkflowState, total_value: float) -> Dict[str, Any]:
    conflict_stock = ""
    recommended_replacement = ""
    replacement_name = ""
    reason = ""
    
    if state.get("proposed_swaps"):
        swap = state["proposed_swaps"][0]
        conflict_stock = swap.get("conflict_stock", "")
        recommended_replacement = swap.get("recommended_replacement", "")
        replacement_name = swap.get("replacement_name", "")
        reason = swap.get("reason", "")
        
    # Derive ESG focus dynamically from loaded crm_dna.restricted_esg
    esg_list = state["crm_dna"].get("restricted_esg", [])
    esg_focus = esg_list[0] if esg_list else "Standard"

    return {
        "client_id": client.id,
        "name": client.name,
        "risk_profile": client.investment_mandate,
        "esg_focus": esg_focus,
        "mandate_rules": state["crm_dna"].get("mandate_rules", []),
        "background": state["crm_dna"].get("background", ""),
        "active_alerts": state.get("active_alerts", []),
        "portfolio": {
            "total_value_chf": int(total_value),
            "holdings": state.get("portfolio_holdings", [])
        },
        "proposed_swap": {
            "conflict_stock": conflict_stock,
            "recommended_replacement": recommended_replacement,
            "replacement_name": replacement_name,
            "reason": reason,
            "narratives": state.get("generated_narratives", {})
        },
        "call_transcript_buffer": state.get("call_transcript_buffer", ""),
        "ui_hints": state.get("ui_hints", []),
        "client_verbal_response": state.get("client_verbal_response", ""),
        "rag_sources": state.get("rag_sources", [])
    }

@app.get("/api/clients")
def get_clients() -> List[ClientResponse]:
    """Returns a list of available client personas."""
    try:
        session = SessionLocal()
        db_clients = session.query(Client).all()
        
        responses = []
        for c in db_clients:
            dna = get_or_build_client_dna(c.id)
            responses.append(
                ClientResponse(
                    client_id=c.id,
                    name=c.name,
                    risk_profile=c.investment_mandate,
                    esg_focus=dna.get("restricted_esg", ["Standard"])[0] if dna.get("restricted_esg") else "Standard",
                    background=dna.get("background", "")
                )
            )
        session.close()
        return responses
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/news/recent")
def get_recent_news(limit: int = 20) -> List[Dict[str, Any]]:
    """Returns recent processed news rows for the frontend workbench."""
    session = SessionLocal()
    try:
        rows = session.query(ProcessedNews).order_by(ProcessedNews.timestamp.desc()).all()
        seen_titles = set()
        deduped = []
        for row in rows:
            if row.title not in seen_titles:
                seen_titles.add(row.title)
                deduped.append({
                    "id": row.id,
                    "title": row.title,
                    "source": row.source,
                    "timestamp": row.timestamp.isoformat() if row.timestamp else None,
                    "affected_assets": row.affected_assets,
                    "sentiment_score": row.sentiment_score,
                    "conflict_reason": row.conflict_reason,
                })
                if len(deduped) >= limit:
                    break
        return deduped
    finally:
        session.close()

@app.get("/api/client/{client_id}")
def get_client_details(client_id: str, refresh: bool = False) -> Dict[str, Any]:
    """Returns full CRM and portfolio details for a specific client."""
    try:
        session = SessionLocal()
        client = session.query(Client).filter(Client.id == client_id).first()
        if not client:
            session.close()
            raise HTTPException(status_code=404, detail="Client not found")
            
        # Get portfolio totals
        db_positions = session.query(PortfolioPosition).filter(PortfolioPosition.client_id == client_id).all()
        total_value = sum(pos.current_value_chf for pos in db_positions)
        session.close()
        
        # Run workflow to build and update session state
        state = run_workflow(client_id, clear=refresh)
        
        return format_client_details(client, state, total_value)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def run_workflow(client_id: str, transcript_add: str = "", clear: bool = False, incoming_news_item: Dict[str, Any] = None) -> AgentWorkflowState:
    """Runs the LangGraph state graph for the client and updates session state."""
    session = SessionLocal()
    try:
        state = None
        if client_id in sessions and not clear:
            state = sessions[client_id]
        else:
            cached = session.query(ClientStateCache).filter(ClientStateCache.client_id == client_id).first()
            if cached and not clear:
                try:
                    state = json.loads(cached.state_json)
                except Exception:
                    state = None
                    
        if state is None:
            state = AgentWorkflowState(
                client_id=client_id,
                crm_dna={},
                portfolio_holdings=[],
                active_alerts=[],
                proposed_swaps=[],
                generated_narratives={},
                call_transcript_buffer="",
                ui_hints=[],
                client_verbal_response="",
                incoming_news_item={},
                rag_sources=[]
            )
            
        # Update transcript buffer if new content is provided
        if transcript_add:
            if state.get("call_transcript_buffer"):
                state["call_transcript_buffer"] += " " + transcript_add
            else:
                state["call_transcript_buffer"] = transcript_add
                
        # Set incoming news if provided
        if incoming_news_item:
            state["incoming_news_item"] = incoming_news_item
            
        needs_graph = clear or bool(transcript_add) or bool(incoming_news_item) or not state.get("crm_dna")
        
        if needs_graph:
            new_state = graph_app.invoke(state)
            sessions[client_id] = new_state
            
            # Persist to database cache
            db_cache = session.query(ClientStateCache).filter(ClientStateCache.client_id == client_id).first()
            if not db_cache:
                db_cache = ClientStateCache(client_id=client_id)
            db_cache.state_json = json.dumps(new_state)
            db_cache.updated_at = datetime.datetime.utcnow()
            session.merge(db_cache)
            session.commit()
            
            return new_state
        else:
            sessions[client_id] = state
            return state
    finally:
        session.close()

@app.get("/api/clients/{client_id}/portfolio")
def get_client_portfolio(client_id: str) -> Dict[str, Any]:
    session = SessionLocal()
    try:
        client = session.query(Client).filter(Client.id == client_id).first()
        if not client:
            raise HTTPException(status_code=404, detail="Client not found")
        positions = session.query(PortfolioPosition).filter(PortfolioPosition.client_id == client_id).all()
        return {
            "client_id": client.id,
            "name": client.name,
            "risk_profile": client.investment_mandate,
            "positions": [
                {
                    "id": pos.id,
                    "valor": pos.valor,
                    "mic": pos.mic,
                    "ticker": pos.ticker,
                    "asset_name": pos.asset_name,
                    "sector": pos.sector,
                    "current_weight": pos.current_weight,
                    "target_weight": pos.target_weight,
                    "current_value_chf": pos.current_value_chf,
                    "target_value_chf": pos.target_value_chf,
                    "isin": pos.isin,
                    "is_conflict": pos.is_conflict,
                }
                for pos in positions
            ],
        }
    finally:
        session.close()

@app.post("/api/profile/suggest")
def suggest_profile(client_id: str, payload: Dict[str, Any]):
    summary = payload.get("summary") or payload.get("transcription", {}).get("summary")
    if not summary:
        raise HTTPException(status_code=400, detail="Missing summary")
    return suggest_profile_update(client_id, summary)

@app.post("/api/profile/apply")
def apply_profile(client_id: str, payload: Dict[str, Any]):
    updated = apply_profile_update(client_id, payload.get("patch", payload))
    if updated:
        # Invalidate ClientStateCache
        db = SessionLocal()
        db.query(ClientStateCache).filter(ClientStateCache.client_id == client_id).delete()
        db.commit()
        db.close()
        if client_id in sessions:
            del sessions[client_id]
    return {"status": "ok" if updated else "error", "updated": updated}

@app.get("/api/health")
def health_check() -> Dict[str, Any]:
    from sqlalchemy import text
    session = SessionLocal()
    try:
        session.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False
    finally:
        session.close()
    return {
        "db": db_ok,
        "phoeniqs_configured": bool(os.getenv("PHOENIQS_API_KEY") and os.getenv("PHOENIQS_API_URL")),
        "six_mcp_configured": bool(os.getenv("SIX_MCP_TOKEN") and os.getenv("SIX_MCP_URL")),
    }

@app.get("/api/resolve")
def resolve_instrument(q: str):
    client = SixMcpClient()
    return run_sync(client.find_instrument(q))

@app.post("/api/client/{client_id}/reset")
def reset_client_state(client_id: str):
    """Resets the state graph for the given client."""
    db = SessionLocal()
    try:
        db.query(ClientStateCache).filter(ClientStateCache.client_id == client_id).delete()
        db.query(ClientNewsVerdict).filter(ClientNewsVerdict.client_id == client_id).delete()
        db.query(NarrativeCache).filter(NarrativeCache.client_id == client_id).delete()
        positions = db.query(PortfolioPosition).filter(PortfolioPosition.client_id == client_id).all()
        for pos in positions:
            pos.is_conflict = False
        db.commit()
    finally:
        db.close()
        
    if client_id in sessions:
        del sessions[client_id]
        
    run_workflow(client_id, clear=True)
    return {"status": "success", "message": f"State reset for {client_id}"}

@app.post("/api/client/{client_id}/chat")
def chat_with_client(client_id: str, payload: ChatPayload) -> Dict[str, Any]:
    session = SessionLocal()
    try:
        client = session.query(Client).filter(Client.id == client_id).first()
        if not client:
            raise HTTPException(status_code=404, detail="Client not found")
        db_positions = session.query(PortfolioPosition).filter(PortfolioPosition.client_id == client_id).all()
        total_value = sum(pos.current_value_chf for pos in db_positions)
        session.close()
        
        # Run workflow with appended transcript message
        state = run_workflow(client_id, transcript_add=payload.message)
        
        return format_client_details(client, state, total_value)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def _persist_simulated_news(headline: str) -> None:
    """Audit an injected headline against all clients and store it in the news feed."""
    session = SessionLocal()
    try:
        clients = session.query(Client).all()
        affected_all: List[str] = []
        reason = ""
        sentiment = 0.0
        for c in clients:
            dna = get_or_build_client_dna(c.id)
            aff, sent, rsn = evaluate_news_with_supervisor(c.id, dna, headline)
            for asset in aff:
                if asset not in affected_all:
                    affected_all.append(asset)
            # Surface the strongest (most negative) verdict in the feed.
            if rsn and (not reason or sent < sentiment):
                reason, sentiment = rsn, sent
        session.merge(ProcessedNews(
            id=hashlib.sha256(headline.encode("utf-8")).hexdigest(),
            title=headline,
            source="Simulated Audit",
            timestamp=datetime.datetime.utcnow(),
            affected_assets=json.dumps(affected_all),
            sentiment_score=sentiment,
            conflict_reason=reason,
        ))
        session.commit()
    finally:
        session.close()

@app.post("/api/client/{client_id}/simulate-news")
def simulate_news(client_id: str, payload: SimulateNewsPayload) -> Dict[str, Any]:
    session = SessionLocal()
    try:
        client = session.query(Client).filter(Client.id == client_id).first()
        if not client:
            raise HTTPException(status_code=404, detail="Client not found")
        db_positions = session.query(PortfolioPosition).filter(PortfolioPosition.client_id == client_id).all()
        total_value = sum(pos.current_value_chf for pos in db_positions)
        session.close()
        
        # Run workflow with incoming news item
        state = run_workflow(client_id, incoming_news_item={"title": payload.headline})
        
        # Persist the audited headline into the news feed so it surfaces in the UI
        try:
            _persist_simulated_news(payload.headline)
        except Exception as e:
            from logger import get_logger
            get_logger("simulate_news").error(f"Failed to persist simulated news: {e}")
        
        return format_client_details(client, state, total_value)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
