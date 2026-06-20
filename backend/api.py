from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List
import os

from . import database
from . import langgraph_pipeline
from . import profile_update
from .six_mcp_client import SixMcpClient

app = FastAPI(title="Chiron Backend API")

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


@app.get("/api/news/recent")
def get_recent_news(limit: int = 20):
    db = database.get_db_session()
    rows = db.query(database.ProcessedNews).order_by(database.ProcessedNews.timestamp.desc()).limit(limit).all()
    return [r.as_dict() for r in rows]


@app.get("/api/clients/{client_id}/portfolio")
def get_client_portfolio(client_id: int):
    db = database.get_db_session()
    client = db.query(database.Client).filter(database.Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    positions = db.query(database.PortfolioPosition).filter(database.PortfolioPosition.client_id == client_id).all()
    return {"client": client.as_dict(), "positions": [p.as_dict() for p in positions]}


@app.post("/api/profile/suggest")
def suggest_profile(client_id: int, transcription: dict):
    # transcription: {"summary": "..."}
    summary = transcription.get("summary") if isinstance(transcription, dict) else None
    if not summary:
        raise HTTPException(status_code=400, detail="missing summary")
    suggestion = profile_update.suggest_profile_update(client_id, summary)
    return suggestion


@app.post("/api/profile/apply")
def apply_profile(client_id: int, patch: dict):
    try:
        updated = profile_update.apply_profile_update(client_id, patch)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    return {"status": "ok", "updated": updated}


@app.get("/api/health")
def health_check():
    checks = {}
    # Phoeniqs
    pho_url = os.environ.get("PHOENIQS_API_URL")
    pho_key = os.environ.get("PHOENIQS_API_KEY")
    checks["phoeniqs_configured"] = bool(pho_url and pho_key)
    # SIX MCP
    six_token = os.environ.get("SIX_MCP_TOKEN")
    six_url = os.environ.get("SIX_MCP_URL")
    checks["six_mcp_configured"] = bool(six_token and six_url)
    # DB
    try:
        from sqlalchemy import text
        db = database.get_db_session()
        _ = db.execute(text("SELECT 1")).scalar()
        checks["db"] = True
    except Exception:
        checks["db"] = False
    return checks


@app.get("/api/resolve")
def resolve_instrument(q: str):
    client = SixMcpClient()
    results = client.run_sync(client.find_instrument(q))
    return results
