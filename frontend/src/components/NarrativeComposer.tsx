import React, { useState } from "react";
import { FileSpreadsheet, Copy, Check, Info } from "lucide-react";
import { AgentWorkflowState } from "../hooks/useAudioRecorder";

interface NarrativeComposerProps {
  state: AgentWorkflowState | null;
}

export default function NarrativeComposer({ state }: NarrativeComposerProps) {
  const [copiedType, setCopiedType] = useState<string | null>(null);

  if (!state || !state.generated_narratives || Object.keys(state.generated_narratives).length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-full p-8 text-zinc-500 border border-dashed border-zinc-800 rounded-2xl bg-zinc-950/40">
        <FileSpreadsheet className="w-12 h-12 mb-3 text-zinc-600 animate-pulse" />
        <p className="text-sm font-medium">Narratives will appear when active swap is evaluated</p>
      </div>
    );
  }

  const { generated_narratives } = state;
  const analyticalText = generated_narratives.analytical || "";
  const inspiringText = generated_narratives.inspiring || "";

  const handleCopy = (text: string, type: string) => {
    navigator.clipboard.writeText(text);
    setCopiedType(type);
    setTimeout(() => {
      setCopiedType(null);
    }, 2000);
  };

  return (
    <div className="flex flex-col h-full bg-zinc-950/50 backdrop-blur-md border border-zinc-900 rounded-2xl p-6 shadow-xl relative overflow-hidden transition-all duration-300 hover:border-zinc-800">
      <div className="absolute top-0 right-0 w-48 h-48 bg-teal-500/5 rounded-full filter blur-3xl pointer-events-none" />

      <div className="flex items-center justify-between border-b border-zinc-900 pb-4 mb-5">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-zinc-900 border border-zinc-800 rounded-xl">
            <FileSpreadsheet className="w-6 h-6 text-teal-400" />
          </div>
          <div>
            <h2 className="text-xl font-semibold text-zinc-100">Advisory Narrative Composer</h2>
            <p className="text-xs text-zinc-500">Personalized Client Communication Pitch</p>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 flex-1">
        {/* Analytical & Precise Card */}
        <div className="flex flex-col border border-zinc-900 bg-zinc-900/10 p-5 rounded-2xl relative transition-all duration-200 hover:border-zinc-800">
          <div className="flex items-center justify-between mb-4 border-b border-zinc-900 pb-3">
            <div className="flex items-center gap-2">
              <span className="w-2.5 h-2.5 rounded-full bg-sky-400" />
              <h3 className="text-sm font-bold text-zinc-200">Analytical & Precise</h3>
            </div>
            {analyticalText && (
              <button
                onClick={() => handleCopy(analyticalText, "analytical")}
                className="flex items-center gap-1.5 px-2.5 py-1 rounded bg-zinc-900 border border-zinc-800 text-[10px] font-semibold text-zinc-400 hover:text-zinc-200 hover:border-zinc-700 transition-colors cursor-pointer"
              >
                {copiedType === "analytical" ? (
                  <>
                    <Check className="w-3.5 h-3.5 text-emerald-400" />
                    <span className="text-emerald-400">Copied</span>
                  </>
                ) : (
                  <>
                    <Copy className="w-3.5 h-3.5" />
                    <span>Copy Draft</span>
                  </>
                )}
              </button>
            )}
          </div>
          <div className="flex-1 text-sm leading-relaxed text-zinc-400 overflow-y-auto max-h-[520px] pr-1 font-mono text-xs">
            {analyticalText ? (
              analyticalText
            ) : (
              <span className="text-zinc-600 italic">No narrative copy available.</span>
            )}
          </div>
          <div className="mt-4 flex items-center gap-1.5 text-[10px] text-zinc-500">
            <Info className="w-3.5 h-3.5 text-sky-400" />
            <span>Tone: Numerical, compliant, focusing on metrics and statistics.</span>
          </div>
        </div>

        {/* Purpose-led & Inspiring Card */}
        <div className="flex flex-col border border-emerald-950/20 bg-emerald-950/[0.02] p-5 rounded-2xl relative transition-all duration-200 hover:border-emerald-500/20">
          <div className="flex items-center justify-between mb-4 border-b border-zinc-900 pb-3">
            <div className="flex items-center gap-2">
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-400" />
              <h3 className="text-sm font-bold text-zinc-200">Purpose-led & Inspiring</h3>
            </div>
            {inspiringText && (
              <button
                onClick={() => handleCopy(inspiringText, "inspiring")}
                className="flex items-center gap-1.5 px-2.5 py-1 rounded bg-emerald-950/20 border border-emerald-500/20 text-[10px] font-semibold text-emerald-400 hover:text-emerald-300 hover:border-emerald-500/40 transition-colors cursor-pointer"
              >
                {copiedType === "inspiring" ? (
                  <>
                    <Check className="w-3.5 h-3.5 text-emerald-400" />
                    <span className="text-emerald-400">Copied</span>
                  </>
                ) : (
                  <>
                    <Copy className="w-3.5 h-3.5" />
                    <span>Copy Draft</span>
                  </>
                )}
              </button>
            )}
          </div>
          <div className="flex-1 text-sm leading-relaxed text-zinc-400 overflow-y-auto max-h-[520px] pr-1 italic">
            {inspiringText ? (
              inspiringText
            ) : (
              <span className="text-zinc-600 italic">No narrative copy available.</span>
            )}
          </div>
          <div className="mt-4 flex items-center gap-1.5 text-[10px] text-zinc-500">
            <Info className="w-3.5 h-3.5 text-emerald-400" />
            <span>Tone: Value-centric, focusing on ESG impact and future legacy.</span>
          </div>
        </div>
      </div>
    </div>
  );
}
