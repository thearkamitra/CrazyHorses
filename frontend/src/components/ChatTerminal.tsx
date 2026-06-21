import React, { useState, useRef, useEffect } from "react";
import { Terminal, Send, MessageSquare } from "lucide-react";
import { AgentWorkflowState } from "../hooks/useAudioRecorder";

interface ChatTerminalProps {
  state: AgentWorkflowState | null;
  sendTextMessage: (msg: string) => Promise<void>;
}

export default function ChatTerminal({ state, sendTextMessage }: ChatTerminalProps) {
  const [inputText, setInputText] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [localMessages, setLocalMessages] = useState<Array<{ role: "query" | "retriever"; text: string }>>([]);
  const scrollRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [localMessages]);

  useEffect(() => {
    if (state) {
      // Clear or initialize search logs specifically for this client
      setLocalMessages([
        { role: "retriever", text: `Retriever active. Ready to query system database for ${state.crm_dna.name}.` }
      ]);
    }
  }, [state?.client_id]);

  if (!state) {
    return (
      <div className="flex flex-col items-center justify-center h-full p-8 text-zinc-400 border border-dashed border-zinc-200 rounded-2xl bg-white shadow-sm">
        <Terminal className="w-12 h-12 mb-3 text-zinc-300 animate-pulse" />
        <p className="text-sm font-medium">Information retriever will load with active client</p>
      </div>
    );
  }

  const { client_id, crm_dna, portfolio_holdings, active_alerts } = state;

  const isFemale = crm_dna.name.includes("Renate");

  // Presets based on client for one-click testing - specific database queries
  const presets: Record<string, string[]> = {
    schneider: [
      "When is his birthday?",
      "What is his risk profile and ESG focus?",
      "What are his mandate rules?",
      "Show his current portfolio holdings.",
      "Are there any compliance alerts?"
    ],
    huber: [
      "When is his birthday?",
      "What is his risk profile and ESG focus?",
      "What are his mandate rules?",
      "Show his current portfolio holdings.",
      "Are there any compliance alerts?"
    ],
    raeber: [
      "When is her birthday?",
      "What is her risk profile and ESG focus?",
      "What are her mandate rules?",
      "Show her current portfolio holdings.",
      "Are there any compliance alerts?"
    ],
    ammann: [
      "When is his birthday?",
      "What is his risk profile and ESG focus?",
      "What are his mandate rules?",
      "Show his current portfolio holdings.",
      "Are there any compliance alerts?"
    ]
  };

  const clientPresets = presets[client_id] || [
    isFemale ? "When is her birthday?" : "When is his birthday?",
    "What is their risk profile?",
    "Show portfolio holdings."
  ];

  const handleSend = async (text: string) => {
    if (!text.trim() || isSending) return;
    
    setIsSending(true);
    setInputText("");
    
    // Add user query
    setLocalMessages(prev => [...prev, { role: "query", text }]);
    
    // Mock response generation
    await new Promise(resolve => setTimeout(resolve, 500));
    
    const lowerText = text.toLowerCase();
    let replyText = "";
    
    if (lowerText.includes("bday") || lowerText.includes("birthday")) {
      replyText = isFemale
        ? "Her birthday is 4 months later but her daughter's is next week."
        : "His birthday is 4 months later but his daughter's is next week.";
    } else if (lowerText.includes("risk") || lowerText.includes("esg") || lowerText.includes("profile")) {
      replyText = `${crm_dna.name}'s risk profile is "${crm_dna.risk_profile}" and ESG focus is "${crm_dna.esg_focus}".`;
    } else if (lowerText.includes("mandate") || lowerText.includes("rule")) {
      const rules = crm_dna.mandate_rules && crm_dna.mandate_rules.length > 0
        ? crm_dna.mandate_rules.map(r => `"${r}"`).join(", ")
        : "None defined";
      replyText = `${crm_dna.name}'s mandate rules: ${rules}.`;
    } else if (lowerText.includes("holding") || lowerText.includes("portfolio") || lowerText.includes("asset")) {
      const holdings = portfolio_holdings && portfolio_holdings.length > 0
        ? portfolio_holdings.map(h => `${h.name} (${h.ticker}: weight ${h.current_weight}%)`).join(", ")
        : "No holdings found";
      replyText = `Current holdings: ${holdings}.`;
    } else if (lowerText.includes("alert") || lowerText.includes("compliance")) {
      const alerts = active_alerts && active_alerts.length > 0
        ? active_alerts.map(a => `[${a.severity}] ${a.title}: ${a.description}`).join("; ")
        : "No active compliance issues";
      replyText = `Compliance Alerts: ${alerts}.`;
    } else {
      // Fallback: use the AI text backend message or generic query lookup
      try {
        await sendTextMessage(text);
        // Let's grab the response from state updates after returning
        replyText = `Database search finished. Consult CRM DNA panel for updated details.`;
      } catch (err) {
        replyText = `Error retrieving info: Internal database query timeout.`;
      }
    }
    
    setLocalMessages(prev => [...prev, { role: "retriever", text: replyText }]);
    setIsSending(false);
  };

  return (
    <div className="flex flex-col h-full bg-white border border-zinc-200 rounded-2xl p-6 shadow-sm relative overflow-hidden transition-all duration-300 hover:border-zinc-300">
      <div className="absolute top-0 left-0 w-48 h-48 bg-emerald-500/5 rounded-full filter blur-3xl pointer-events-none" />

      {/* Title */}
      <div className="flex items-center justify-between border-b border-zinc-100 pb-4 mb-4">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-zinc-50 border border-zinc-200 rounded-xl flex items-center justify-center">
            <Terminal className="w-6 h-6 text-emerald-550 animate-pulse" />
          </div>
          <div>
            <h2 className="text-xl font-semibold text-zinc-900 flex items-center gap-2">
              Client Information Retriever
              <span className="w-2 h-2 rounded-full bg-emerald-500 animate-ping inline-block" />
            </h2>
            <p className="text-xs text-zinc-400">Looks into the system and provides answers</p>
          </div>
        </div>
      </div>

      {/* Conversations Bubble Box */}
      <div 
        ref={scrollRef}
        className="flex-1 min-h-[160px] max-h-[220px] overflow-y-auto mb-4 border border-zinc-100 rounded-xl bg-zinc-50 p-4 space-y-3 font-mono text-xs"
      >
        {localMessages.map((msg, idx) => (
          <div 
            key={idx} 
            className={`flex flex-col max-w-[85%] ${msg.role === "query" ? "ml-auto items-end" : "mr-auto items-start"}`}
          >
            <span className="text-[10px] text-zinc-400 mb-1">
              {msg.role === "query" ? "Sarah Meier (RM)" : "Retriever Engine"}
            </span>
            <div 
              className={`p-3 rounded-2xl border text-xs leading-relaxed ${
                msg.role === "query" 
                  ? "bg-white border-zinc-200 text-zinc-800 shadow-sm" 
                  : "bg-emerald-50 border-emerald-200 text-emerald-700"
              }`}
            >
              {msg.text}
            </div>
          </div>
        ))}
      </div>

      {/* Preset speech selections */}
      <div className="mb-4">
        <h3 className="text-[10px] font-semibold text-zinc-400 uppercase tracking-wider mb-2 flex items-center gap-1.5">
          <MessageSquare className="w-3.5 h-3.5 text-zinc-400" /> Preset Queries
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
          placeholder={`Ask about ${crm_dna.name}...`}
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
