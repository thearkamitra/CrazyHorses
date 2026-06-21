import React, { useState, useRef, useEffect } from "react";
import { Terminal, Send, Volume2, HelpCircle, MessageSquare, BookOpen } from "lucide-react";
import { AgentWorkflowState } from "../hooks/useAudioRecorder";

interface ChatTerminalProps {
  state: AgentWorkflowState | null;
  sendTextMessage: (msg: string) => Promise<void>;
}

export default function ChatTerminal({ state, sendTextMessage }: ChatTerminalProps) {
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
      <div className="flex flex-col items-center justify-center h-full p-8 text-zinc-400 border border-dashed border-zinc-200 rounded-2xl bg-white shadow-sm">
        <Terminal className="w-12 h-12 mb-3 text-zinc-300 animate-pulse" />
        <p className="text-sm font-medium">Chat terminal will load with active client</p>
      </div>
    );
  }

  const { client_id, crm_dna, call_transcript_buffer, client_verbal_response, ui_hints, rag_sources } = state;

  const sourceLabels: Record<string, string> = {
    portfolio: "Portfolio",
    cio: "CIO List",
    news: "News",
    verdict: "Compliance",
    doc: "Document",
  };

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
    <div className="flex flex-col h-full bg-white border border-zinc-200 rounded-2xl p-6 shadow-sm relative overflow-hidden transition-all duration-300 hover:border-zinc-300">
      <div className="absolute top-0 left-0 w-48 h-48 bg-emerald-500/5 rounded-full filter blur-3xl pointer-events-none" />

      {/* Terminal Title */}
      <div className="flex items-center justify-between border-b border-zinc-100 pb-4 mb-4">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-zinc-50 border border-zinc-200 rounded-xl flex items-center justify-center">
            <Terminal className="w-6 h-6 text-emerald-550 animate-pulse" />
          </div>
          <div>
            <h2 className="text-xl font-semibold text-zinc-900 flex items-center gap-2">
              Client Terminal
              <span className="w-2 h-2 rounded-full bg-emerald-500 animate-ping inline-block" />
            </h2>
            <p className="text-xs text-zinc-400">Live conversation simulation</p>
          </div>
        </div>
      </div>

      {/* Conversations Bubble Box */}
      <div 
        ref={scrollRef}
        className="flex-1 min-h-[160px] max-h-[220px] overflow-y-auto mb-4 border border-zinc-100 rounded-xl bg-zinc-50 p-4 space-y-3 font-mono text-xs"
      >
        {conversations.map((msg, idx) => (
          <div 
            key={idx} 
            className={`flex flex-col max-w-[85%] ${msg.role === "rm" ? "ml-auto items-end" : "mr-auto items-start"}`}
          >
            <span className="text-[10px] text-zinc-400 mb-1">
              {msg.role === "rm" ? "Sarah Meier (RM)" : crm_dna.name}
            </span>
            <div 
              className={`p-3 rounded-2xl border text-xs leading-relaxed ${
                msg.role === "rm" 
                  ? "bg-white border-zinc-200 text-zinc-800 shadow-sm" 
                  : "bg-emerald-50 border-emerald-200 text-emerald-700"
              }`}
            >
              {msg.text}
            </div>
          </div>
        ))}
      </div>

      {/* Audio response text if present */}
      {client_verbal_response && (
        <div className="mb-4 p-3.5 bg-emerald-50 border border-emerald-200 rounded-xl flex items-start gap-3 shadow-sm">
          <Volume2 className="w-5 h-5 text-emerald-600 shrink-0 mt-0.5 animate-bounce" />
          <div>
            <div className="text-[10px] uppercase font-bold tracking-wider text-emerald-600 mb-1">Client Verbal Response</div>
            <p className="text-xs text-zinc-700 leading-relaxed italic">&quot;{client_verbal_response}&quot;</p>
          </div>
        </div>
      )}

      {/* RAG retrieved sources grounding the client reply */}
      {rag_sources && rag_sources.length > 0 && (
        <div className="mb-4">
          <h3 className="text-[10px] font-semibold text-zinc-400 uppercase tracking-wider mb-2 flex items-center gap-1.5">
            <BookOpen className="w-3.5 h-3.5 text-violet-500" /> Grounded on (RAG)
          </h3>
          <div className="space-y-1.5">
            {rag_sources.map((src, idx) => (
              <div
                key={idx}
                className="flex items-start gap-2 p-2 rounded-lg bg-violet-50/50 border border-violet-100 text-[10px] text-zinc-600"
                title={src.content}
              >
                <span className="shrink-0 px-1.5 py-0.5 rounded bg-white border border-violet-200 text-violet-600 font-bold uppercase tracking-wide text-[8px]">
                  {sourceLabels[src.source] || src.source}
                </span>
                <span className="line-clamp-2 leading-relaxed">{src.content}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Dynamic Hints */}
      {ui_hints.length > 0 && (
        <div className="mb-4">
          <h3 className="text-[10px] font-semibold text-zinc-400 uppercase tracking-wider mb-2 flex items-center gap-1.5">
            <HelpCircle className="w-3.5 h-3.5 text-zinc-400" /> UI Orchestration Hints
          </h3>
          <div className="flex flex-wrap gap-2">
            {ui_hints.map((hint, idx) => (
              <span 
                key={idx} 
                className="text-[9px] px-2 py-1 rounded bg-white border border-zinc-200 text-zinc-600 shadow-sm"
              >
                {hint}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Preset speech selections */}
      <div className="mb-4">
        <h3 className="text-[10px] font-semibold text-zinc-400 uppercase tracking-wider mb-2 flex items-center gap-1.5">
          <MessageSquare className="w-3.5 h-3.5 text-zinc-400" /> Preset Conversation Starters
        </h3>
        <div className="grid grid-cols-1 gap-2">
          {clientPresets.map((preset, idx) => (
            <button
              key={idx}
              onClick={() => handleSend(preset)}
              disabled={isSending}
              className="text-left text-[11px] p-2.5 bg-zinc-50 hover:bg-zinc-100 border border-zinc-150 rounded-xl text-zinc-650 hover:text-zinc-850 transition-all cursor-pointer disabled:opacity-50 truncate shadow-sm"
            >
              &quot;{preset}&quot;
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
          className="flex-1 bg-zinc-50 border border-zinc-200 hover:border-zinc-300 focus:border-zinc-350 rounded-xl px-4 py-3 text-xs text-zinc-900 placeholder-zinc-400 outline-none transition-all shadow-inner"
        />
        <button
          type="submit"
          disabled={!inputText.trim() || isSending}
          className="p-3 rounded-xl bg-zinc-900 hover:bg-zinc-850 text-white font-semibold transition-all cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed shrink-0 shadow-lg"
        >
          <Send className="w-4 h-4 text-white" />
        </button>
      </form>
    </div>
  );
}
