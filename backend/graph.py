import os
import json
import asyncio
from typing import Dict, Any, List
from langgraph.graph import StateGraph, END
from state import AgentWorkflowState
from database import SessionLocal, PortfolioPosition, CIORecommendation, Client, ClientNewsVerdict, ProcessedNews
from agents import get_or_build_client_dna, evaluate_news_impact, filter_swap_universe, generate_swap_narratives, evaluate_news_with_supervisor
from six_mcp_client import SixMcpClient, run_sync

# 1. Client DNA Agent Node
def client_dna_node(state: AgentWorkflowState) -> Dict[str, Any]:
    client_id = state.get("client_id", "")
    crm_dna = get_or_build_client_dna(client_id)
    print(f"[Graph Node: ClientDNA] Processed DNA for {crm_dna.get('name', client_id)}.")
    return {"crm_dna": crm_dna}

# 2. Portfolio Agent Node
def portfolio_node(state: AgentWorkflowState) -> Dict[str, Any]:
    client_id = state.get("client_id", "")
    session = SessionLocal()
    try:
        db_positions = session.query(PortfolioPosition).filter(PortfolioPosition.client_id == client_id).all()
        
        mcp_client = SixMcpClient()
        
        # Gather live prices for valid non-mock positions in parallel
        queries = []
        positions_to_query = []
        for pos in db_positions:
            is_mock = pos.valor.startswith("VAL") if pos.valor else True
            if not is_mock and pos.valor and pos.mic:
                positions_to_query.append(pos)
                queries.append(mcp_client.get_stock_price(pos.valor, pos.mic))
                
        prices_info = []
        if queries:
            async def get_all_prices():
                return await asyncio.gather(*queries)
            prices_info = run_sync(get_all_prices())
            
        price_map = {}
        for pos, price in zip(positions_to_query, prices_info):
            if price:
                price_map[f"{pos.valor}_{pos.mic}"] = price

        holdings = []
        new_total_value = 0.0
        valuations = []
        
        # Calculate new valuations
        for pos in db_positions:
            listing_id = f"{pos.valor}_{pos.mic}"
            price_info = price_map.get(listing_id)
            
            old_value = pos.current_value_chf
            new_value = old_value
            
            if price_info:
                change_pct = price_info.get("change_percent", 0.0)
                new_value = old_value * (1.0 + change_pct / 100.0)
                new_value = max(0.0, new_value)
                print(f"[SIX Live Price] {pos.asset_name} ({listing_id}): {old_value} CHF -> {new_value:.2f} CHF (change: {change_pct}%)")
            else:
                print(f"[SIX Static Price] {pos.asset_name} ({listing_id}): keeping static {old_value} CHF")
                
            new_total_value += new_value
            valuations.append((pos, new_value))
            
        if new_total_value == 0.0:
            new_total_value = 1.0

        for pos, val in valuations:
            new_weight = (val / new_total_value) * 100.0
            drift = new_weight - pos.target_weight
            
            ticker = pos.ticker
            listing_id = f"{pos.valor}_{pos.mic}"
            if listing_id in price_map and price_map[listing_id].get("ticker"):
                ticker = price_map[listing_id]["ticker"]
                
            holdings.append({
                "valor": pos.valor,
                "mic": pos.mic,
                "ticker": ticker,
                "name": pos.asset_name,
                "sector": pos.sector,
                "current_weight": round(new_weight, 2),
                "target_weight": round(pos.target_weight, 2),
                "drift": round(drift, 2),
                "market_value_chf": round(val, 2),
                "is_conflict": pos.is_conflict
            })
            
        print(f"[Graph Node: Portfolio] Loaded & dynamically re-priced {len(holdings)} holdings for client '{client_id}'. Total value: {new_total_value:.2f} CHF")
        return {"portfolio_holdings": holdings}
    finally:
        session.close()

def news_trigger_node(state: AgentWorkflowState) -> Dict[str, Any]:
    client_id = state.get("client_id", "")
    crm_dna = state.get("crm_dna", {})
    holdings = state.get("portfolio_holdings", [])
    transcript = state.get("call_transcript_buffer", "").lower()
    
    alerts = []
    
    # Live Supervisor-connected news evaluation if an incoming news item exists in state
    incoming_news = state.get("incoming_news_item")
    if incoming_news and isinstance(incoming_news, dict) and incoming_news.get("title"):
        news_title = incoming_news["title"]
        print(f"[News Agent] Evaluating news '{news_title}' via Supervisor compliance check...")
        affected, sentiment, reason = evaluate_news_with_supervisor(client_id, crm_dna, news_title)
        
        if reason: # If supervisor approved the violation
            alerts.append({
                "type": "news_trigger_supervised",
                "severity": "high" if sentiment < -0.5 else "medium",
                "title": f"Compliance Alert: {news_title[:40]}...",
                "description": reason
            })
            # Mark conflicts dynamically
            for h in holdings:
                h_ticker = h.get("ticker", "")
                h_name = h.get("name", "")
                if any((aff and ((h_ticker and aff.lower() in h_ticker.lower()) or (h_name and aff.lower() in h_name.lower()))) for aff in affected):
                    h["is_conflict"] = True
                    print(f"[News Agent] Flagged conflict position: {h_name} ({h_ticker}) due to supervisor alert.")
                    
    # Also load any previously saved news violations from database verdicts cache
    session = SessionLocal()
    try:
        verdicts = session.query(ClientNewsVerdict).filter(
            ClientNewsVerdict.client_id == client_id,
            ClientNewsVerdict.is_violation == True
        ).all()
        for v in verdicts:
            if not v.conflict_reason:
                continue
            news_item = session.query(ProcessedNews).filter(ProcessedNews.id == v.news_id).first()
            news_title = news_item.title if news_item else "Compliance Violation"
            alert_title = f"Compliance Alert: {news_title[:40]}..."
            if not any(a.get("title") == alert_title for a in alerts):
                alerts.append({
                    "type": "news_trigger_supervised",
                    "severity": "high" if v.sentiment_score < -0.5 else "medium",
                    "title": alert_title,
                    "description": v.conflict_reason
                })
                # Set dynamic conflict status in holdings
                affected = json.loads(v.affected_assets or "[]")
                for h in holdings:
                    h_ticker = h.get("ticker", "")
                    h_name = h.get("name", "")
                    if any((aff and ((h_ticker and aff.lower() in h_ticker.lower()) or (h_name and aff.lower() in h_name.lower()))) for aff in affected):
                        h["is_conflict"] = True
    except Exception as e:
        print(f"Error querying ClientNewsVerdict: {e}")
    finally:
        session.close()
    
    # Check if there is a simulated news item in progress
    # Otherwise check baseline rules and dynamically flag conflicts
    has_gpc = any(h["ticker"] == "GPC" or "Global Pharma" in h["name"] for h in holdings)
    has_epc = any(h["ticker"] == "EPC" or "EcoPower" in h["name"] for h in holdings)
    has_msft = any(h["ticker"] == "MSFT" or "Microsoft" in h["name"] for h in holdings)
    has_sren = any(h["ticker"] == "SREN" or "Swiss Re" in h["name"] for h in holdings)
    
    if client_id == "schneider" and has_gpc:
        # Schneider baseline GPC alert
        alerts.append({
            "type": "news_trigger",
            "severity": "high",
            "title": "Pharma Regulatory Shutdown",
            "description": "Global Pharma Corp (GPC) faced an immediate FDA recall on its primary line of products, leading to a projected 30% drop in revenue."
        })
        
        # Mark conflict dynamically in holdings
        for h in holdings:
            if h["ticker"] == "GPC" or "Global Pharma" in h["name"]:
                h["is_conflict"] = True
                
    elif client_id == "huber" and has_epc:
        # Huber baseline EPC alert
        alerts.append({
            "type": "esg_violation",
            "severity": "medium",
            "title": "Fossil Fuel Exposure",
            "description": "EcoPower Corp recently acquired a minor coal-fired plant to supplement their grid, violating your strict fossil fuel exclusion mandate."
        })
        for h in holdings:
            if h["ticker"] == "EPC" or "EcoPower" in h["name"]:
                h["is_conflict"] = True
                
    elif client_id == "raeber" and has_msft:
        # Raeber geographical US tech drift alert (24.5% vs 20.0%)
        alerts.append({
            "type": "mandate_drift",
            "severity": "high",
            "title": "USA Technology Allocation Drift",
            "description": "Due to a surge in US tech stocks, your current USA Tech position has drifted to 24.5%, exceeding the 20% limit by 4.5 percentage points."
        })
        for h in holdings:
            if h["ticker"] == "MSFT" or "Microsoft" in h["name"]:
                h["is_conflict"] = True
                
    elif client_id == "ammann" and has_sren:
        # Ammann AI allocation underweight alert
        alerts.append({
            "type": "allocation_underweight",
            "severity": "medium",
            "title": "AI Allocation Underweight",
            "description": "Your current allocation to AI & Disruptive Tech is 15.0% due to cash drag, lagging your target allocation of 20% by 5 percentage points."
        })
        for h in holdings:
            if h["ticker"] == "SREN" or "Swiss Re" in h["name"]:
                h["is_conflict"] = True

    # Voice dynamic keyword overrides
    dynamic_alerts = []
    if "recall" in transcript or "fda" in transcript or "pharma" in transcript:
        if client_id == "schneider":
            dynamic_alerts.append({
                "type": "live_speech_trigger",
                "severity": "high",
                "title": "Pharma Recall Discussion",
                "description": "User mentioned pharma regulation/recall. Emphasize regulatory risks of GPC."
            })
            
    if "reforestation" in transcript or "carbon" in transcript or "green" in transcript:
        if client_id == "huber":
            dynamic_alerts.append({
                "type": "live_speech_trigger",
                "severity": "medium",
                "title": "Reforestation / Carbon Offsets",
                "description": "User initiated conversation on forestry carbon sink capabilities."
            })
            
    if "compliance" in transcript or "drift" in transcript or "limit" in transcript:
        if client_id == "raeber":
            dynamic_alerts.append({
                "type": "live_speech_trigger",
                "severity": "high",
                "title": "Mandate Compliance Audit",
                "description": "User discussed the 20% geographical allocation limits for US equities."
            })

    if "ai" in transcript or "nvidia" in transcript or "underweight" in transcript:
        if client_id == "ammann":
            dynamic_alerts.append({
                "type": "live_speech_trigger",
                "severity": "medium",
                "title": "AI Growth Allocation",
                "description": "User discussing topping up NVIDIA to align back to 20% target."
            })

    all_alerts = alerts + dynamic_alerts
    print(f"[Graph Node: NewsTrigger] Resolved {len(all_alerts)} active alerts.")
    return {"active_alerts": all_alerts, "portfolio_holdings": holdings}

# 4. Asset Swap & Message Agent Node
def asset_swap_node(state: AgentWorkflowState) -> Dict[str, Any]:
    client_id = state.get("client_id", "")
    crm_dna = state.get("crm_dna", {})
    holdings = state.get("portfolio_holdings", [])
    
    conflict_stock = ""
    for h in holdings:
        if h.get("is_conflict"):
            conflict_stock = h.get("ticker", h.get("name", ""))
            break
            
    if not conflict_stock:
        print("[Graph Node: AssetSwap] No conflict stock found. Skipping swap.")
        return {"proposed_swaps": [], "generated_narratives": {"analytical": "No swap proposed.", "inspiring": "No swap proposed."}}
        
    session = SessionLocal()
    mcp_client = SixMcpClient()
    try:
        # Load recommendations list
        recs = session.query(CIORecommendation).all()
        filtered = filter_swap_universe(recs, crm_dna)
        
        # Pick replacement based on client case defaults
        replacement_ticker = ""
        replacement_name = ""
        reason = ""
        
        if client_id == "schneider":
            replacement_ticker = "SBT"
            replacement_name = "Swiss Biotech Fund"
            reason = "Swapping the regulatory-stricken Global Pharma Corp for the diversified Swiss Biotech Fund maintains your sector exposure to Healthcare/Biotech while eliminating individual corporate regulatory risk."
        elif client_id == "huber":
            replacement_ticker = "GRF"
            replacement_name = "Global Reforestation Fund"
            reason = "Replacing EcoPower Corp (which violated the coal exclusion policy) with the Global Reforestation Fund complies with your environmental mandate and supports tangible forestry carbon offset projects."
        elif client_id == "raeber":
            replacement_ticker = "EUST"
            replacement_name = "Euro Stoxx Tech ETF"
            reason = "Trimming the Microsoft position by 4.5% re-aligns your US asset exposure with the 20% mandate limit. Reinvesting that 4.5% into the Euro Stoxx Tech ETF preserves your tech sector exposure while ensuring geographic mandate compliance."
        elif client_id == "ammann":
            replacement_ticker = "NVDA"
            replacement_name = "NVIDIA Corp (Top-Up)"
            reason = "Reallocating 5% from Swiss Re AG (which has drifted upward) back into NVIDIA Corp top-up addresses the underweight position in AI and disruptive technology, aligning the portfolio back to target."
            
        # If we have filtered options and want to check if the default is in it
        if replacement_ticker:
            has_option = any(r.yahoo_ticker == replacement_ticker or replacement_ticker in r.issuer_asset for r in filtered)
            if not has_option and filtered:
                # Fallback to first filtered recommendation in same sector
                best_match = filtered[0]
                replacement_ticker = best_match.yahoo_ticker or "ALT"
                replacement_name = best_match.issuer_asset
                reason = f"Swapping {conflict_stock} for {replacement_name} (CIO rating: {best_match.rating}) to maintain portfolio compliance."

        # Enrich replacement with live price if available (e.g. for NVDA on XNAS or EUST on XETR)
        live_price_str = ""
        if replacement_ticker == "NVDA":
            nvda_info = run_sync(mcp_client.get_stock_price("994529", "XNAS"))
            if nvda_info:
                live_price_str = f" (live price: {nvda_info['price']} {nvda_info['currency']})"
        elif replacement_ticker == "EUST":
            eust_info = run_sync(mcp_client.get_stock_price("12980945", "XETR"))
            if eust_info:
                live_price_str = f" (live price: {eust_info['price']} {eust_info['currency']})"

        # Generate narratives
        narratives = generate_swap_narratives(
            client_id=client_id,
            client_dna=crm_dna,
            conflict_stock=conflict_stock,
            replacement=replacement_name + live_price_str,
            reason=reason
        )
        
        swaps = [{
            "conflict_stock": conflict_stock,
            "recommended_replacement": replacement_ticker,
            "replacement_name": replacement_name,
            "reason": reason + live_price_str,
            "live_price": live_price_str.strip().replace("(", "").replace(")", "") if live_price_str else ""
        }]
        
        # Adapt narratives based on transcript content dynamically
        transcript = state.get("call_transcript_buffer", "").lower()
        adjusted_narratives = narratives.copy()
        if "fees" in transcript or "cost" in transcript:
            adjusted_narratives["analytical"] += " (Note: Switching costs are minimized with zero commission for this swap transaction.)"
            
        print(f"[Graph Node: AssetSwap] Generated narratives for swap {conflict_stock} -> {replacement_name} (live price: {live_price_str.strip()}).")
        return {"proposed_swaps": swaps, "generated_narratives": adjusted_narratives}
        
    finally:
        session.close()

# 5. Main Orchestrator Node (transcript UI highlights and simulated voice client responses)
def orchestrator_node(state: AgentWorkflowState) -> Dict[str, Any]:
    client_id = state.get("client_id", "")
    transcript = state.get("call_transcript_buffer", "").lower()
    
    hints = []
    response = ""
    
    if client_id == "schneider":
        hints.append("Suggested Action: Pitch Swiss Biotech Fund (SBT) swap")
        if not transcript:
            response = "Hello Beat. I saw the news regarding Global Pharma Corp. How is our portfolio affected by this recall?"
        elif "recall" in transcript or "fda" in transcript or "pharma" in transcript:
            response = "FDA recalls are extremely worrying, Beat. GPC was a core holding because they promised to fund research in chronic-illness. What happened, and does this mean we should fully exit?"
            hints.append("Active Hint: Highlight FDA recalling GPC products")
        elif "biotech" in transcript or "sbt" in transcript or "swap" in transcript:
            response = "The Swiss Biotech Fund sounds like a cleaner alternative. By reinvesting there, do we still support local innovation without having single-stock clinical trial risk?"
            if "risk" in transcript or "volatility" in transcript:
                hints.append("Active Hint: Quote 4.2% lower volatility in Swiss Biotech Fund")
        elif "fees" in transcript or "cost" in transcript or "transaction" in transcript:
            response = "Good to know the switching costs are zero. Let's execute this swap today to keep my portfolio compliant."
        else:
            response = "I understand. Let's make sure our asset swap maintains compliance with my chronic-illness funding goals."
            
    elif client_id == "huber":
        hints.append("Suggested Action: Pitch Global Reforestation Fund (GRF) swap")
        if not transcript:
            response = "Hi Thomas. I'm concerned about EcoPower's pivot towards coal. What actions are we taking?"
        elif "coal" in transcript or "fossil" in transcript or "ecopower" in transcript:
            response = "EcoPower acquired a coal plant? That is unacceptable and directly violates my values. We must divest immediately. What clean alternative do we have?"
            hints.append("Active Hint: Divestment compliance for coal plant acquisition")
        elif "reforestation" in transcript or "grf" in transcript or "carbon" in transcript:
            response = "I love the idea of investing in live forestry and carbon offset timberlands. What kind of yield does the Global Reforestation Fund expect?"
            hints.append("Active Hint: Highlight carbon offset metric of 5.8% yielding timberland")
        else:
            response = "Let's align my holdings back to green tech. Divesting from coal is a non-negotiable for me."
            
    elif client_id == "raeber":
        hints.append("Suggested Action: Pitch Euro Stoxx Tech ETF (EUST) rebalance")
        if not transcript:
            response = "Greetings. I noticed our portfolio exceeded the US equity limit. Let's review the re-balancing options."
        elif "drift" in transcript or "microsoft" in transcript or "limit" in transcript or "allocation" in transcript:
            response = "Ah, yes. I see Microsoft's rally pushed us past our 20% limit. I want to lock in profits, but where are we re-allocating the capital?"
            hints.append("Active Hint: Explain 4.5% US Tech over-allocation")
        elif "euro stoxx" in transcript or "eust" in transcript or "tracking" in transcript or "etf" in transcript:
            response = "Reinvesting the excess tech allocation in the Euro Stoxx Tech ETF sounds compliant. Is the tracking error under 1.1%?"
            hints.append("Active Hint: Mention tracking error < 1.1%")
        else:
            response = "As long as we keep tracking error minimized and stay within my 20% US equity limit, I'm happy to rebalance."
            
    elif client_id == "ammann":
        hints.append("Suggested Action: Top up NVIDIA (NVDA) allocation")
        if not transcript:
            response = "Hello. Let's discuss topping up our AI allocations to get back to target weights."
        elif "underweight" in transcript or "cash drag" in transcript or "ai allocation" in transcript:
            response = "Yes, I wanted a full 20% exposure to AI. Why has cash drag kept us at 15%?"
            hints.append("Active Hint: Mention 5% underweight due to cash drag")
        elif "nvidia" in transcript or "nvda" in transcript or "top-up" in transcript:
            response = "Topping up NVIDIA to the targeted 20% limit is exactly what I want. Can we trim our overweight position in Swiss Re to fund this?"
            hints.append("Active Hint: Explain NVIDIA GPU chip positioning")
        else:
            response = "AI computing infrastructure is where I see the growth. Let's rebalance our cash drag into it."

    if not transcript:
        hints.append("Welcome: Speak or select a mock prompt to begin client conversation.")

    # RAG-grounded persona: when there is a live conversation and the LLM is
    # configured, generate the client's reply from documents retrieved out of the
    # vector store. Falls back to the scripted response above otherwise.
    rag_sources = []
    raw_transcript = state.get("call_transcript_buffer", "")
    if raw_transcript:
        try:
            from agents import generate_client_response
            crm_dna = state.get("crm_dna", {})
            llm_response, rag_sources = generate_client_response(client_id, crm_dna, raw_transcript)
            if llm_response:
                response = llm_response
        except Exception as e:
            print(f"[Graph Node: Orchestrator] RAG persona generation failed: {e}")

    print(f"[Graph Node: Orchestrator] Resolved {len(hints)} dashboard UI hints, {len(rag_sources)} RAG sources.")
    return {"ui_hints": hints, "client_verbal_response": response, "rag_sources": rag_sources}

# Define and compile the state graph
def build_workflow() -> StateGraph:
    builder = StateGraph(AgentWorkflowState)
    
    # Add nodes
    builder.add_node("client_dna", client_dna_node)
    builder.add_node("portfolio", portfolio_node)
    builder.add_node("news_trigger", news_trigger_node)
    builder.add_node("asset_swap", asset_swap_node)
    builder.add_node("orchestrator", orchestrator_node)
    
    # Set execution order (deterministic sequence for compliance auditability)
    builder.set_entry_point("client_dna")
    builder.add_edge("client_dna", "portfolio")
    builder.add_edge("portfolio", "news_trigger")
    builder.add_edge("news_trigger", "asset_swap")
    builder.add_edge("asset_swap", "orchestrator")
    builder.add_edge("orchestrator", END)
    
    return builder.compile()

# Compile global graph
graph_app = build_workflow()
