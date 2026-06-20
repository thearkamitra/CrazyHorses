import React, { useState, useEffect, useRef } from "react";
import { AlertCircle, RefreshCw, Terminal, Send } from "lucide-react";
import { AgentWorkflowState, VOICE_ENABLED } from "../hooks/useAudioRecorder";

interface LiveCallProps {
  clientId: string;
  isRecording: boolean;
  isConnected: boolean;
  agentState: AgentWorkflowState | null;
  errorMsg: string;
  startRecording: () => void;
  stopRecording: () => void;
  sendTextMessage: (text: string) => void;
  resetState: () => void;
}

interface Message {
  id: string;
  sender: "user" | "client";
  text: string;
  timestamp: string;
}

export default function LiveCall({
  clientId,
  isRecording,
  isConnected,
  agentState,
  errorMsg,
  startRecording,
  stopRecording,
  sendTextMessage,
  resetState,
}: LiveCallProps) {
  const lastSpokenRef = useRef("");
  const [chatInput, setChatInput] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const lastTranscriptRef = useRef("");
  const messagesEndRef = useRef<HTMLDivElement | null>(null);

  // Sync client response to message history
  useEffect(() => {
    if (agentState?.client_verbal_response) {
      setMessages((prev) => {
        const lastMsg = prev[prev.length - 1];
        if (lastMsg && lastMsg.sender === "client" && lastMsg.text === agentState.client_verbal_response) {
          return prev;
        }
        return [
          ...prev,
          {
            id: Math.random().toString(36).substr(2, 9),
            sender: "client",
            text: agentState.client_verbal_response,
            timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
          }
        ];
      });
    }
  }, [agentState?.client_verbal_response]);

  // Sync user speech transcript to message history (only if VOICE is enabled)
  useEffect(() => {
    if (!VOICE_ENABLED) return;
    const currentBuffer = agentState?.call_transcript_buffer || "";
    const lastBuffer = lastTranscriptRef.current;
    if (currentBuffer.length > lastBuffer.length) {
      const newText = currentBuffer.substring(lastBuffer.length).trim();
      if (newText) {
        setMessages((prev) => {
          const lastMsg = prev[prev.length - 1];
          if (lastMsg && lastMsg.sender === "user" && lastMsg.text.toLowerCase() === newText.toLowerCase()) {
            return prev;
          }
          return [
            ...prev,
            {
              id: Math.random().toString(36).substr(2, 9),
              sender: "user",
              text: newText,
              timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
            }
          ];
        });
      }
    }
    lastTranscriptRef.current = currentBuffer;
  }, [agentState?.call_transcript_buffer]);

  // Handle client switches and manual resets (remove mock client names)
  useEffect(() => {
    if (!agentState?.call_transcript_buffer) {
      lastTranscriptRef.current = "";
      let initialResponse = "Hello. Let's discuss my portfolio.";
      if (clientId === "schneider") {
        initialResponse = "Hello. How is our portfolio affected by the recall news regarding Global Pharma Corp?";
      } else if (clientId === "huber") {
        initialResponse = "Hello. I'm concerned about EcoPower's pivot towards coal. What actions are we taking?";
      } else if (clientId === "raeber") {
        initialResponse = "Greetings. I noticed our portfolio exceeded the US equity limit. Let's review the re-balancing options.";
      } else if (clientId === "ammann") {
        initialResponse = "Hello. Let's discuss topping up our AI allocations to get back to target weights.";
      }

      setMessages([
        {
          id: "welcome",
          sender: "client",
          text: initialResponse,
          timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
        }
      ]);
    }
  }, [agentState?.call_transcript_buffer, clientId]);

  // Scroll to bottom of chat
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSendText = (e: React.FormEvent) => {
    e.preventDefault();
    if (!chatInput.trim()) return;
    sendTextMessage(chatInput);
    setMessages((prev) => [
      ...prev,
      {
        id: Math.random().toString(36).substr(2, 9),
        sender: "user",
        text: chatInput,
        timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      }
    ]);
    setChatInput("");
  };

  // Browser Speech Synthesis - TTS (Only active if VOICE_ENABLED is true)
  useEffect(() => {
    if (!VOICE_ENABLED) return;
    if (
      agentState?.client_verbal_response &&
      agentState.client_verbal_response !== lastSpokenRef.current
    ) {
      if (typeof window !== "undefined" && window.speechSynthesis) {
        window.speechSynthesis.cancel();

        const utterance = new SpeechSynthesisUtterance(agentState.client_verbal_response);
        utterance.rate = 1.0;
        utterance.pitch = 1.0;

        const voices = window.speechSynthesis.getVoices();
        if (clientId === "raeber") {
          const femaleVoice = voices.find(
            (v) => v.name.includes("Samantha") || v.name.includes("Karen") || v.lang.includes("en-GB")
          );
          if (femaleVoice) utterance.voice = femaleVoice;
          utterance.rate = 0.95;
        } else if (clientId === "schneider") {
          const maleVoice = voices.find(
            (v) => v.name.includes("Daniel") || v.lang.includes("en-IE") || v.name.includes("Oliver")
          );
          if (maleVoice) utterance.voice = maleVoice;
        } else if (clientId === "huber") {
          const energeticVoice = voices.find(
            (v) => v.name.includes("Fred") || v.name.includes("Alex")
          );
          if (energeticVoice) utterance.voice = energeticVoice;
          utterance.rate = 1.05;
        } else {
          const defaultVoice = voices.find(
            (v) => v.name.includes("Alex") || v.lang.includes("en-US")
          );
          if (defaultVoice) utterance.voice = defaultVoice;
        }

        window.speechSynthesis.speak(utterance);
        lastSpokenRef.current = agentState.client_verbal_response;
      }
    }
  }, [agentState?.client_verbal_response, clientId]);

  return (
    <div className="flex flex-col h-full bg-zinc-950/50 backdrop-blur-md border border-zinc-900 rounded-2xl p-6 shadow-xl relative overflow-hidden transition-all duration-300 hover:border-zinc-800">
      <div className="absolute top-0 right-0 w-48 h-48 bg-rose-500/5 rounded-full filter blur-3xl pointer-events-none" />

      {/* Header */}
      <div className="flex items-center justify-between border-b border-zinc-900 pb-4 mb-4">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-zinc-900 border border-zinc-800 rounded-xl">
            <Terminal className="w-6 h-6 text-rose-400 animate-pulse" />
          </div>
          <div>
            <h2 className="text-xl font-semibold text-zinc-100">Live Client Conversation</h2>
            <p className="text-xs text-zinc-500">
              Chat Terminal Command Mode
            </p>
          </div>
        </div>
        
        {/* Status badges */}
        <div className="flex items-center gap-2">
          {isConnected ? (
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[10px] font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
              Connected
            </span>
          ) : (
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[10px] font-semibold bg-rose-500/10 text-rose-400 border border-rose-500/20">
              <span className="w-1.5 h-1.5 rounded-full bg-rose-500 animate-pulse" />
              Offline
            </span>
          )}
        </div>
      </div>

      {errorMsg && (
        <div className="mb-4 p-3 bg-rose-500/10 border border-rose-500/25 text-rose-400 rounded-xl text-xs flex items-start gap-2">
          <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Chat Terminal View */}
      <div className="flex-1 mb-5 flex flex-col min-h-[320px] bg-zinc-950 border border-zinc-900 rounded-2xl p-4 overflow-hidden relative font-mono text-xs shadow-inner">
        <div className="flex-grow overflow-y-auto space-y-4 pr-1 mb-3 max-h-[250px] scrollbar-thin">
          {messages.map((msg) => (
            <div key={msg.id} className="space-y-1">
              {msg.sender === "user" ? (
                <div className="text-zinc-500 leading-relaxed break-words">
                  [{msg.timestamp}] rm@chiron:~$ <span className="text-emerald-400 font-semibold">{msg.text}</span>
                </div>
              ) : (
                <div className="space-y-1 leading-relaxed">
                  <div className="text-zinc-500">
                    [{msg.timestamp}] {agentState?.crm_dna?.name || "Client"}:
                  </div>
                  <p className="text-zinc-300 pl-4 border-l border-zinc-800 italic break-words">
                    "{msg.text}"
                  </p>
                </div>
              )}
            </div>
          ))}
          <div ref={messagesEndRef} />
        </div>

        <form onSubmit={handleSendText} className="flex items-center gap-2 mt-auto pt-3 border-t border-zinc-900/60">
          <span className="text-rose-500 font-bold font-mono text-xs select-none animate-pulse">&gt;</span>
          <input
            type="text"
            value={chatInput}
            onChange={(e) => setChatInput(e.target.value)}
            disabled={!isConnected}
            placeholder={isConnected ? "Speak to client on the terminal..." : "Connecting to wealth advisory server..."}
            className="flex-grow bg-transparent border-none outline-none text-zinc-100 placeholder-zinc-700 text-xs font-mono py-1 focus:ring-0 focus:outline-none disabled:opacity-50"
          />
          <button
            type="submit"
            disabled={!chatInput.trim() || !isConnected}
            className={`p-1.5 rounded-lg border transition-all cursor-pointer flex items-center justify-center shrink-0 ${
              chatInput.trim() && isConnected
                ? "bg-rose-500/10 border-rose-500/30 text-rose-400 hover:bg-rose-500/20"
                : "bg-zinc-900 border-zinc-950 text-zinc-700 cursor-not-allowed"
            }`}
          >
            <Send className="w-3.5 h-3.5" />
          </button>
        </form>
      </div>

      {/* Suggestion / Compliance Action Cards */}
      <div className="mb-5">
        <h3 className="text-xs font-semibold text-zinc-500 uppercase tracking-wider mb-2.5">
          Real-time Compliance Suggestions (UI Hints)
        </h3>
        <div className="space-y-2">
          {agentState?.ui_hints && agentState.ui_hints.length > 0 ? (
            agentState.ui_hints.map((hint, idx) => {
              const isAction = hint.includes("Action:");
              return (
                <div
                  key={idx}
                  className={`p-3 rounded-xl border text-xs leading-snug flex items-start gap-2.5 transition-all duration-200 ${
                    isAction
                      ? "bg-emerald-500/10 border-emerald-500/35 text-emerald-400 shadow-[0_0_15px_rgba(16,185,129,0.05)] font-medium"
                      : "bg-zinc-900/50 border-zinc-900 text-zinc-300"
                  }`}
                >
                  <span
                    className={`w-2 h-2 rounded-full mt-1.5 shrink-0 ${
                      isAction ? "bg-emerald-400 shadow-[0_0_6px_rgba(52,211,153,0.5)]" : "bg-sky-400"
                    }`}
                  />
                  <span>{hint}</span>
                </div>
              );
            })
          ) : (
            <div className="p-3 bg-zinc-900/10 border border-zinc-900 rounded-xl text-xs text-zinc-600 italic text-center">
              Awaiting transcription triggers to populate compliance hints.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
