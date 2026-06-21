import React, { useState } from "react";
import { ArrowRight, AlertTriangle, TrendingDown, CheckCircle, RefreshCw } from "lucide-react";
import { AgentWorkflowState } from "../hooks/useAudioRecorder";

interface PortfolioSwapProps {
  state: AgentWorkflowState | null;
}

export default function PortfolioSwap({ state }: PortfolioSwapProps) {
  const [showAllHoldings, setShowAllHoldings] = useState(false);

  if (!state || !state.portfolio_holdings || state.portfolio_holdings.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-full p-8 text-zinc-400 border border-dashed border-zinc-200 rounded-2xl bg-white shadow-sm">
        <RefreshCw className="w-12 h-12 mb-3 text-zinc-300 animate-spin" />
        <p className="text-sm font-medium">Select client to display portfolio holdings</p>
      </div>
    );
  }

  const { portfolio_holdings, proposed_swaps } = state;
  const conflictHolding = portfolio_holdings.find(h => h.is_conflict);
  const activeSwap = proposed_swaps && proposed_swaps.length > 0 ? proposed_swaps[0] : null;

  return (
    <div className="flex flex-col h-full bg-white border border-zinc-200 rounded-2xl p-6 shadow-sm relative overflow-hidden transition-all duration-300 hover:border-zinc-300">
      <div className="absolute top-0 left-0 w-48 h-48 bg-violet-500/5 rounded-full filter blur-3xl pointer-events-none" />

      <div className="flex items-center justify-between border-b border-zinc-100 pb-4 mb-5">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-zinc-50 border border-zinc-200 rounded-xl">
            <TrendingDown className="w-6 h-6 text-violet-500" />
          </div>
          <div>
            <h2 className="text-xl font-semibold text-zinc-900">Asset Allocation</h2>
            <p className="text-xs text-zinc-400">Target vs Current Holdings</p>
          </div>
        </div>
      </div>

      {/* Portfolio Holdings Table */}
      <div className="overflow-x-auto mb-6 border border-zinc-100 rounded-xl bg-zinc-50">
        <table className="min-w-full divide-y divide-zinc-200">
          <thead>
            <tr className="bg-zinc-100/50">
              <th className="px-4 py-3 text-left text-xs font-semibold text-zinc-500 uppercase tracking-wider">Asset</th>
              <th className="px-4 py-3 text-left text-xs font-semibold text-zinc-500 uppercase tracking-wider">Sector</th>
              <th className="px-4 py-3 text-right text-xs font-semibold text-zinc-500 uppercase tracking-wider">Current %</th>
              <th className="px-4 py-3 text-right text-xs font-semibold text-zinc-500 uppercase tracking-wider">Target %</th>
              <th className="px-4 py-3 text-right text-xs font-semibold text-zinc-500 uppercase tracking-wider">Drift</th>
              <th className="px-4 py-3 text-center text-xs font-semibold text-zinc-500 uppercase tracking-wider">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-zinc-100">
            {portfolio_holdings.slice(0, showAllHoldings ? undefined : 5).map((holding) => {
              const absDrift = Math.abs(holding.drift);
              const driftViolated = absDrift >= 2.0;

              return (
                <tr 
                  key={holding.valor} 
                  className={`hover:bg-zinc-100/50 transition-colors ${
                    holding.is_conflict ? "bg-amber-50/40" : ""
                  }`}
                >
                  <td className="px-4 py-3.5 whitespace-nowrap">
                    <div className="flex flex-col">
                      <span className="text-sm font-semibold text-zinc-800">{holding.name}</span>
                      <span className="text-xs text-zinc-400">{holding.ticker} • Valor {holding.valor}</span>
                    </div>
                  </td>
                  <td className="px-4 py-3.5 whitespace-nowrap text-xs text-zinc-650">
                    {holding.sector}
                  </td>
                  <td className="px-4 py-3.5 whitespace-nowrap text-sm text-right font-medium text-zinc-700">
                    {holding.current_weight.toFixed(1)}%
                  </td>
                  <td className="px-4 py-3.5 whitespace-nowrap text-sm text-right font-medium text-zinc-400">
                    {holding.target_weight.toFixed(1)}%
                  </td>
                  <td className={`px-4 py-3.5 whitespace-nowrap text-sm text-right font-bold ${
                    holding.drift === 0 
                      ? "text-zinc-400" 
                      : holding.drift > 0 
                      ? "text-six-red" 
                      : "text-amber-600"
                  }`}>
                    {holding.drift > 0 ? "+" : ""}{holding.drift.toFixed(1)}%
                  </td>
                  <td className="px-4 py-3.5 whitespace-nowrap text-center">
                    {holding.is_conflict ? (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-bold bg-amber-50 text-amber-600 border border-amber-200 animate-pulse">
                        <AlertTriangle className="w-3 h-3" /> CONFLICT
                      </span>
                    ) : driftViolated ? (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-semibold bg-six-red/10 text-six-red border border-six-red/20">
                        DRIFTED
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-semibold bg-emerald-50 text-emerald-600 border border-emerald-200">
                        <CheckCircle className="w-3 h-3 text-emerald-600" /> OK
                      </span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {portfolio_holdings.length > 5 && (
        <button
          onClick={() => setShowAllHoldings(!showAllHoldings)}
          className="mb-6 text-xs font-semibold text-zinc-500 hover:text-zinc-800 flex items-center justify-center gap-1 w-full py-1.5 border border-dashed border-zinc-200 rounded-xl bg-zinc-50/50 hover:bg-zinc-50 transition-all cursor-pointer"
        >
          {showAllHoldings ? "Show Less" : `Show All (${portfolio_holdings.length})`}
        </button>
      )}

      {/* Proposed Asset Swap Card */}
      {activeSwap && (
        <div className="border border-emerald-200 bg-emerald-50/20 p-5 rounded-2xl relative overflow-hidden transition-all duration-300 hover:bg-emerald-550/10 shadow-sm">
          <div className="absolute top-0 right-0 w-24 h-24 bg-emerald-500/5 rounded-full filter blur-2xl pointer-events-none" />
          
          <h3 className="text-sm font-semibold text-emerald-600 uppercase tracking-wider mb-4 flex items-center gap-2">
            <RefreshCw className="w-4 h-4 text-emerald-500 animate-spin-slow" /> Proposed Compliant Swap
          </h3>

          <div className="flex items-center justify-between gap-4 mb-4">
            {/* Conflict Asset details */}
            <div className="flex-1 p-3.5 bg-white border border-zinc-200 rounded-xl shadow-sm">
              <div className="text-[10px] text-zinc-400 font-bold uppercase tracking-wider mb-1">Sell Conflict Asset</div>
              <div className="text-sm font-bold text-zinc-800">
                {conflictHolding ? conflictHolding.name : activeSwap.conflict_stock}
              </div>
              <div className="text-xs text-zinc-450 mt-0.5">
                {conflictHolding ? conflictHolding.ticker : activeSwap.conflict_stock} • Current {conflictHolding?.current_weight}%
              </div>
            </div>

            {/* Swap direction arrow */}
            <div className="shrink-0 bg-emerald-50 p-2.5 rounded-full border border-emerald-250 shadow-sm">
              <ArrowRight className="w-5 h-5 text-emerald-600" />
            </div>

            {/* Replacement Asset details */}
            <div className="flex-1 p-3.5 bg-emerald-50/50 border border-emerald-200 rounded-xl shadow-sm">
              <div className="text-[10px] text-emerald-605 font-bold uppercase tracking-wider mb-1">Reinvest Compliant</div>
              <div className="text-sm font-bold text-zinc-800">
                {activeSwap.replacement_name}
              </div>
              <div className="text-xs text-emerald-605/70 mt-0.5">
                {activeSwap.recommended_replacement} • Target {conflictHolding?.target_weight}%
              </div>
            </div>
          </div>

          <div className="p-3 bg-white border border-zinc-100 rounded-xl text-xs leading-relaxed text-zinc-650 shadow-inner">
            <span className="font-semibold text-emerald-600 mr-1">Compliance Rationale:</span>
            {activeSwap.reason}
          </div>
        </div>
      )}
    </div>
  );
}
