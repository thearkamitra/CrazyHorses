import React from "react";
import { ArrowRight, AlertTriangle, TrendingDown, CheckCircle, RefreshCw } from "lucide-react";
import { AgentWorkflowState } from "../hooks/useAudioRecorder";

interface PortfolioSwapProps {
  state: AgentWorkflowState | null;
}

export default function PortfolioSwap({ state }: PortfolioSwapProps) {
  if (!state || !state.portfolio_holdings || state.portfolio_holdings.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-full p-8 text-zinc-500 border border-dashed border-zinc-800 rounded-2xl bg-zinc-950/40">
        <RefreshCw className="w-12 h-12 mb-3 text-zinc-600 animate-spin" />
        <p className="text-sm font-medium">Select client to display portfolio holdings</p>
      </div>
    );
  }

  const { portfolio_holdings, proposed_swaps } = state;
  const conflictHolding = portfolio_holdings.find(h => h.is_conflict);
  const activeSwap = proposed_swaps && proposed_swaps.length > 0 ? proposed_swaps[0] : null;

  return (
    <div className="flex flex-col h-full bg-zinc-950/50 backdrop-blur-md border border-zinc-900 rounded-2xl p-6 shadow-xl relative overflow-hidden transition-all duration-300 hover:border-zinc-800">
      <div className="absolute top-0 left-0 w-48 h-48 bg-violet-500/5 rounded-full filter blur-3xl pointer-events-none" />

      <div className="flex items-center justify-between border-b border-zinc-900 pb-4 mb-5">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-zinc-900 border border-zinc-800 rounded-xl">
            <TrendingDown className="w-6 h-6 text-violet-400" />
          </div>
          <div>
            <h2 className="text-xl font-semibold text-zinc-100">Asset Allocation</h2>
            <p className="text-xs text-zinc-500">Target vs Current Holdings</p>
          </div>
        </div>
      </div>

      {/* Portfolio Holdings Table */}
      <div className="overflow-x-auto mb-6 border border-zinc-900 rounded-xl bg-zinc-900/10">
        <table className="min-w-full divide-y divide-zinc-900">
          <thead>
            <tr className="bg-zinc-900/35">
              <th className="px-4 py-3 text-left text-xs font-semibold text-zinc-500 uppercase tracking-wider">Asset</th>
              <th className="px-4 py-3 text-left text-xs font-semibold text-zinc-500 uppercase tracking-wider">Sector</th>
              <th className="px-4 py-3 text-right text-xs font-semibold text-zinc-500 uppercase tracking-wider">Current %</th>
              <th className="px-4 py-3 text-right text-xs font-semibold text-zinc-500 uppercase tracking-wider">Target %</th>
              <th className="px-4 py-3 text-right text-xs font-semibold text-zinc-500 uppercase tracking-wider">Drift</th>
              <th className="px-4 py-3 text-center text-xs font-semibold text-zinc-500 uppercase tracking-wider">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-zinc-900/60">
            {portfolio_holdings.map((holding) => {
              const absDrift = Math.abs(holding.drift);
              const driftViolated = absDrift >= 2.0;

              return (
                <tr 
                  key={holding.valor} 
                  className={`hover:bg-zinc-900/20 transition-colors ${
                    holding.is_conflict ? "bg-amber-950/5" : ""
                  }`}
                >
                  <td className="px-4 py-3.5 whitespace-nowrap">
                    <div className="flex flex-col">
                      <span className="text-sm font-semibold text-zinc-200">{holding.name}</span>
                      <span className="text-xs text-zinc-500">{holding.ticker} • Valor {holding.valor}</span>
                    </div>
                  </td>
                  <td className="px-4 py-3.5 whitespace-nowrap text-xs text-zinc-400">
                    {holding.sector}
                  </td>
                  <td className="px-4 py-3.5 whitespace-nowrap text-sm text-right font-medium text-zinc-300">
                    {holding.current_weight.toFixed(1)}%
                  </td>
                  <td className="px-4 py-3.5 whitespace-nowrap text-sm text-right font-medium text-zinc-500">
                    {holding.target_weight.toFixed(1)}%
                  </td>
                  <td className={`px-4 py-3.5 whitespace-nowrap text-sm text-right font-bold ${
                    holding.drift === 0 
                      ? "text-zinc-400" 
                      : holding.drift > 0 
                      ? "text-rose-400" 
                      : "text-amber-400"
                  }`}>
                    {holding.drift > 0 ? "+" : ""}{holding.drift.toFixed(1)}%
                  </td>
                  <td className="px-4 py-3.5 whitespace-nowrap text-center">
                    {holding.is_conflict ? (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-bold bg-amber-500/10 text-amber-400 border border-amber-500/20 animate-pulse">
                        <AlertTriangle className="w-3 h-3" /> CONFLICT
                      </span>
                    ) : driftViolated ? (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-semibold bg-rose-500/10 text-rose-400 border border-rose-500/20">
                        DRIFTED
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                        <CheckCircle className="w-3 h-3" /> OK
                      </span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Proposed Asset Swap Card */}
      {activeSwap && (
        <div className="border border-emerald-500/20 bg-emerald-500/[0.02] p-5 rounded-2xl relative overflow-hidden transition-all duration-300 hover:bg-emerald-500/[0.04]">
          <div className="absolute top-0 right-0 w-24 h-24 bg-emerald-500/10 rounded-full filter blur-2xl pointer-events-none" />
          
          <h3 className="text-sm font-semibold text-emerald-400 uppercase tracking-wider mb-4 flex items-center gap-2">
            <RefreshCw className="w-4 h-4 text-emerald-500 animate-spin-slow" /> Proposed Compliant Swap
          </h3>

          <div className="flex items-center justify-between gap-4 mb-4">
            {/* Conflict Asset details */}
            <div className="flex-1 p-3.5 bg-zinc-900/50 border border-zinc-900 rounded-xl">
              <div className="text-[10px] text-zinc-500 font-bold uppercase tracking-wider mb-1">Sell Conflict Asset</div>
              <div className="text-sm font-bold text-zinc-200">
                {conflictHolding ? conflictHolding.name : activeSwap.conflict_stock}
              </div>
              <div className="text-xs text-zinc-500 mt-0.5">
                {conflictHolding ? conflictHolding.ticker : activeSwap.conflict_stock} • Current {conflictHolding?.current_weight}%
              </div>
            </div>

            {/* Swap direction arrow */}
            <div className="shrink-0 bg-emerald-500/10 p-2.5 rounded-full border border-emerald-500/20 shadow-lg">
              <ArrowRight className="w-5 h-5 text-emerald-400" />
            </div>

            {/* Replacement Asset details */}
            <div className="flex-1 p-3.5 bg-emerald-950/10 border border-emerald-500/20 rounded-xl">
              <div className="text-[10px] text-emerald-400 font-bold uppercase tracking-wider mb-1">Reinvest Compliant</div>
              <div className="text-sm font-bold text-zinc-100">
                {activeSwap.replacement_name}
              </div>
              <div className="text-xs text-emerald-400/70 mt-0.5">
                {activeSwap.recommended_replacement} • Target {conflictHolding?.target_weight}%
              </div>
            </div>
          </div>

          <div className="p-3 bg-zinc-900/40 border border-zinc-900 rounded-xl text-xs leading-relaxed text-zinc-400">
            <span className="font-semibold text-emerald-400 mr-1">Compliance Rationale:</span>
            {activeSwap.reason}
          </div>
        </div>
      )}
    </div>
  );
}
