from typing import TypedDict, List, Dict, Any

class AgentWorkflowState(TypedDict):
    client_id: str
    crm_dna: Dict[str, Any]            # Extracted values, goals, exclusions
    portfolio_holdings: List[Dict[str, Any]]     # Valor, MIC, current weights, drifted status
    active_alerts: List[Dict[str, Any]]          # Triggered news events or mandate violations
    proposed_swaps: List[Dict[str, Any]]         # Stock conflicts linked to replacement recommendations
    generated_narratives: Dict[str, str] # 'analytical' and 'inspiring' generated copy
    call_transcript_buffer: str       # Real-time voice pipeline text feed
    ui_hints: List[str]                # Real-time recommendations pushed to dashboard
    client_verbal_response: str        # Verbal response spoken by the simulated AI-client
    incoming_news_item: Dict[str, Any] # Breaking news headline triggering compliance check
    rag_sources: List[Dict[str, Any]]  # RAG documents grounding the simulated client reply
