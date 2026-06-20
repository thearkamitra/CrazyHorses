import React from "react";
import { User, ShieldAlert, Award, FileText } from "lucide-react";
import { AgentWorkflowState } from "../hooks/useAudioRecorder";

interface ClientDNAProps {
  state: AgentWorkflowState | null;
}

export default function ClientDNA({ state }: ClientDNAProps) {
  if (!state || !state.crm_dna || !state.crm_dna.name) {
    return (
      <div className="flex flex-col items-center justify-center h-full p-8 text-zinc-500 border border-dashed border-zinc-800 rounded-2xl bg-zinc-950/40">
        <User className="w-12 h-12 mb-3 text-zinc-600 animate-pulse" />
        <p className="text-sm font-medium">Select a client to load DNA profile</p>
      </div>
    );
  }

  const { crm_dna } = state;

  // Safe checks and fallbacks for ESG focus
  const rawEsgFocus = (crm_dna as any).esg_focus || 
    ((crm_dna as any).restricted_esg && (crm_dna as any).restricted_esg.length > 0 
      ? (crm_dna as any).restricted_esg.join(", ") 
      : "Standard");

  const esgFocusStr = typeof rawEsgFocus === "string" ? rawEsgFocus : "Standard";
  const isHighEsg = esgFocusStr.toLowerCase().includes("high") || esgFocusStr.toLowerCase().includes("coal") || esgFocusStr.toLowerCase().includes("deforestation");
  const isMediumEsg = esgFocusStr.toLowerCase().includes("medium") || esgFocusStr.toLowerCase().includes("weapons") || esgFocusStr.toLowerCase().includes("tobacco");

  // Dynamically compile display rules if mandate_rules is not sent by backend
  const displayRules: string[] = [];
  if ((crm_dna as any).mandate_rules && Array.isArray((crm_dna as any).mandate_rules)) {
    displayRules.push(...(crm_dna as any).mandate_rules);
  }

  if (displayRules.length === 0) {
    if ((crm_dna as any).restricted_sectors && Array.isArray((crm_dna as any).restricted_sectors) && (crm_dna as any).restricted_sectors.length > 0) {
      displayRules.push(`Sector Exclusions: ${(crm_dna as any).restricted_sectors.join(", ")}`);
    }
    if ((crm_dna as any).restricted_regions && Array.isArray((crm_dna as any).restricted_regions) && (crm_dna as any).restricted_regions.length > 0) {
      displayRules.push(`Region Exclusions: ${(crm_dna as any).restricted_regions.join(", ")}`);
    }
    if ((crm_dna as any).restricted_esg && Array.isArray((crm_dna as any).restricted_esg) && (crm_dna as any).restricted_esg.length > 0) {
      displayRules.push(`ESG Exclusions: ${(crm_dna as any).restricted_esg.join(", ")}`);
    }
  }

  if (displayRules.length === 0) {
    displayRules.push("No explicit sector or ESG exclusions applied.");
  }

  return (
    <div className="flex flex-col h-full bg-zinc-950/50 backdrop-blur-md border border-zinc-900 rounded-2xl p-6 shadow-xl relative overflow-hidden transition-all duration-300 hover:border-zinc-800">
      {/* Background radial highlight */}
      <div className="absolute top-0 right-0 w-48 h-48 bg-emerald-500/5 rounded-full filter blur-3xl pointer-events-none" />

      <div className="flex items-center justify-between border-b border-zinc-900 pb-4 mb-5">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-zinc-900 border border-zinc-800 rounded-xl">
            <User className="w-6 h-6 text-emerald-400" />
          </div>
          <div>
            <h2 className="text-xl font-semibold text-zinc-100">{crm_dna.name}</h2>
            <p className="text-xs text-zinc-500">Active Mandate Audit</p>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4 mb-6">
        <div className="p-4 bg-zinc-900/40 border border-zinc-900/60 rounded-xl">
          <div className="flex items-center gap-2 text-zinc-400 text-xs mb-1.5 font-medium">
            <Award className="w-4 h-4 text-emerald-500" /> Risk Profile
          </div>
          <span className="text-sm font-semibold text-zinc-200">{crm_dna.risk_profile || "Balanced"}</span>
        </div>
        <div className="p-4 bg-zinc-900/40 border border-zinc-900/60 rounded-xl">
          <div className="flex items-center gap-2 text-zinc-400 text-xs mb-1.5 font-medium">
            <ShieldAlert className="w-4 h-4 text-emerald-500" /> ESG Focus
          </div>
          <span
            className={`text-sm font-semibold px-2 py-0.5 rounded text-xs inline-block capitalize ${
              isHighEsg
                ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/20"
                : isMediumEsg
                ? "bg-sky-500/10 text-sky-400 border border-sky-500/20"
                : "bg-zinc-800 text-zinc-400"
            }`}
          >
            {esgFocusStr}
          </span>
        </div>
      </div>

      <div className="mb-6 flex-1 overflow-y-auto">
        <h3 className="text-xs font-semibold text-zinc-500 uppercase tracking-wider mb-2.5 flex items-center gap-1.5">
          <FileText className="w-3.5 h-3.5" /> Client Biography & Background
        </h3>
        <p className="text-sm leading-relaxed text-zinc-400 bg-zinc-900/20 border border-zinc-900 p-4 rounded-xl italic">
          "{crm_dna.background}"
        </p>
      </div>

      <div>
        <h3 className="text-xs font-semibold text-zinc-500 uppercase tracking-wider mb-3">
          Compliance Mandates & Exclusions
        </h3>
        <ul className="space-y-2">
          {displayRules.map((rule, idx) => (
            <li
              key={idx}
              className="flex items-start gap-2.5 text-xs text-zinc-400 bg-zinc-900/30 p-2.5 border border-zinc-900 rounded-lg hover:border-zinc-800 transition-colors"
            >
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 mt-1.5 shrink-0" />
              <span>{rule}</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
