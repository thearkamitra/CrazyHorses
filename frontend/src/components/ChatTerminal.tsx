import React, { useState, useRef, useEffect } from "react";
import { Terminal, Send, Volume2, HelpCircle, MessageSquare } from "lucide-react";
import { AgentWorkflowState } from "../hooks/useAudioRecorder";

interface ChatTerminalProps {
  state: AgentWorkflowState | null;
  sendTextMessage: (msg: string) => Promise<void>;
  resetState: () => Promise<void>;
}

export default function ChatTerminal({ state, sendTextMessage, resetState }: ChatTerminalProps) {
  const [inputText, setInputText] = useState("");
  const [isSending, setIsSending] = useState(false);
  const scrollRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [state?.call_transcript_buffer, state?.client_verbal_response]);

  if (!state) {
    return (
      <div className="flex flex-col items-center justify-center h-full p-8 text-zinc-500 border border-dashed border-zinc-800 rounded-2xl bg-zinc-950/40">
        <Terminal className="w-12 h-12 mb-3 text-zinc-600 animate-pulse" />
        <p className="text-sm font-medium">Chat terminal will load with active client</p>
      </div>
    );
  }

  const { client_id, crm_dna, call_transcript_buffer, client_verbal_response, ui_hints } = state;

  // Split the buffer by space or parse it to display as a conversational bubble log
  const parseConversationLog = () => {
    const logs: Array<{ role: "rm" | "client"; text: string }> = [];
    
    // Fallback if call_transcript_buffer is empty
    if (!call_transcript_buffer && !client_verbal_response) {
      return [{ role: "client" as const, text: `Hello Beat, how does my portfolio look today?` }];
    }

    // We reconstruct conversational beats. 
    // To make it look like a nice chat log:
    if (call_transcript_buffer) {
      // Split buffer by some common speech boundaries or display as block
      logs.push({ role: "rm", text: call_transcript_buffer });
    }
    
    if (client_verbal_response) {
      logs.push({ role: "client", text: client_verbal_response });
    }

    return logs;
  };

  const conversations = parseConversationLog();

  // Presets based on client for one-click testing
  const presets: Record<string, string[]> = {
    schneider: [
      "How is our portfolio affected by the GPC recall?",
      "Can we swap GPC for Swiss Biotech Fund (SBT)?",
      "Are there transaction fees for this trade?"
    ],
    huber: [
      "I'm concerned about EcoPower's pivot to coal.",
      "What about the Global Reforestation Fund (GRF)?",
      "Let's align my holdings back to green tech."
    ],
    raeber: [
      "I see Microsoft pushed us past our 20% limit.",
      "Can we reinvest in Euro Stoxx Tech ETF (EUST)?",
      "What is the tracking error of EUST?"
    ],
    ammann: [
      "Why has cash drag kept us underweight in AI?",
      "Topping up NVIDIA to the targeted 20% limit is exactly what I want.",
      "Can we trim our overweight position in Swiss Re to fund this?"
    ]
  };

  const clientPresets = presets[client_id] || [
    "Review my portfolio compliance status.",
    "Do you recommend any swaps today?"
  ];

  const handleSend = async (text: string) => {
    if (!text.trim() || isSending) return;
    setIsSending(true);
    setInputText("");
    try {
      await sendTextMessage(text);
    } catch (err) {
      console.error(err);
    } finally {
      setIsSending(false);
    }
  };

  return (
    <div className="flex flex-col h-full bg-zinc-950/50 backdrop-blur-md border border-zinc-900 rounded-2xl p-6 shadow-xl relative overflow-hidden transition-all duration-300 hover:border-zinc-800">
      <div className="absolute top-0 left-0 w-48 h-48 bg-emerald-500/5 rounded-full filter blur-3xl pointer-events-none" />

      {/* Terminal Title */}
      <div className="flex items-center justify-between border-b border-zinc-900 pb-4 mb-4">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-zinc-900 border border-zinc-800 rounded-xl flex items-center justify-center">
            <Terminal className="w-6 h-6 text-emerald-400 animate-pulse" />
          </div>
          <div>
            <h2 className="text-xl font-semibold text-zinc-100 flex items-center gap-2">
              Client Terminal
              <span className="w-2 h-2 rounded-full bg-emerald-500 animate-ping inline-block" />
            </h2>
            <p className="text-xs text-zinc-500">Live conversation simulation</p>
          </div>
        </div>
      </div>

      {/* Conversations Bubble Box */}
      <div 
        ref={scrollRef}
        className="flex-1 min-h-[160px] max-h-[220px] overflow-y-auto mb-4 border border-zinc-900 rounded-xl bg-zinc-950/70 p-4 space-y-3 font-mono text-xs"
      >
        {conversations.map((msg, idx) => (
          <div 
            key={idx} 
            className={`flex flex-col max-w-[85%] ${msg.role === "rm" ? "ml-auto items-end" : "mr-auto items-start"}`}
          >
            <span className="text-[10px] text-zinc-600 mb-1">
              {msg.role === "rm" ? "Sarah Meier (RM)" : crm_dna.name}
            </span>
            <div 
              className={`p-3 rounded-2xl border text-xs leading-relaxed ${
                msg.role === "rm" 
                  ? "bg-zinc-900 border-zinc-800 text-zinc-200" 
                  : "bg-emerald-950/10 border-emerald-500/10 text-emerald-400"
              }`}
            >
              {msg.text}
            </div>
          </div>
        ))}
      </div>

      {/* Audio response text if present */}
      {client_verbal_response && (
        <div className="mb-4 p-3.5 bg-emerald-950/5 border border-emerald-500/20 rounded-xl flex items-start gap-3">
          <Volume2 className="w-5 h-5 text-emerald-400 shrink-0 mt-0.5 animate-bounce" />
          <div>
            <div className="text-[10px] uppercase font-bold tracking-wider text-emerald-400 mb-1">Client Verbal Response</div>
            <p className="text-xs text-zinc-300 leading-relaxed italic">"{client_verbal_response}"</p>
          </div>
        </div>
      )}

      {/* Dynamic Hints */}
      {ui_hints.length > 0 && (
        <div className="mb-4">
          <h3 className="text-[10px] font-semibold text-zinc-500 uppercase tracking-wider mb-2 flex items-center gap-1.5">
            <HelpCircle className="w-3.5 h-3.5 text-zinc-500" /> UI Orchestration Hints
          </h3>
          <div className="flex flex-wrap gap-2">
            {ui_hints.map((hint, idx) => (
              <span 
                key={idx} 
                className="text-[9px] px-2 py-1 rounded bg-zinc-900 border border-zinc-800 text-zinc-400"
              >
                {hint}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Preset speech selections */}
      <div className="mb-4">
        <h3 className="text-[10px] font-semibold text-zinc-500 uppercase tracking-wider mb-2 flex items-center gap-1.5">
          <MessageSquare className="w-3.5 h-3.5" /> Preset Conversation Starters
        </h3>
        <div className="grid grid-cols-1 gap-2">
          {clientPresets.map((preset, idx) => (
            <button
              key={idx}
              onClick={() => handleSend(preset)}
              disabled={isSending}
              className="text-left text-[11px] p-2.5 bg-zinc-900/60 hover:bg-zinc-900 border border-zinc-900 hover:border-zinc-800 rounded-xl text-zinc-400 hover:text-zinc-200 transition-all cursor-pointer disabled:opacity-50 truncate"
            >
              "{preset}"
            </button>
          ))}
        </div>
      </div>

      {/* Text Chat Bar */}
      <form 
        onSubmit={(e) => { e.preventDefault(); handleSend(inputText); }}
        className="flex items-center gap-2 mt-auto"
      >
        <input
          type="text"
          value={inputText}
          onChange={(e) => setInputText(e.target.value)}
          placeholder={`Type message to ${crm_dna.name}...`}
          className="flex-1 bg-zinc-950 border border-zinc-900 hover:border-zinc-800 focus:border-zinc-700 rounded-xl px-4 py-3 text-xs text-zinc-100 placeholder-zinc-600 outline-none transition-all"
        />
        <button
          type="submit"
          disabled={!inputText.trim() || isSending}
          className="p-3 rounded-xl bg-gradient-to-tr from-zinc-100 to-zinc-400 hover:from-white hover:to-zinc-300 text-black font-semibold transition-all cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed shrink-0 shadow-lg"
        >
          <Send className="w-4 h-4 text-black" />
        </button>
      </form>
    </div>
  );
}
