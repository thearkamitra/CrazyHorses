"""Minimal LangGraph-style pipeline for news -> profile matching -> replacements.

This implements a simple, serial pipeline that mirrors the LangGraph node flow
described in PLAN.md. It's intentionally minimal: each node is a function that
accepts context and returns updated context. This can be later replaced with a
real LangGraph graph engine.
"""
from typing import Dict, Any, List
import json
from database import SessionLocal, ProcessedNews, PortfolioPosition, CIORecommendation
from six_mcp_client import SixMcpClient, run_sync
from agents import get_or_build_client_dna, generate_swap_narratives
from logger import get_logger

logger = get_logger("langgraph_pipeline")


def ingest_article(article: Dict[str, Any]) -> Dict[str, Any]:
    # article should contain id, title, url, publishedAt
    ctx = {"article": article}
    return ctx


def match_profiles(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Find clients whose DNA possibly relates to the headline.

    Simple heuristic: check each client's `restricted_sectors`/`restricted_esg`
    for keywords appearing in the title. Returns list of client ids.
    """
    session = SessionLocal()
    try:
        clients = session.query(ProcessedNews).first()  # noop to ensure import
        # simpler: walk clients table from database module
        from database import Client, ClientDNA

        rows = session.query(Client).all()
        matched = []
        title = (ctx["article"].get("title") or "").lower()
        for r in rows:
            dna = session.query(ClientDNA).filter(ClientDNA.client_id == r.id).first()
            if not dna:
                continue
            # simple keyword match against restricted sectors/esg
            restricted = json.loads(dna.restricted_sectors or "[]") + json.loads(dna.restricted_esg or "[]")
            for term in restricted:
                if term and term.lower() in title:
                    matched.append(r.id)
                    break

        ctx["matched_clients"] = matched
        return ctx
    finally:
        session.close()


def resolve_instruments(ctx: Dict[str, Any]) -> Dict[str, Any]:
    title = ctx["article"].get("title")
    client = SixMcpClient()
    instruments = []
    try:
        res = run_sync(client.find_instrument(title, size=5))
        instruments = res or []
    except Exception as e:
        logger.error(f"Instrument resolution failed: {e}")

    ctx["resolved_instruments"] = instruments
    return ctx


def find_impacted_assets(ctx: Dict[str, Any]) -> Dict[str, Any]:
    session = SessionLocal()
    impacted = {}
    try:
        for cid in ctx.get("matched_clients", []):
            positions = session.query(PortfolioPosition).filter(PortfolioPosition.client_id == cid).all()
            impacted[cid] = []
            for pos in positions:
                name = (pos.asset_name or "").lower()
                ticker = (pos.ticker or "").lower()
                # match resolved instruments by ticker or name substring
                matched = False
                for inst in ctx.get("resolved_instruments", []):
                    if inst.get("ticker") and inst.get("ticker").lower() in ticker:
                        matched = True
                    if inst.get("name") and inst.get("name").lower() in name:
                        matched = True
                if matched:
                    impacted[cid].append({"valor": pos.valor, "ticker": pos.ticker, "asset_name": pos.asset_name})

        ctx["impacted_assets"] = impacted
        return ctx
    finally:
        session.close()


def propose_replacements(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """For each impacted client, propose replacements from CIORecommendation.

    Basic logic: find CIORecommendation rows that are BUY/HOLD and not present
    in the client's portfolio. Use `generate_swap_narratives` to create a narrative.
    """
    session = SessionLocal()
    proposals = {}
    try:
        for cid, assets in ctx.get("impacted_assets", {}).items():
            proposals[cid] = []
            # gather client's existing tickers/valors
            existing = [p.ticker for p in session.query(PortfolioPosition).filter(PortfolioPosition.client_id == cid).all()]
            cios = session.query(CIORecommendation).filter(CIORecommendation.rating != 'SELL').all()
            for a in assets:
                # pick first CIO recommendation not in existing
                candidate = None
                for c in cios:
                    if (c.yahoo_ticker and c.yahoo_ticker not in existing) or (c.valor and c.valor not in existing):
                        candidate = c
                        break
                if candidate:
                    narrative = generate_swap_narratives(cid, get_or_build_client_dna(cid), a.get('asset_name'), candidate.issuer_asset, "Auto-suggested replacement")
                    proposals[cid].append({"from": a, "to": candidate.issuer_asset, "narrative": narrative})

        ctx["proposals"] = proposals
        return ctx
    finally:
        session.close()


def persist_alerts(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Persist findings into ProcessedNews.affected_assets or create alerts.

    For now, update ProcessedNews.affected_assets with proposed tickers.
    """
    session = SessionLocal()
    try:
        art = ctx["article"]
        art_id = art.get('id')
        rec = session.query(ProcessedNews).filter(ProcessedNews.id == art_id).first()
        if rec:
            # flatten proposals into simple list
            resolved = []
            for cid, pls in ctx.get('proposals', {}).items():
                for p in pls:
                    to_asset = p.get('to')
                    if to_asset:
                        resolved.append(to_asset)
            if resolved:
                rec.affected_assets = json.dumps(resolved)
                session.commit()
    finally:
        session.close()
    return ctx


def run_pipeline(article: Dict[str, Any]) -> Dict[str, Any]:
    ctx = ingest_article(article)
    ctx = match_profiles(ctx)
    ctx = resolve_instruments(ctx)
    ctx = find_impacted_assets(ctx)
    ctx = propose_replacements(ctx)
    ctx = persist_alerts(ctx)
    return ctx
