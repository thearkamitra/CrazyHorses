import React, { useState } from "react";
import { User, ShieldAlert, Award, FileText, Sparkles, Check, RefreshCw } from "lucide-react";
import { AgentWorkflowState } from "../hooks/useAudioRecorder";

interface SuggestionPayload {
  [key: string]: unknown;
}

type ClientDnaShape = AgentWorkflowState["crm_dna"] & {
  restricted_esg?: string[];
  restricted_sectors?: string[];
  restricted_regions?: string[];
};

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface ClientDNAProps {
  state: AgentWorkflowState | null;
  onRefresh?: (refresh?: boolean) => Promise<void>;
}

export default function ClientDNA({ state, onRefresh }: ClientDNAProps) {
  const [notesText, setNotesText] = useState("");
  const [suggestion, setSuggestion] = useState<SuggestionPayload | null>(null);
  const [loading, setLoading] = useState(false);
  const [applied, setApplied] = useState(false);

  if (!state || !state.crm_dna || !state.crm_dna.name) {
    return (
      <div className="flex flex-col items-center justify-center h-full p-8 text-zinc-400 border border-dashed border-zinc-200 rounded-2xl bg-white shadow-sm">
        <User className="w-12 h-12 mb-3 text-zinc-300 animate-pulse" />
        <p className="text-sm font-medium">Select a client to load DNA profile</p>
      </div>
    );
  }

  const { client_id, crm_dna } = state;
  const crmDnaData = crm_dna as ClientDnaShape;

  // Safe checks and fallbacks for ESG focus
  const rawEsgFocus = crmDnaData.esg_focus ||
    (crmDnaData.restricted_esg && crmDnaData.restricted_esg.length > 0
      ? crmDnaData.restricted_esg.join(", ")
      : "Standard");

  const esgFocusStr = typeof rawEsgFocus === "string" ? rawEsgFocus : "Standard";
  const isHighEsg = esgFocusStr.toLowerCase().includes("high") || esgFocusStr.toLowerCase().includes("coal") || esgFocusStr.toLowerCase().includes("deforestation");
  const isMediumEsg = esgFocusStr.toLowerCase().includes("medium") || esgFocusStr.toLowerCase().includes("weapons") || esgFocusStr.toLowerCase().includes("tobacco");

  // Dynamically compile display rules
  const displayRules: string[] = [];
  if (Array.isArray(crmDnaData.mandate_rules)) {
    displayRules.push(...crmDnaData.mandate_rules);
  }

  if (displayRules.length === 0) {
    if (crmDnaData.restricted_sectors && crmDnaData.restricted_sectors.length > 0) {
      displayRules.push(`Sector Exclusions: ${crmDnaData.restricted_sectors.join(", ")}`);
    }
    if (crmDnaData.restricted_regions && crmDnaData.restricted_regions.length > 0) {
      displayRules.push(`Region Exclusions: ${crmDnaData.restricted_regions.join(", ")}`);
    }
    if (crmDnaData.restricted_esg && crmDnaData.restricted_esg.length > 0) {
      displayRules.push(`ESG Exclusions: ${crmDnaData.restricted_esg.join(", ")}`);
    }
  }

  if (displayRules.length === 0) {
    displayRules.push("No explicit sector or ESG exclusions applied.");
  }

  // Handle requesting a suggest DNA patch
  const handleSuggest = async () => {
    if (!notesText.trim() || loading) return;
    setLoading(true);
    setSuggestion(null);
    setApplied(false);
    try {
      const res = await fetch(`${API_BASE_URL}/api/profile/suggest?client_id=${client_id}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ summary: notesText }),
      });
      if (res.ok) {
        const data = await res.json();
        setSuggestion(data);
      }
    } catch (err) {
      console.error("Suggest DNA failed:", err);
    } finally {
      setLoading(false);
    }
  };

  // Handle applying suggest DNA patch
  const handleApply = async () => {
    if (!suggestion || loading) return;
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE_URL}/api/profile/apply?client_id=${client_id}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ patch: suggestion }),
      });
      if (res.ok) {
        setApplied(true);
        setSuggestion(null);
        setNotesText("");
        if (onRefresh) {
          await onRefresh(true); // force recalculation with new DNA
        }
      }
    } catch (err) {
      console.error("Apply DNA failed:", err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-full bg-white border border-zinc-200 rounded-2xl p-6 shadow-sm relative overflow-hidden transition-all duration-300 hover:border-zinc-300">
      <div className="absolute top-0 right-0 w-48 h-48 bg-emerald-500/5 rounded-full filter blur-3xl pointer-events-none" />

      {/* Header */}
      <div className="flex items-center justify-between border-b border-zinc-100 pb-4 mb-4">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-zinc-50 border border-zinc-200 rounded-xl">
            <User className="w-6 h-6 text-emerald-500" />
          </div>
          <div>
            <h2 className="text-xl font-semibold text-zinc-900">{crm_dna.name}</h2>
            <p className="text-xs text-zinc-400">Active Mandate Audit</p>
          </div>
        </div>
      </div>

      {/* Grid: Mandate Info */}
      <div className="grid grid-cols-2 gap-4 mb-4 shrink-0">
        <div className="p-3.5 bg-zinc-50 border border-zinc-100 rounded-xl shadow-sm">
          <div className="flex items-center gap-2 text-zinc-450 text-[10px] mb-1 font-medium uppercase tracking-wider">
            <Award className="w-3.5 h-3.5 text-emerald-500" /> Risk Profile
          </div>
          <span className="text-sm font-semibold text-zinc-800">{crm_dna.risk_profile || "Balanced"}</span>
        </div>
        <div className="p-3.5 bg-zinc-50 border border-zinc-100 rounded-xl shadow-sm">
          <div className="flex items-center gap-2 text-zinc-450 text-[10px] mb-1 font-medium uppercase tracking-wider">
            <ShieldAlert className="w-3.5 h-3.5 text-emerald-500" /> ESG Focus
          </div>
          <span
            className={`text-xs font-semibold px-2 py-0.5 rounded inline-block capitalize ${
              isHighEsg
                ? "bg-emerald-50 text-emerald-600 border border-emerald-200"
                : isMediumEsg
                ? "bg-sky-50 text-sky-650 border border-sky-200"
                : "bg-zinc-100 text-zinc-600 border border-zinc-200 shadow-sm"
            }`}
          >
            {esgFocusStr}
          </span>
        </div>
      </div>

      {/* Grid Content scrollable */}
      <div className="flex-1 overflow-y-auto space-y-4 max-h-[160px] mb-4 pr-1">
        <div>
          <h3 className="text-[10px] font-semibold text-zinc-400 uppercase tracking-wider mb-1.5 flex items-center gap-1.5">
            <FileText className="w-3.5 h-3.5" /> Client Biography & Background
          </h3>
          <p className="text-xs leading-relaxed text-zinc-650 bg-zinc-50 border border-zinc-100 p-3 rounded-xl italic">
            &quot;{crm_dna.background}&quot;
          </p>
        </div>

        <div>
          <h3 className="text-[10px] font-semibold text-zinc-400 uppercase tracking-wider mb-1.5">
            Compliance Mandates & Exclusions
          </h3>
          <ul className="space-y-1.5">
            {displayRules.map((rule, idx) => (
              <li
                key={idx}
                className="flex items-start gap-2.5 text-xs text-zinc-650 bg-zinc-50 p-2 border border-zinc-100 rounded-lg"
              >
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 mt-1.5 shrink-0" />
                <span>{rule}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* Transcription Ingestion Panel */}
      <div className="border-t border-zinc-100 pt-4 mt-auto">
        <h3 className="text-[10px] font-semibold text-zinc-400 uppercase tracking-wider mb-2 flex items-center gap-1.5">
          <Sparkles className="w-3.5 h-3.5 text-emerald-500 animate-pulse" /> Edit Client Notes / Transcriptions
        </h3>
        
        {suggestion ? (
          <div className="p-3 bg-zinc-50 border border-emerald-200 rounded-xl space-y-2 mb-2 font-mono text-[10px] shadow-sm">
            <div className="text-zinc-400 font-bold uppercase tracking-wider mb-1">Review Suggested DNA Changes</div>
            <div className="text-zinc-700 max-h-[80px] overflow-y-auto whitespace-pre-wrap">
              {JSON.stringify(suggestion, null, 2)}
            </div>
            <div className="flex gap-2">
              <button
                onClick={handleApply}
                disabled={loading}
                className="flex-1 py-1.5 rounded bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-xs cursor-pointer flex items-center justify-center gap-1"
              >
                {loading ? <RefreshCw className="w-3 h-3 animate-spin" /> : <Check className="w-3.5 h-3.5" />}
                Apply Changes
              </button>
              <button
                onClick={() => setSuggestion(null)}
                className="px-2 py-1.5 rounded bg-white hover:bg-zinc-100 border border-zinc-200 text-zinc-600 hover:text-zinc-800 text-xs cursor-pointer shadow-sm"
              >
                Cancel
              </button>
            </div>
          </div>
        ) : (
          <div className="flex items-center gap-2">
            <input
              type="text"
              value={notesText}
              onChange={(e) => setNotesText(e.target.value)}
              placeholder="e.g. Client requested a strict controversial weapons exclusion."
              className="flex-1 bg-zinc-50 border border-zinc-200 hover:border-zinc-300 focus:border-zinc-300 rounded-xl px-3 py-2.5 text-xs text-zinc-900 placeholder-zinc-400 outline-none shadow-inner"
            />
            <button
              onClick={handleSuggest}
              disabled={!notesText.trim() || loading}
              className="px-3 py-2.5 rounded-xl bg-white hover:bg-zinc-50 border border-zinc-200 text-xs font-semibold text-zinc-700 hover:text-zinc-900 transition-all cursor-pointer disabled:opacity-50 shadow-sm"
            >
              {loading ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : "Suggest Update"}
            </button>
          </div>
        )}
        {applied && (
          <div className="text-[10px] text-emerald-600 mt-1.5 flex items-center gap-1.5">
            <Check className="w-3.5 h-3.5" /> DNA profiles re-calculated and saved!
          </div>
        )}
      </div>
    </div>
  );
}
