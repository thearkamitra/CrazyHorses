import React, { useState, useEffect, useRef } from "react";
import { Mic, MicOff, AlertCircle, Play, HelpCircle, RefreshCw, Terminal, Send } from "lucide-react";
import { AgentWorkflowState } from "../hooks/useAudioRecorder";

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
  const [selectedPreset, setSelectedPreset] = useState("");
  const lastSpokenRef = useRef("");

  interface Message {
    id: string;
    sender: "user" | "client";
    text: string;
    timestamp: string;
  }

  const [activeTab, setActiveTab] = useState<"terminal" | "voice">("terminal");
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

  // Sync user speech transcript to message history
  useEffect(() => {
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

  // Handle client switches and manual resets
  useEffect(() => {
    if (!agentState?.call_transcript_buffer) {
      lastTranscriptRef.current = "";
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
  }, [messages, activeTab]);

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

  useEffect(() => {
    if (
      agentState?.client_verbal_response &&
      agentState.client_verbal_response !== lastSpokenRef.current
    ) {
      if (typeof window !== "undefined" && window.speechSynthesis) {
        // Stop any ongoing speech first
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

  // Define speech presets based on the active client
  const presets: Record<string, Array<{ label: string; text: string }>> = {
    schneider: [
      {
        label: "Ask about FDA Recall",
        text: "Tell me about the regulatory recall FDA issued on Global Pharma Corp.",
      },
      {
        label: "Ask about Swiss Biotech Swap",
        text: "How does swapping to Swiss Biotech Fund affect my healthcare sector limit?",
      },
      {
        label: "Inquire about switching costs",
        text: "Are there any high transaction fees or switching costs for this asset swap?",
      },
    ],
    huber: [
      {
        label: "Flag EcoPower Coal violation",
        text: "Why is EcoPower Corp violating my strict fossil fuel exclusion mandate?",
      },
      {
        label: "Ask about Reforestation yield",
        text: "Tell me about the Global Reforestation Fund yields and ESG profile.",
      },
      {
        label: "Inquire about carbon footprint",
        text: "How much active carbon offsets does this reforestation project provide?",
      },
    ],
    raeber: [
      {
        label: "Audit US Tech Drift",
        text: "Show me my current US technology allocation drift metrics.",
      },
      {
        label: "Ask about Euro Stoxx ETF tracking",
        text: "What is the tracking error and compliance status of the Euro Stoxx Tech ETF?",
      },
      {
        label: "Confirm limit rules",
        text: "Does the Euro Stoxx Tech purchase keep me under my 20% US equity limit?",
      },
    ],
    ammann: [
      {
        label: "Address Underweight AI",
        text: "Why is my AI and disruptive technology allocation underweight?",
      },
      {
        label: "Inquire on NVIDIA Top-Up",
        text: "How will purchasing more NVIDIA shares fix my portfolio risk alignment?",
      },
      {
        label: "Ask about compute growth",
        text: "What are the long-term growth expectations for these GPU computing assets?",
      },
    ],
  };

  const clientPresets = presets[clientId] || [];

  const handleInjectPreset = (text: string) => {
    sendTextMessage(text);
    setSelectedPreset(text);
    setMessages((prev) => [
      ...prev,
      {
        id: Math.random().toString(36).substr(2, 9),
        sender: "user",
        text: text,
        timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      }
    ]);
  };

  return (
    <div className="flex flex-col h-full bg-zinc-950/50 backdrop-blur-md border border-zinc-900 rounded-2xl p-6 shadow-xl relative overflow-hidden transition-all duration-300 hover:border-zinc-800">
      <div className="absolute top-0 right-0 w-48 h-48 bg-rose-500/5 rounded-full filter blur-3xl pointer-events-none" />

      {/* Header */}
      <div className="flex items-center justify-between border-b border-zinc-900 pb-4 mb-4">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-zinc-900 border border-zinc-800 rounded-xl">
            {activeTab === "terminal" ? (
              <Terminal className="w-6 h-6 text-rose-400 animate-pulse" />
            ) : (
              <Mic className="w-6 h-6 text-rose-400" />
            )}
          </div>
          <div>
            <h2 className="text-xl font-semibold text-zinc-100">Live Client Conversation</h2>
            <p className="text-xs text-zinc-500">
              {activeTab === "terminal" ? "Chat Terminal Command Mode" : "Audio Stream & Suggestion Engine"}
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
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[10px] font-semibold bg-amber-500/10 text-amber-400 border border-amber-500/20">
              <span className="w-1.5 h-1.5 rounded-full bg-amber-500 animate-pulse" />
              Local Simulation
            </span>
          )}
        </div>
      </div>

      {/* Mode Navigation Tabs */}
      <div className="flex gap-2 p-1 bg-zinc-900/40 border border-zinc-900 rounded-xl mb-4">
        <button
          onClick={() => setActiveTab("terminal")}
          className={`flex-1 flex items-center justify-center gap-2 py-2 px-3 rounded-lg text-xs font-semibold transition-all cursor-pointer ${
            activeTab === "terminal"
              ? "bg-zinc-900 text-zinc-100 shadow-md border border-zinc-800"
              : "text-zinc-500 hover:text-zinc-300"
          }`}
        >
          <Terminal className="w-3.5 h-3.5" />
          Chat Terminal
        </button>
        <button
          onClick={() => setActiveTab("voice")}
          className={`flex-1 flex items-center justify-center gap-2 py-2 px-3 rounded-lg text-xs font-semibold transition-all cursor-pointer ${
            activeTab === "voice"
              ? "bg-zinc-900 text-zinc-100 shadow-md border border-zinc-800"
              : "text-zinc-500 hover:text-zinc-300"
          }`}
        >
          <Mic className="w-3.5 h-3.5" />
          Voice Streamer
        </button>
      </div>

      {errorMsg && (
        <div className="mb-4 p-3 bg-rose-500/10 border border-rose-500/25 text-rose-400 rounded-xl text-xs flex items-start gap-2">
          <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* CONDITIONAL RENDER BY ACTIVE TAB */}
      {activeTab === "voice" ? (
        <>
          {/* Mic Streaming Controller */}
          <div className="flex flex-col items-center justify-center p-6 bg-zinc-900/20 border border-zinc-900 rounded-2xl mb-5 text-center relative">
            {isRecording ? (
              <div className="flex flex-col items-center">
                {/* Animated Audio Soundwaves */}
                <div className="flex items-end gap-1.5 h-8 mb-5">
                  <div className="w-1 bg-rose-500 rounded animate-wave h-4" style={{ animationDelay: "0.1s" }} />
                  <div className="w-1 bg-rose-500 rounded animate-wave h-8" style={{ animationDelay: "0.2s" }} />
                  <div className="w-1 bg-rose-500 rounded animate-wave h-6" style={{ animationDelay: "0.3s" }} />
                  <div className="w-1 bg-rose-500 rounded animate-wave h-7" style={{ animationDelay: "0.4s" }} />
                  <div className="w-1 bg-rose-500 rounded animate-wave h-5" style={{ animationDelay: "0.5s" }} />
                  <div className="w-1 bg-rose-500 rounded animate-wave h-3" style={{ animationDelay: "0.6s" }} />
                </div>

                <button
                  onClick={stopRecording}
                  className="flex items-center justify-center w-16 h-16 rounded-full bg-rose-500 text-white shadow-lg hover:bg-rose-600 transition-transform active:scale-95 cursor-pointer border-4 border-rose-950 animate-pulse"
                >
                  <MicOff className="w-6 h-6" />
                </button>
                <span className="text-xs font-semibold text-rose-400 mt-3 uppercase tracking-wider">Streaming Mic Audio...</span>
                <span className="text-[10px] text-zinc-500 mt-1">Tap button when finished speaking to transcribe</span>
              </div>
            ) : (
              <div className="flex flex-col items-center">
                <div className="w-8 h-8 rounded-full border border-dashed border-zinc-800 mb-5 flex items-center justify-center text-zinc-600">
                  <Mic className="w-4 h-4" />
                </div>

                <button
                  onClick={startRecording}
                  disabled={!isConnected}
                  className={`flex items-center justify-center w-16 h-16 rounded-full shadow-lg transition-transform active:scale-95 cursor-pointer ${
                    isConnected 
                      ? "bg-zinc-800 hover:bg-zinc-700 text-zinc-100 hover:text-white border border-zinc-700" 
                      : "bg-zinc-950 text-zinc-700 border border-zinc-900 cursor-not-allowed"
                  }`}
                >
                  <Mic className="w-6 h-6 text-rose-400" />
                </button>
                <span className="text-xs font-semibold text-zinc-400 mt-3 uppercase tracking-wider">Microphone Off</span>
                <span className="text-[10px] text-zinc-500 mt-1">Tap to speak with client locally</span>
              </div>
            )}
          </div>

          {/* AI Client Verbal Speech Bubble */}
          {agentState?.client_verbal_response && (
            <div className="mb-5 p-4 bg-zinc-900 border border-zinc-800 rounded-2xl relative overflow-hidden transition-all duration-300">
              <div className="flex items-center gap-2 mb-2">
                <span className="w-1.5 h-1.5 rounded-full bg-rose-500 animate-pulse" />
                <h3 className="text-xs font-bold text-zinc-400 uppercase tracking-wider">
                  {agentState.crm_dna?.name || "Client"} Response
                </h3>
                <span className="text-[10px] text-zinc-500 ml-auto flex items-center gap-1">
                  <span className="w-1 h-1 rounded-full bg-zinc-600 animate-bounce" />
                  Speaking locally...
                </span>
              </div>
              <p className="text-sm leading-relaxed text-zinc-300 italic">
                "{agentState.client_verbal_response}"
              </p>
            </div>
          )}

          {/* Transcript live feed */}
          <div className="flex-1 mb-5 flex flex-col min-h-36">
            <div className="flex items-center justify-between mb-2">
              <h3 className="text-xs font-semibold text-zinc-500 uppercase tracking-wider">Live Transcript Feed</h3>
              {agentState?.call_transcript_buffer && (
                <button
                  onClick={resetState}
                  className="text-[10px] font-semibold text-zinc-500 hover:text-zinc-300 flex items-center gap-1 transition-colors cursor-pointer"
                >
                  <RefreshCw className="w-3 h-3" /> Clear
                </button>
              )}
            </div>
            <div className="flex-1 p-4 bg-zinc-900/30 border border-zinc-900 rounded-xl overflow-y-auto max-h-48 text-sm leading-relaxed text-zinc-300 font-sans">
              {agentState?.call_transcript_buffer ? (
                agentState.call_transcript_buffer
              ) : (
                <span className="text-zinc-600 italic">No audio recorded yet. Transcript will stream here...</span>
              )}
            </div>
          </div>
        </>
      ) : (
        /* Chat Terminal View */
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
              placeholder="Speak to client on the terminal..."
              className="flex-grow bg-transparent border-none outline-none text-zinc-100 placeholder-zinc-700 text-xs font-mono py-1 focus:ring-0 focus:outline-none"
            />
            <button
              type="submit"
              disabled={!chatInput.trim()}
              className={`p-1.5 rounded-lg border transition-all cursor-pointer flex items-center justify-center shrink-0 ${
                chatInput.trim()
                  ? "bg-rose-500/10 border-rose-500/30 text-rose-400 hover:bg-rose-500/20"
                  : "bg-zinc-900 border-zinc-950 text-zinc-700 cursor-not-allowed"
              }`}
            >
              <Send className="w-3.5 h-3.5" />
            </button>
          </form>
        </div>
      )}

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

      {/* Preset Injection Dropdown / Grid */}
      {clientPresets.length > 0 && (
        <div className="border-t border-zinc-900 pt-4">
          <h3 className="text-xs font-semibold text-zinc-500 uppercase tracking-wider mb-3 flex items-center gap-1">
            <HelpCircle className="w-3.5 h-3.5 text-zinc-500" /> Presets (Simulation Injection)
          </h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            {clientPresets.map((preset, idx) => (
              <button
                key={idx}
                onClick={() => handleInjectPreset(preset.text)}
                className="flex items-center justify-between text-left p-2.5 bg-zinc-900 border border-zinc-800 rounded-xl text-[11px] font-medium text-zinc-400 hover:text-zinc-200 hover:bg-zinc-900/80 hover:border-zinc-700 transition-all cursor-pointer truncate"
              >
                <span className="truncate mr-2">{preset.label}</span>
                <Play className="w-3 h-3 text-rose-400 shrink-0" />
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
