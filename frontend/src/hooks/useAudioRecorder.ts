import { useState, useEffect, useRef } from "react";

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
}

export function useAudioRecorder(clientId: string) {
  const [isRecording, setIsRecording] = useState(false);
  const [isConnected, setIsConnected] = useState(false);
  const [agentState, setAgentState] = useState<AgentWorkflowState | null>(null);
  const [latestTranscript, setLatestTranscript] = useState("");
  const [errorMsg, setErrorMsg] = useState("");

  const wsRef = useRef<WebSocket | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);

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
      setErrorMsg("WebSocket connection to advisory backend failed. Please ensure the backend is running at http://127.0.0.1:8000.");
    };

    ws.onclose = () => {
      console.log("[AudioRecorder] WebSocket connection closed.");
      setIsConnected(false);
      setAgentState(null);
    };

    return () => {
      if (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING) {
        ws.close();
      }
    };
  }, [clientId]);

  const startRecording = async () => {
    if (!VOICE_ENABLED) {
      setErrorMsg("Voice recording feature is currently disabled.");
      return;
    }

    if (!isConnected || !wsRef.current) {
      setErrorMsg("Cannot record: Not connected to backend server.");
      return;
    }

    try {
      setErrorMsg("");
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;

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
          const arrayBuffer = await event.data.arrayBuffer();
          wsRef.current.send(arrayBuffer);
        }
      };

      mediaRecorder.start(250);
      setIsRecording(true);
      console.log("[AudioRecorder] Recording started.");
    } catch (err) {
      console.error("[AudioRecorder] Failed to start recording:", err);
      setErrorMsg("Microphone permission denied or device unavailable.");
    }
  };

  const stopRecording = () => {
    if (!VOICE_ENABLED) return;
    if (!mediaRecorderRef.current || !isRecording) return;

    mediaRecorderRef.current.stop();
    setIsRecording(false);
    console.log("[AudioRecorder] Recording stopped.");

    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }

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
      console.log(`[AudioRecorder] Sent text input: "${text}"`);
    } else {
      console.warn(`[AudioRecorder] Cannot send message: Not connected to backend server.`);
      setErrorMsg("Cannot send message: Not connected to backend server.");
    }
  };

  const resetState = () => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: "clear_transcript" }));
      setLatestTranscript("");
      setErrorMsg("");
      console.log("[AudioRecorder] Sent clear_transcript signal.");
    } else {
      console.warn("[AudioRecorder] Cannot reset: Not connected to backend server.");
      setErrorMsg("Cannot reset: Not connected to backend server.");
    }
  };

  return {
    isRecording,
    isConnected,
    agentState,
    latestTranscript,
    errorMsg,
    startRecording,
    stopRecording,
    sendTextMessage,
    resetState,
  };
}
