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
      <div className="flex flex-col items-center justify-center h-full p-8 text-zinc-400 border border-dashed border-zinc-200 rounded-2xl bg-white shadow-sm">
        <FileSpreadsheet className="w-12 h-12 mb-3 text-zinc-300 animate-pulse" />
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
    <div className="flex flex-col h-full bg-white border border-zinc-200 rounded-2xl p-6 shadow-sm relative overflow-hidden transition-all duration-300 hover:border-zinc-300">
      <div className="absolute top-0 right-0 w-48 h-48 bg-teal-500/5 rounded-full filter blur-3xl pointer-events-none" />

      <div className="flex items-center justify-between border-b border-zinc-100 pb-4 mb-5">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-zinc-50 border border-zinc-200 rounded-xl">
            <FileSpreadsheet className="w-6 h-6 text-teal-600" />
          </div>
          <div>
            <h2 className="text-xl font-semibold text-zinc-900">Advisory Narrative Composer</h2>
            <p className="text-xs text-zinc-400">Personalized Client Communication Pitch</p>
          </div>
        </div>
      </div>

      <div className="flex flex-col flex-1">
        {/* Analytical & Precise Card */}
        <div className="flex flex-col border border-zinc-200 bg-zinc-50 p-5 rounded-2xl relative transition-all duration-200 hover:border-zinc-300 shadow-sm flex-1">
          <div className="flex items-center justify-between mb-4 border-b border-zinc-100 pb-3">
            <div className="flex items-center gap-2">
              <span className="w-2.5 h-2.5 rounded-full bg-sky-400" />
              <h3 className="text-sm font-bold text-zinc-800">Analytical & Precise</h3>
            </div>
            {analyticalText && (
              <button
                onClick={() => handleCopy(analyticalText, "analytical")}
                className="flex items-center gap-1.5 px-2.5 py-1 rounded bg-white border border-zinc-200 text-[10px] font-semibold text-zinc-650 hover:text-zinc-900 hover:border-zinc-350 transition-colors cursor-pointer shadow-sm"
              >
                {copiedType === "analytical" ? (
                  <>
                    <Check className="w-3.5 h-3.5 text-emerald-600" />
                    <span className="text-emerald-600">Copied</span>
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
          <div className="flex-1 text-sm leading-relaxed text-zinc-700 overflow-y-auto max-h-[520px] pr-1 font-mono text-xs">
            {analyticalText ? (
              analyticalText
            ) : (
              <span className="text-zinc-400 italic">No narrative copy available.</span>
            )}
          </div>
          <div className="mt-4 flex items-center gap-1.5 text-[10px] text-zinc-500">
            <Info className="w-3.5 h-3.5 text-sky-500" />
            <span>Tone: Numerical, compliant, focusing on metrics and statistics.</span>
          </div>
        </div>
      </div>
    </div>
  );
}
