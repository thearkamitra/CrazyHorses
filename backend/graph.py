import os
import json
from typing import Dict, Any, List
from langgraph.graph import StateGraph, END
from state import AgentWorkflowState

# Helper to load crm_data.json
def get_client_db_data(client_id: str) -> Dict[str, Any]:
    try:
        dir_path = os.path.dirname(os.path.abspath(__file__))
        json_path = os.path.join(dir_path, "crm_data.json")
        with open(json_path, "r") as f:
            data = json.load(f)
        return data.get(client_id, {})
    except Exception as e:
        print(f"[Graph] Error loading client database: {e}")
        return {}

# 1. Client DNA Agent Node
def client_dna_node(state: AgentWorkflowState) -> Dict[str, Any]:
    client_id = state.get("client_id", "")
    db_data = get_client_db_data(client_id)
    
    crm_dna = {
        "name": db_data.get("name", "Unknown Client"),
        "risk_profile": db_data.get("risk_profile", "Balanced"),
        "esg_focus": db_data.get("esg_focus", "Standard"),
        "background": db_data.get("background", ""),
        "mandate_rules": db_data.get("mandate_rules", [])
    }
    
    print(f"[Graph Node: ClientDNA] Processed DNA for {crm_dna['name']}.")
    return {"crm_dna": crm_dna}

# 2. Portfolio Agent Node
def portfolio_node(state: AgentWorkflowState) -> Dict[str, Any]:
    client_id = state.get("client_id", "")
    db_data = get_client_db_data(client_id)
    
    portfolio = db_data.get("portfolio", {})
    holdings = portfolio.get("holdings", [])
    
    print(f"[Graph Node: Portfolio] Found {len(holdings)} holdings for client '{client_id}'.")
    return {"portfolio_holdings": holdings}

# 3. News & Trigger Agent Node
def news_trigger_node(state: AgentWorkflowState) -> Dict[str, Any]:
    client_id = state.get("client_id", "")
    db_data = get_client_db_data(client_id)
    transcript = state.get("call_transcript_buffer", "").lower()
    
    # Load default active alerts from DB
    alerts = db_data.get("active_alerts", [])
    
    # Check for keywords dynamically spoken in transcript and inject news alerts if found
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
    return {"active_alerts": all_alerts}

# 4. Asset Swap & Message Agent Node
def asset_swap_node(state: AgentWorkflowState) -> Dict[str, Any]:
    client_id = state.get("client_id", "")
    db_data = get_client_db_data(client_id)
    
    proposed_swap = db_data.get("proposed_swap", {})
    
    # Prepare proposed swaps list
    swaps = []
    if proposed_swap:
        swaps.append({
            "conflict_stock": proposed_swap.get("conflict_stock"),
            "recommended_replacement": proposed_swap.get("recommended_replacement"),
            "replacement_name": proposed_swap.get("replacement_name"),
            "reason": proposed_swap.get("reason")
        })
        
    # Get pre-generated narratives
    narratives = proposed_swap.get("narratives", {
        "analytical": "No swap proposed.",
        "inspiring": "No swap proposed."
    })
    
    # Adapt narratives based on transcript content dynamically
    transcript = state.get("call_transcript_buffer", "").lower()
    adjusted_narratives = narratives.copy()
    if "fees" in transcript or "cost" in transcript:
        adjusted_narratives["analytical"] += " (Note: Switching costs are minimized with zero commission for this swap transaction.)"
    
    print(f"[Graph Node: AssetSwap] Generated analytical & inspiring narratives for swap.")
    return {"proposed_swaps": swaps, "generated_narratives": adjusted_narratives}

# 5. Main Orchestrator Node
def orchestrator_node(state: AgentWorkflowState) -> Dict[str, Any]:
    client_id = state.get("client_id", "")
    transcript = state.get("call_transcript_buffer", "").lower()
    
    # Generate interactive dynamic hints based on state and transcripts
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

    # Add default welcome hint if transcript is empty
    if not transcript:
        hints.append("Welcome: Speak or select a mock prompt to begin client conversation.")
        
    print(f"[Graph Node: Orchestrator] Resolved {len(hints)} dashboard UI hints.")
    return {"ui_hints": hints, "client_verbal_response": response}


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
