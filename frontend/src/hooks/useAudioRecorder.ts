import { useState, useEffect } from "react";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export const VOICE_ENABLED = false;

export interface AgentWorkflowState {
  client_id: string;
  crm_dna: {
    name: string;
    risk_profile: string;
    esg_focus: string;
    background: string;
    mandate_rules: string[];
  };
  portfolio_holdings: Array<{
    valor: string;
    mic: string;
    ticker: string;
    name: string;
    sector: string;
    current_weight: number;
    target_weight: number;
    drift: number;
    market_value_chf: number;
    is_conflict: boolean;
  }>;
  active_alerts: Array<{
    type: string;
    severity: string;
    title: string;
    description: string;
  }>;
  proposed_swaps: Array<{
    conflict_stock: string;
    recommended_replacement: string;
    replacement_name: string;
    reason: string;
  }>;
  generated_narratives: {
    analytical?: string;
    inspiring?: string;
  };
  call_transcript_buffer: string;
  ui_hints: string[];
  client_verbal_response: string;
  rag_sources: Array<{
    source: string;
    content: string;
    score: number;
  }>;
}

interface BackendClientStateResponse {
  client_id: string;
  name: string;
  risk_profile: string;
  esg_focus: string;
  mandate_rules?: string[];
  background: string;
  active_alerts?: Array<{
    type: string;
    severity: string;
    title: string;
    description: string;
  }>;
  portfolio?: {
    total_value_chf?: number;
    holdings?: Array<{
      valor?: string;
      mic?: string;
      ticker?: string;
      asset_name?: string;
      name?: string;
      sector?: string;
      current_weight?: number;
      target_weight?: number;
      drift?: number;
      market_value_chf?: number;
      is_conflict?: boolean;
    }>;
  };
  proposed_swap?: {
    conflict_stock?: string;
    recommended_replacement?: string;
    replacement_name?: string;
    reason?: string;
    narratives?: {
      analytical?: string;
      inspiring?: string;
    };
  };
  call_transcript_buffer?: string;
  ui_hints?: string[];
  client_verbal_response?: string;
  rag_sources?: Array<{
    source?: string;
    content?: string;
    score?: number;
  }>;
}

function mapBackendClientState(data: BackendClientStateResponse): AgentWorkflowState {
  return {
    client_id: data.client_id,
    crm_dna: {
      name: data.name || "",
      risk_profile: data.risk_profile || "",
      esg_focus: data.esg_focus || "Standard",
      background: data.background || "",
      mandate_rules: Array.isArray(data.mandate_rules) ? data.mandate_rules : [],
    },
    portfolio_holdings: (data.portfolio?.holdings || []).map((holding) => ({
      valor: holding.valor || "",
      mic: holding.mic || "",
      ticker: holding.ticker || "",
      name: holding.name || holding.asset_name || "",
      sector: holding.sector || "",
      current_weight: Number(holding.current_weight || 0),
      target_weight: Number(holding.target_weight || 0),
      drift: Number(holding.drift || 0),
      market_value_chf: Number(holding.market_value_chf || 0),
      is_conflict: Boolean(holding.is_conflict),
    })),
    active_alerts: Array.isArray(data.active_alerts) ? data.active_alerts : [],
    proposed_swaps: data.proposed_swap
      ? [
          {
            conflict_stock: data.proposed_swap.conflict_stock || "",
            recommended_replacement: data.proposed_swap.recommended_replacement || "",
            replacement_name: data.proposed_swap.replacement_name || "",
            reason: data.proposed_swap.reason || "",
          },
        ]
      : [],
    generated_narratives: data.proposed_swap?.narratives || {},
    call_transcript_buffer: data.call_transcript_buffer || "",
    ui_hints: Array.isArray(data.ui_hints) ? data.ui_hints : [],
    client_verbal_response: data.client_verbal_response || "",
    rag_sources: Array.isArray(data.rag_sources)
      ? data.rag_sources.map((src) => ({
          source: src.source || "doc",
          content: src.content || "",
          score: Number(src.score || 0),
        }))
      : [],
  };
}

export function useAudioRecorder(clientId: string) {
  const [agentState, setAgentState] = useState<AgentWorkflowState | null>(null);
  const [isRecording, setIsRecording] = useState(false);

  const loadClientState = async (refresh = false) => {
    if (!clientId) return;
    try {
      const res = await fetch(`${API_BASE_URL}/api/client/${clientId}${refresh ? "?refresh=true" : ""}`);
      if (res.ok) {
        const data = await res.json();
        setAgentState(mapBackendClientState(data));
      }
    } catch (err) {
      console.warn("[ClientState] Could not load client state from backend:", err);
    }
  };

  // Initialize live state from the REST backend for the selected client
  useEffect(() => {
    let isMounted = true;

    const initState = async () => {
      if (!clientId) return;
      try {
        const res = await fetch(`${API_BASE_URL}/api/client/${clientId}`);
        if (!isMounted) return;
        if (res.ok) {
          const data = await res.json();
          setAgentState(mapBackendClientState(data));
        }
      } catch (err) {
        console.warn("[ClientState] Could not load client state from backend:", err);
      }
    };

    void initState();

    return () => {
      isMounted = false;
    };
  }, [clientId]);

  const resetState = async () => {
    if (!clientId) return;
    try {
      const res = await fetch(`${API_BASE_URL}/api/client/${clientId}/reset`, {
        method: "POST",
      });
      if (res.ok) {
        await loadClientState(true);
      }
    } catch (err) {
      console.error("[ClientState] Failed to reset client state:", err);
    }
  };

  const sendTextMessage = async (msg: string) => {
    if (!clientId || !msg.trim()) return;
    try {
      const res = await fetch(`${API_BASE_URL}/api/client/${clientId}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: msg }),
      });
      if (res.ok) {
        const data = await res.json();
        setAgentState(mapBackendClientState(data));
      }
    } catch (err) {
      console.error("[ClientState] Failed to send chat message:", err);
    }
  };

  const simulateNews = async (headline: string) => {
    if (!clientId || !headline.trim()) return;
    try {
      const res = await fetch(`${API_BASE_URL}/api/client/${clientId}/simulate-news`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ headline }),
      });
      if (res.ok) {
        const data = await res.json();
        setAgentState(mapBackendClientState(data));
      }
    } catch (err) {
      console.error("[ClientState] Failed to simulate news:", err);
    }
  };

  return {
    agentState,
    resetState,
    isRecording,
    isConnected: true,
    latestTranscript: agentState?.call_transcript_buffer || "",
    errorMsg: "",
    startRecording: () => setIsRecording(true),
    stopRecording: () => setIsRecording(false),
    sendTextMessage,
    simulateNews,
    loadClientState
  };
}

