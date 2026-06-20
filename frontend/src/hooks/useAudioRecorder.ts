import { useState, useEffect, useRef } from "react";
import { CRM_DATA } from "../data/crm_data";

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
}

export function useAudioRecorder(clientId: string) {
  const [isRecording, setIsRecording] = useState(false);
  const [isConnected, setIsConnected] = useState(false);
  const [agentState, setAgentState] = useState<AgentWorkflowState | null>(null);
  const [localAgentState, setLocalAgentState] = useState<AgentWorkflowState | null>(null);
  const [latestTranscript, setLatestTranscript] = useState("");
  const [errorMsg, setErrorMsg] = useState("");

  const wsRef = useRef<WebSocket | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);

  // Initialize local agent state for simulation
  useEffect(() => {
    if (!clientId) return;
    const db = CRM_DATA[clientId];
    if (db) {
      let initialResponse = "Hello. Let's discuss my portfolio.";
      if (clientId === "schneider") {
        initialResponse = "Hello Beat. I saw the news regarding Global Pharma Corp. How is our portfolio affected by this recall?";
      } else if (clientId === "huber") {
        initialResponse = "Hi Thomas. I'm concerned about EcoPower's pivot towards coal. What actions are we taking?";
      } else if (clientId === "raeber") {
        initialResponse = "Greetings. I noticed our portfolio exceeded the US equity limit. Let's review the re-balancing options.";
      } else if (clientId === "ammann") {
        initialResponse = "Hello. Let's discuss topping up our AI allocations to get back to target weights.";
      }

      const initialHints = [
        `Suggested Action: Pitch ${
          clientId === "schneider" ? "Swiss Biotech Fund (SBT) swap" :
          clientId === "huber" ? "Global Reforestation Fund (GRF) swap" :
          clientId === "raeber" ? "Euro Stoxx Tech ETF (EUST) rebalance" :
          "NVIDIA (NVDA) allocation"
        }`,
        "Welcome: Speak or select a mock prompt to begin client conversation."
      ];

      setLocalAgentState({
        client_id: clientId,
        crm_dna: {
          name: db.name,
          risk_profile: db.risk_profile,
          esg_focus: db.esg_focus,
          background: db.background,
          mandate_rules: db.mandate_rules,
        },
        portfolio_holdings: db.portfolio.holdings,
        active_alerts: db.active_alerts,
        proposed_swaps: [
          {
            conflict_stock: db.proposed_swap.conflict_stock,
            recommended_replacement: db.proposed_swap.recommended_replacement,
            replacement_name: db.proposed_swap.replacement_name,
            reason: db.proposed_swap.reason,
          }
        ],
        generated_narratives: db.proposed_swap.narratives,
        call_transcript_buffer: "",
        ui_hints: initialHints,
        client_verbal_response: initialResponse,
      });
    }
  }, [clientId]);

  // Initialize WebSocket connection
  useEffect(() => {
    if (!clientId) return;

    const wsUrl = `ws://127.0.0.1:8000/api/stream/call/${clientId}`;
    console.log(`[AudioRecorder] Connecting to ${wsUrl}...`);
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => {
      console.log("[AudioRecorder] WebSocket connection established.");
      setIsConnected(true);
      setErrorMsg("");
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === "state_update") {
          setAgentState(data.state);
          if (data.transcript) {
            setLatestTranscript(data.transcript);
          }
        } else if (data.type === "stt_failed") {
          console.warn("[AudioRecorder] STT failed:", data.message);
          setErrorMsg(data.message);
        } else if (data.type === "error") {
          console.error("[AudioRecorder] Error from server:", data.message);
          setErrorMsg(data.message);
        }
      } catch (err) {
        console.error("[AudioRecorder] Failed to parse WebSocket message:", err);
      }
    };

    ws.onerror = (error) => {
      console.error("[AudioRecorder] WebSocket error:", error);
      setErrorMsg("WebSocket connection failed. Running in Local Simulation mode.");
    };

    ws.onclose = () => {
      console.log("[AudioRecorder] WebSocket connection closed.");
      setIsConnected(false);
    };

    return () => {
      if (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING) {
        ws.close();
      }
    };
  }, [clientId]);

  const startRecording = async () => {
    if (!isConnected || !wsRef.current) {
      setErrorMsg("Cannot record: Not connected to backend server.");
      return;
    }

    try {
      setErrorMsg("");
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;

      // Select mime type supported by the browser
      let options = {};
      if (MediaRecorder.isTypeSupported("audio/webm")) {
        options = { mimeType: "audio/webm" };
      } else if (MediaRecorder.isTypeSupported("audio/ogg")) {
        options = { mimeType: "audio/ogg" };
      } else if (MediaRecorder.isTypeSupported("audio/mp4")) {
        options = { mimeType: "audio/mp4" };
      }

      const mediaRecorder = new MediaRecorder(stream, options);
      mediaRecorderRef.current = mediaRecorder;

      mediaRecorder.ondataavailable = async (event) => {
        if (event.data.size > 0 && wsRef.current?.readyState === WebSocket.OPEN) {
          // Send raw audio chunk as binary message
          const arrayBuffer = await event.data.arrayBuffer();
          wsRef.current.send(arrayBuffer);
        }
      };

      // Start recording, chunking audio every 250ms
      mediaRecorder.start(250);
      setIsRecording(true);
      console.log("[AudioRecorder] Recording started.");
    } catch (err) {
      console.error("[AudioRecorder] Failed to start recording:", err);
      setErrorMsg("Microphone permission denied or device unavailable.");
    }
  };

  const stopRecording = () => {
    if (!mediaRecorderRef.current || !isRecording) return;

    mediaRecorderRef.current.stop();
    setIsRecording(false);
    console.log("[AudioRecorder] Recording stopped.");

    // Stop all audio tracks to release microphone
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }

    // Send end of speech signal after stop has processed final chunks
    setTimeout(() => {
      if (wsRef.current?.readyState === WebSocket.OPEN) {
        wsRef.current.send(JSON.stringify({ type: "end_of_speech" }));
        console.log("[AudioRecorder] Sent end_of_speech signal.");
      }
    }, 400);
  };

  const sendTextMessage = (text: string) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: "text_input", text }));
      console.log(`[AudioRecorder] Sent text injection: "${text}"`);
    } else {
      console.log(`[AudioRecorder] Local text simulation: "${text}"`);
      setLocalAgentState((prev) => {
        if (!prev) return null;

        const transcript = (prev.call_transcript_buffer
          ? prev.call_transcript_buffer + " " + text
          : text).toLowerCase();

        let response = prev.client_verbal_response;
        const hints = [...prev.ui_hints];
        const alerts = [...prev.active_alerts];

        // Remove welcome hint if exists
        const cleanHints = hints.filter((h) => !h.startsWith("Welcome:"));

        if (clientId === "schneider") {
          if (!cleanHints.includes("Suggested Action: Pitch Swiss Biotech Fund (SBT) swap")) {
            cleanHints.unshift("Suggested Action: Pitch Swiss Biotech Fund (SBT) swap");
          }

          if (transcript.includes("recall") || transcript.includes("fda") || transcript.includes("pharma")) {
            response = "FDA recalls are extremely worrying, Beat. GPC was a core holding because they promised to fund research in chronic-illness. What happened, and does this mean we should fully exit?";
            if (!cleanHints.includes("Active Hint: Highlight FDA recalling GPC products")) {
              cleanHints.push("Active Hint: Highlight FDA recalling GPC products");
            }
            if (!alerts.some((a) => a.type === "live_speech_trigger" && a.title === "Pharma Recall Discussion")) {
              alerts.push({
                type: "live_speech_trigger",
                severity: "high",
                title: "Pharma Recall Discussion",
                description: "User mentioned pharma regulation/recall. Emphasize regulatory risks of GPC.",
              });
            }
          } else if (transcript.includes("biotech") || transcript.includes("sbt") || transcript.includes("swap")) {
            response = "The Swiss Biotech Fund sounds like a cleaner alternative. By reinvesting there, do we still support local innovation without having single-stock clinical trial risk?";
            if (transcript.includes("risk") || transcript.includes("volatility")) {
              if (!cleanHints.includes("Active Hint: Quote 4.2% lower volatility in Swiss Biotech Fund")) {
                cleanHints.push("Active Hint: Quote 4.2% lower volatility in Swiss Biotech Fund");
              }
            }
          } else if (transcript.includes("fees") || transcript.includes("cost") || transcript.includes("transaction")) {
            response = "Good to know the switching costs are zero. Let's execute this swap today to keep my portfolio compliant.";
          } else {
            response = "I understand. Let's make sure our asset swap maintains compliance with my chronic-illness funding goals.";
          }
        } else if (clientId === "huber") {
          if (!cleanHints.includes("Suggested Action: Pitch Global Reforestation Fund (GRF) swap")) {
            cleanHints.unshift("Suggested Action: Pitch Global Reforestation Fund (GRF) swap");
          }

          if (transcript.includes("coal") || transcript.includes("fossil") || transcript.includes("ecopower")) {
            response = "EcoPower acquired a coal plant? That is unacceptable and directly violates my values. We must divest immediately. What clean alternative do we have?";
            if (!cleanHints.includes("Active Hint: Divestment compliance for coal plant acquisition")) {
              cleanHints.push("Active Hint: Divestment compliance for coal plant acquisition");
            }
            if (!alerts.some((a) => a.type === "live_speech_trigger" && a.title === "Fossil Fuel Exposure Discussion")) {
              alerts.push({
                type: "live_speech_trigger",
                severity: "medium",
                title: "Fossil Fuel Exposure Discussion",
                description: "User discussed EcoPower's coal plant acquisition violating ESG mandates.",
              });
            }
          } else if (transcript.includes("reforestation") || transcript.includes("grf") || transcript.includes("carbon")) {
            response = "I love the idea of investing in live forestry and carbon offset timberlands. What kind of yield does the Global Reforestation Fund expect?";
            if (!cleanHints.includes("Active Hint: Highlight carbon offset metric of 5.8% yielding timberland")) {
              cleanHints.push("Active Hint: Highlight carbon offset metric of 5.8% yielding timberland");
            }
            if (!alerts.some((a) => a.type === "live_speech_trigger" && a.title === "Reforestation / Carbon Offsets")) {
              alerts.push({
                type: "live_speech_trigger",
                severity: "medium",
                title: "Reforestation / Carbon Offsets",
                description: "User initiated conversation on forestry carbon sink capabilities.",
              });
            }
          } else {
            response = "Let's align my holdings back to green tech. Divesting from coal is a non-negotiable for me.";
          }
        } else if (clientId === "raeber") {
          if (!cleanHints.includes("Suggested Action: Pitch Euro Stoxx Tech ETF (EUST) rebalance")) {
            cleanHints.unshift("Suggested Action: Pitch Euro Stoxx Tech ETF (EUST) rebalance");
          }

          if (transcript.includes("drift") || transcript.includes("microsoft") || transcript.includes("limit") || transcript.includes("allocation")) {
            response = "Ah, yes. I see Microsoft's rally pushed us past our 20% limit. I want to lock in profits, but where are we re-allocating the capital?";
            if (!cleanHints.includes("Active Hint: Explain 4.5% US Tech over-allocation")) {
              cleanHints.push("Active Hint: Explain 4.5% US Tech over-allocation");
            }
            if (!alerts.some((a) => a.type === "live_speech_trigger" && a.title === "Mandate Compliance Audit")) {
              alerts.push({
                type: "live_speech_trigger",
                severity: "high",
                title: "Mandate Compliance Audit",
                description: "User discussed the 20% geographical allocation limits for US equities.",
              });
            }
          } else if (transcript.includes("euro stoxx") || transcript.includes("eust") || transcript.includes("tracking") || transcript.includes("etf")) {
            response = "Reinvesting the excess tech allocation in the Euro Stoxx Tech ETF sounds compliant. Is the tracking error under 1.1%?";
            if (!cleanHints.includes("Active Hint: Mention tracking error < 1.1%")) {
              cleanHints.push("Active Hint: Mention tracking error < 1.1%");
            }
          } else {
            response = "As long as we keep tracking error minimized and stay within my 20% US equity limit, I'm happy to rebalance.";
          }
        } else if (clientId === "ammann") {
          if (!cleanHints.includes("Suggested Action: Top up NVIDIA (NVDA) allocation")) {
            cleanHints.unshift("Suggested Action: Top up NVIDIA (NVDA) allocation");
          }

          if (transcript.includes("underweight") || transcript.includes("cash drag") || transcript.includes("ai allocation")) {
            response = "Yes, I wanted a full 20% exposure to AI. Why has cash drag kept us at 15%?";
            if (!cleanHints.includes("Active Hint: Mention 5% underweight due to cash drag")) {
              cleanHints.push("Active Hint: Mention 5% underweight due to cash drag");
            }
            if (!alerts.some((a) => a.type === "live_speech_trigger" && a.title === "AI Growth Allocation")) {
              alerts.push({
                type: "live_speech_trigger",
                severity: "medium",
                title: "AI Growth Allocation",
                description: "User discussing topping up NVIDIA to align back to 20% target.",
              });
            }
          } else if (transcript.includes("nvidia") || transcript.includes("nvda") || transcript.includes("top-up")) {
            response = "Topping up NVIDIA to the targeted 20% limit is exactly what I want. Can we trim our overweight position in Swiss Re to fund this?";
            if (!cleanHints.includes("Active Hint: Explain NVIDIA GPU chip positioning")) {
              cleanHints.push("Active Hint: Explain NVIDIA GPU chip positioning");
            }
          } else {
            response = "AI computing infrastructure is where I see the growth. Let's rebalance our cash drag into it.";
          }
        }

        return {
          ...prev,
          call_transcript_buffer: prev.call_transcript_buffer ? prev.call_transcript_buffer + " " + text : text,
          client_verbal_response: response,
          ui_hints: cleanHints,
          active_alerts: alerts,
        };
      });
    }
  };

  const resetState = () => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: "clear_transcript" }));
      setLatestTranscript("");
      setErrorMsg("");
      console.log("[AudioRecorder] Sent clear_transcript signal.");
    } else {
      // Local reset
      const db = CRM_DATA[clientId];
      if (db) {
        let initialResponse = "Hello. Let's discuss my portfolio.";
        if (clientId === "schneider") {
          initialResponse = "Hello Beat. I saw the news regarding Global Pharma Corp. How is our portfolio affected by this recall?";
        } else if (clientId === "huber") {
          initialResponse = "Hi Thomas. I'm concerned about EcoPower's pivot towards coal. What actions are we taking?";
        } else if (clientId === "raeber") {
          initialResponse = "Greetings. I noticed our portfolio exceeded the US equity limit. Let's review the re-balancing options.";
        } else if (clientId === "ammann") {
          initialResponse = "Hello. Let's discuss topping up our AI allocations to get back to target weights.";
        }

        const initialHints = [
          `Suggested Action: Pitch ${
            clientId === "schneider" ? "Swiss Biotech Fund (SBT) swap" :
            clientId === "huber" ? "Global Reforestation Fund (GRF) swap" :
            clientId === "raeber" ? "Euro Stoxx Tech ETF (EUST) rebalance" :
            "NVIDIA (NVDA) allocation"
          }`,
          "Welcome: Speak or select a mock prompt to begin client conversation."
        ];

        setLocalAgentState({
          client_id: clientId,
          crm_dna: {
            name: db.name,
            risk_profile: db.risk_profile,
            esg_focus: db.esg_focus,
            background: db.background,
            mandate_rules: db.mandate_rules,
          },
          portfolio_holdings: db.portfolio.holdings,
          active_alerts: db.active_alerts,
          proposed_swaps: [
            {
              conflict_stock: db.proposed_swap.conflict_stock,
              recommended_replacement: db.proposed_swap.recommended_replacement,
              replacement_name: db.proposed_swap.replacement_name,
              reason: db.proposed_swap.reason,
            }
          ],
          generated_narratives: db.proposed_swap.narratives,
          call_transcript_buffer: "",
          ui_hints: initialHints,
          client_verbal_response: initialResponse,
        });
        setLatestTranscript("");
        setErrorMsg("");
        console.log("[AudioRecorder] Reset local simulation state.");
      }
    }
  };

  return {
    isRecording,
    isConnected,
    agentState: isConnected ? agentState : localAgentState,
    latestTranscript,
    errorMsg,
    startRecording,
    stopRecording,
    sendTextMessage,
    resetState,
  };
}
