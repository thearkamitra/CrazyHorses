import React, { useState } from "react";
import { 
  Calendar, User, DollarSign, Award, Shield, Newspaper, TrendingUp, CheckCircle,
  FileText, Sparkles, ClipboardList, Info
} from "lucide-react";
import { AgentWorkflowState } from "../hooks/useAudioRecorder";
import NarrativeComposer from "./NarrativeComposer";
import ChatTerminal from "./ChatTerminal";

interface ClientSummary {
  client_id: string;
  name: string;
  risk_profile: string;
  esg_focus: string;
  background: string;
}

interface NewsItem {
  id: string;
  title: string;
  source?: string;
  affected_assets?: string;
  sentiment_score?: number;
}

interface PreparationTabProps {
  clients: ClientSummary[];
  activeClientId: string;
  setActiveClientId: (id: string) => void;
  agentState: AgentWorkflowState | null;
  newsItems: NewsItem[];
  sendTextMessage: (msg: string) => Promise<void>;
  resetState: () => Promise<void>;
}

// Client enrichment dictionary
const CLIENT_METADATA: Record<string, {
  nextAppointment: string;
  age: number;
  income: string;
  riskAppetite: string;
  summary: string;
  cioRecommendations: Array<{
    asset: string;
    ticker: string;
    rating: string;
    reason: string;
  }>;
}> = {
  huber: {
    nextAppointment: "2026-06-25",
    age: 45,
    income: "CHF 850,000",
    riskAppetite: "High / Growth",
    summary: "Active entrepreneur seeking strong sustainability-aligned growth. Averages CHF 850k annual income with a focus on forestry and green energy sectors.",
    cioRecommendations: [
      {
        asset: "Global Reforestation Fund",
        ticker: "GRF",
        rating: "BUY",
        reason: "Diversified portfolio of sustainable timberlands. AA ESG rated, zero fossil-fuel exposure."
      },
      {
        asset: "Swiss Clean Energy Fund",
        ticker: "SCEF",
        rating: "BUY",
        reason: "Invests in domestic hydroelectric and solar plants. Fits high ESG mandate."
      }
    ]
  },
  schneider: {
    nextAppointment: "2026-06-28",
    age: 62,
    income: "CHF 450,000",
    riskAppetite: "Moderate / Balanced",
    summary: "Retired pharmaceutical executive. Highly analytical communication style. Values capital preservation, strict sector governance, and solid dividends.",
    cioRecommendations: [
      {
        asset: "Swiss Biotech Fund",
        ticker: "SBT",
        rating: "BUY",
        reason: "Diversified healthcare alternative. Reduces single-stock regulatory risk while preserving sector exposure."
      },
      {
        asset: "Roche Holding AG",
        ticker: "ROG",
        rating: "BUY",
        reason: "High-quality dividend payer with robust diagnostics pipeline and strong corporate governance ratings."
      }
    ]
  },
  raeber: {
    nextAppointment: "2026-07-02",
    age: 68,
    income: "CHF 300,000",
    riskAppetite: "Conservative / Defensive",
    summary: "Former corporate CFO. Heavy focus on geographical compliance, drift ratios, and volatility thresholds. Low tolerance for US allocation drift.",
    cioRecommendations: [
      {
        asset: "Euro Stoxx Tech ETF",
        ticker: "EUST",
        rating: "BUY",
        reason: "Diversified European technology equities. Restores target technology weight without exceeding US geographic exposure caps."
      },
      {
        asset: "Nestle SA",
        ticker: "NESN",
        rating: "BUY",
        reason: "Defensive consumer core. Strong balance sheet with a track record of capital protection during inflation cycles."
      }
    ]
  },
  ammann: {
    nextAppointment: "2026-07-10",
    age: 38,
    income: "CHF 1,200,000",
    riskAppetite: "Aggressive / High Growth",
    summary: "Retired hardware engineer. High volatility threshold. Aggressive adopter of AI, machine learning, and automation-driven equity growth.",
    cioRecommendations: [
      {
        asset: "NVIDIA Corp (Top-Up)",
        ticker: "NVDA",
        rating: "BUY",
        reason: "Core AI infrastructure play. Re-weights portfolio closer to target disruptive technology allocations."
      },
      {
        asset: "Microsoft Corp",
        ticker: "MSFT",
        rating: "BUY",
        reason: "Cloud services leader. High structural growth with strong cash reserves."
      }
    ]
  }
};

export default function PreparationTab({
  clients,
  activeClientId,
  setActiveClientId,
  agentState,
  newsItems,
  sendTextMessage,
  resetState
}: PreparationTabProps) {
  // Report options state
  const [includeTranscript, setIncludeTranscript] = useState(false);
  const [includeManualEntry, setIncludeManualEntry] = useState(false);
  const [manualNotes, setManualNotes] = useState("");
  const [reportSaved, setReportSaved] = useState(false);

  // 1. Sort clients by Next Appointment Date (earliest first)
  const sortedClients = [...clients].map(client => ({
    ...client,
    meta: CLIENT_METADATA[client.client_id] || {
      nextAppointment: "2026-07-15",
      age: 50,
      income: "N/A",
      riskAppetite: "Balanced",
      summary: client.background,
      cioRecommendations: []
    }
  })).sort((a, b) => new Date(a.meta.nextAppointment).getTime() - new Date(b.meta.nextAppointment).getTime());

  // 2. Get active client meta
  const activeClient = sortedClients.find(c => c.client_id === activeClientId);
  const activeMeta = activeClient?.meta;

  // 3. Find news exposed to this client
  const activeHoldingsTickers = (agentState?.portfolio_holdings || []).map(h => h.ticker.toLowerCase());
  const activeClientNews = newsItems.filter(item => {
    const titleLower = item.title.toLowerCase();
    const affectedLower = (item.affected_assets || "").toLowerCase();
    return activeHoldingsTickers.some(ticker => 
      ticker && (titleLower.includes(ticker) || affectedLower.includes(ticker))
    );
  });

  const handleSaveReport = () => {
    setReportSaved(true);
    setTimeout(() => setReportSaved(false), 4000);
    setManualNotes("");
    setIncludeTranscript(false);
    setIncludeManualEntry(false);
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-4 gap-4 lg:gap-6 items-stretch">
      {/* Sidebar: Clients sorted by appointment date */}
      <div className="lg:col-span-1 flex flex-col gap-4">
        <div className="bg-zinc-950/40 border border-zinc-900 rounded-2xl p-4 sm:p-5 flex flex-col gap-3">
          <h3 className="text-xs font-semibold text-zinc-500 uppercase tracking-wider flex items-center gap-1.5">
            <Calendar className="w-4 h-4 text-emerald-400" /> Next Appointments
          </h3>
          <div className="flex flex-col gap-2">
            {sortedClients.map((client) => {
              const isActive = client.client_id === activeClientId;
              const apptDate = new Date(client.meta.nextAppointment);
              const formattedDate = apptDate.toLocaleDateString("en-US", {
                month: "short",
                day: "numeric",
                year: "numeric"
              });

              return (
                <button
                  key={client.client_id}
                  type="button"
                  aria-label={`Open ${client.name} preparation view`}
                  onClick={() => {
                    setActiveClientId(client.client_id);
                    setReportSaved(false);
                  }}
                  className={`flex flex-col text-left p-3.5 rounded-xl border transition-all cursor-pointer relative overflow-hidden focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-500/60 ${
                    isActive
                      ? "bg-zinc-900 border-zinc-700/50 shadow-lg"
                      : "bg-zinc-950/20 border-zinc-900 hover:border-zinc-800 hover:bg-zinc-900/10"
                  }`}
                >
                  {isActive && (
                    <div className="absolute top-0 bottom-0 left-0 w-1 bg-emerald-400" />
                  )}
                  <div className="flex justify-between items-start mb-1">
                    <span className={`text-xs font-bold ${isActive ? "text-white" : "text-zinc-300"}`}>
                      {client.name}
                    </span>
                  </div>
                  <div className="text-[10px] text-zinc-500 font-medium flex items-center gap-1">
                    <Calendar className="w-3 h-3 text-zinc-600" /> {formattedDate}
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* Main Client Details Section */}
      <div className="lg:col-span-3">
        {activeClient && activeMeta ? (
          <div className="grid grid-cols-1 xl:grid-cols-5 gap-4 xl:gap-6 items-stretch">
            {/* Left/Middle Columns: Details, Holdings, News, CIO Recs, Report Completion (3/5 width) */}
            <div className="xl:col-span-3 flex flex-col gap-6">
              {/* Header / Demographics Card */}
              <div className="bg-zinc-950/40 border border-zinc-900 rounded-2xl p-4 sm:p-5 relative overflow-hidden transition-all duration-300 hover:border-zinc-800">
                <div className="absolute top-0 right-0 w-48 h-48 bg-emerald-500/5 rounded-full filter blur-3xl pointer-events-none" />
                
                <div className="flex flex-col sm:flex-row sm:items-center justify-between border-b border-zinc-900 pb-4 mb-4 gap-3">
                  <div className="flex items-center gap-3">
                    <div className="p-2 bg-zinc-900 border border-zinc-800 rounded-xl">
                      <User className="w-6 h-6 text-emerald-400" />
                    </div>
                    <div>
                      <h2 className="text-xl font-bold text-zinc-100">{activeClient.name}</h2>
                      <p className="text-[10px] text-zinc-500">ID: {activeClient.client_id} • Age {activeMeta.age}</p>
                    </div>
                  </div>
                </div>

                {/* Micro-Demographics Badges */}
                <div className="flex flex-wrap gap-2 mb-4">
                  <div className="flex items-center gap-1 px-2.5 py-1.5 rounded-xl bg-zinc-900 border border-zinc-800 text-[10px] font-semibold text-zinc-300">
                    <DollarSign className="w-3 h-3 text-emerald-500" />
                    <span>Income: <strong>{activeMeta.income}</strong></span>
                  </div>
                  <div className="flex items-center gap-1 px-2.5 py-1.5 rounded-xl bg-zinc-900 border border-zinc-800 text-[10px] font-semibold text-zinc-300">
                    <Award className="w-3 h-3 text-emerald-500" />
                    <span>Risk: <strong>{activeMeta.riskAppetite}</strong></span>
                  </div>
                  <div className="flex items-center gap-1 px-2.5 py-1.5 rounded-xl bg-zinc-900 border border-zinc-800 text-[10px] font-semibold text-zinc-300">
                    <Shield className="w-3 h-3 text-emerald-500" />
                    <span>ESG: <strong>{activeClient.esg_focus}</strong></span>
                  </div>
                </div>

                {/* Bio Summary Section */}
                <div>
                  <h3 className="text-[10px] font-semibold text-zinc-500 uppercase tracking-wider mb-1.5 flex items-center gap-1">
                    <FileText className="w-3.5 h-3.5" /> Client Biography & Summary
                  </h3>
                  <div className="p-3 bg-zinc-900/30 border border-zinc-900 rounded-xl">
                    <p className="text-[11px] leading-relaxed text-zinc-400 italic">
                      &quot;{activeMeta.summary}&quot;
                    </p>
                  </div>
                </div>
              </div>

              {/* Exposed News and Holdings Table */}
              <div className="flex flex-col gap-6">
                {/* Holdings & Allocations */}
                <div className="bg-zinc-950/40 border border-zinc-900 rounded-2xl p-5 flex flex-col transition-all hover:border-zinc-800">
                  <h3 className="text-xs font-semibold text-zinc-100 border-b border-zinc-900 pb-2.5 mb-3 flex items-center gap-1.5">
                    <TrendingUp className="w-4 h-4 text-violet-400" /> Holdings & Portfolio Allocation
                  </h3>
                  
                  <div className="overflow-x-auto border border-zinc-900 rounded-xl bg-zinc-900/10">
                    <table className="min-w-full divide-y divide-zinc-900">
                      <thead>
                        <tr className="bg-zinc-900/35">
                          <th className="px-3 py-2 text-left text-[9px] font-semibold text-zinc-500 uppercase tracking-wider">Asset</th>
                          <th className="px-3 py-2 text-right text-[9px] font-semibold text-zinc-500 uppercase tracking-wider">Current %</th>
                          <th className="px-3 py-2 text-right text-[9px] font-semibold text-zinc-500 uppercase tracking-wider">Drift</th>
                          <th className="px-3 py-2 text-center text-[9px] font-semibold text-zinc-500 uppercase tracking-wider">Status</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-zinc-900/60">
                        {(agentState?.portfolio_holdings || []).map((holding) => {
                          const absDrift = Math.abs(holding.drift);
                          const driftViolated = absDrift >= 2.0;

                          return (
                            <tr key={holding.valor} className={holding.is_conflict ? "bg-amber-950/5" : ""}>
                              <td className="px-3 py-2">
                                <div className="flex flex-col">
                                  <span className="text-xs font-bold text-zinc-200 truncate max-w-[120px]">{holding.name}</span>
                                  <span className="text-[9px] text-zinc-500">{holding.ticker}</span>
                                </div>
                              </td>
                              <td className="px-3 py-2 text-xs text-right font-medium text-zinc-300">
                                {holding.current_weight.toFixed(1)}%
                              </td>
                              <td className={`px-3 py-2 text-xs text-right font-bold ${
                                holding.drift === 0 ? "text-zinc-500" : holding.drift > 0 ? "text-rose-400" : "text-amber-400"
                              }`}>
                                {holding.drift > 0 ? "+" : ""}{holding.drift.toFixed(1)}%
                              </td>
                              <td className="px-3 py-2 text-center">
                                {holding.is_conflict ? (
                                  <span className="inline-flex items-center px-1.5 py-0.5 rounded text-[8px] font-bold bg-amber-500/10 text-amber-400 border border-amber-500/20">
                                    CONFLICT
                                  </span>
                                ) : driftViolated ? (
                                  <span className="inline-flex items-center px-1.5 py-0.5 rounded text-[8px] font-semibold bg-rose-500/10 text-rose-400 border border-rose-500/20">
                                    DRIFTED
                                  </span>
                                ) : (
                                  <span className="inline-flex items-center px-1.5 py-0.5 rounded text-[8px] font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                                    OK
                                  </span>
                                )}
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </div>

                {/* News Exposure & Sentiment */}
                <div className="bg-zinc-950/40 border border-zinc-900 rounded-2xl p-5 flex flex-col transition-all hover:border-zinc-800">
                  <h3 className="text-xs font-semibold text-zinc-100 border-b border-zinc-900 pb-2.5 mb-3 flex items-center gap-1.5">
                    <Newspaper className="w-4 h-4 text-emerald-400" /> News Exposure & Sentiment
                  </h3>
                  
                  <div className="space-y-2.5 max-h-[160px] overflow-y-auto pr-1">
                    {activeClientNews.length === 0 ? (
                      <div className="p-3 rounded-xl border border-zinc-900 bg-zinc-950/30 text-center text-xs text-zinc-500">
                        No active exposure to recently fetched breaking news.
                      </div>
                    ) : (
                      activeClientNews.map((news) => {
                        const sentiment = news.sentiment_score ?? 0;
                        const sentimentLabel = sentiment <= -0.4 ? "Negative" : sentiment >= 0.4 ? "Positive" : "Neutral";
                        const sentimentColor = sentiment <= -0.4 ? "text-rose-400 bg-rose-500/10 border-rose-500/20" : sentiment >= 0.4 ? "text-emerald-400 bg-emerald-500/10 border-emerald-500/20" : "text-zinc-400 bg-zinc-800 border-zinc-700";

                        return (
                          <div key={news.id} className="p-3 bg-zinc-900/35 border border-zinc-900 rounded-xl space-y-1.5">
                            <div className="flex justify-between items-center gap-2">
                              <span className="text-[8px] uppercase tracking-wider font-bold text-zinc-500">{news.source || "News"}</span>
                              <span className={`text-[8px] px-1.5 py-0.5 rounded font-bold border ${sentimentColor}`}>
                                {sentimentLabel} ({sentiment.toFixed(2)})
                              </span>
                            </div>
                            <p className="text-xs font-semibold text-zinc-200 line-clamp-1">{news.title}</p>
                          </div>
                        );
                      })
                    )}
                  </div>
                </div>
              </div>

              {/* CIO Recommendations */}
              <div className="bg-zinc-950/40 border border-zinc-900 rounded-2xl p-5 transition-all hover:border-zinc-800">
                <h3 className="text-xs font-semibold text-zinc-100 border-b border-zinc-900 pb-2.5 mb-3 flex items-center gap-1.5">
                  <Sparkles className="w-4 h-4 text-emerald-400 animate-pulse" /> CIO Recommended Buy List
                </h3>
                
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
                  {activeMeta.cioRecommendations.map((rec, i) => (
                    <div key={i} className="p-3.5 bg-zinc-900/20 border border-zinc-900 rounded-xl space-y-2">
                      <div className="flex justify-between items-center">
                        <div className="flex flex-col">
                          <span className="text-xs font-bold text-zinc-200">{rec.asset}</span>
                          <span className="text-[8px] text-zinc-500">Ticker: {rec.ticker}</span>
                        </div>
                        <span className="px-1.5 py-0.5 rounded text-[8px] font-bold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                          {rec.rating}
                        </span>
                      </div>
                      <p className="text-[10px] text-zinc-400 leading-normal bg-zinc-900/40 p-2 rounded">
                        {rec.reason}
                      </p>
                    </div>
                  ))}
                </div>
              </div>

              {/* Advisory Report Space */}
              <div className="bg-zinc-950/40 border border-zinc-900 rounded-2xl p-5 transition-all hover:border-zinc-800">
                <h3 className="text-xs font-semibold text-zinc-100 border-b border-zinc-900 pb-2.5 mb-3 flex items-center gap-1.5">
                  <ClipboardList className="w-4 h-4 text-emerald-400" /> Advisory Report Workspace
                </h3>
                
                <div className="space-y-3.5">
                  <div className="flex flex-wrap items-center gap-4">
                    <label className="flex items-center gap-1.5 text-xs font-semibold text-zinc-400 cursor-pointer select-none">
                      <input
                        type="checkbox"
                        checked={includeTranscript}
                        onChange={(e) => setIncludeTranscript(e.target.checked)}
                        className="accent-emerald-500 h-3.5 w-3.5 rounded border-zinc-900 bg-zinc-950 outline-0"
                      />
                      Include Transcript
                    </label>
                    
                    <label className="flex items-center gap-1.5 text-xs font-semibold text-zinc-400 cursor-pointer select-none">
                      <input
                        type="checkbox"
                        checked={includeManualEntry}
                        onChange={(e) => setIncludeManualEntry(e.target.checked)}
                        className="accent-emerald-500 h-3.5 w-3.5 rounded border-zinc-900 bg-zinc-950 outline-0"
                      />
                      Include Manual Notes
                    </label>
                  </div>

                  {includeManualEntry && (
                    <div className="space-y-1">
                      <label htmlFor="manual-notes" className="sr-only">Manual notes</label>
                      <textarea
                        id="manual-notes"
                        value={manualNotes}
                        onChange={(e) => setManualNotes(e.target.value)}
                        placeholder="Type custom client meeting notes or additional report summaries..."
                        rows={2}
                        className="w-full bg-zinc-950 border border-zinc-900 focus:border-zinc-700 rounded-xl p-2.5 text-xs text-zinc-100 placeholder-zinc-700 outline-none transition-all resize-none focus-visible:ring-2 focus-visible:ring-emerald-500/60"
                      />
                    </div>
                  )}

                  {includeTranscript && (
                    <div className="p-2.5 bg-zinc-900/30 border border-zinc-900 rounded-xl">
                      <div className="text-[8px] uppercase font-bold text-zinc-500 flex items-center gap-1 mb-1">
                        <Info className="w-2.5 h-2.5 text-zinc-500" /> Meeting Transcription
                      </div>
                      <p className="text-[10px] text-zinc-400 italic">
                        {agentState?.call_transcript_buffer ? `"${agentState.call_transcript_buffer}"` : "No transcript captured in current session."}
                      </p>
                    </div>
                  )}

                  <div className="flex items-center gap-4">
                    <button
                      onClick={handleSaveReport}
                      className="px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-450 text-black font-bold text-xs shadow hover:scale-[1.01] transition-all cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-500/60"
                    >
                      Save Report
                    </button>
                    {reportSaved && (
                      <div className="text-xs text-emerald-400 font-semibold flex items-center gap-1.5 animate-pulse" aria-live="polite">
                        <CheckCircle className="w-3.5 h-3.5" /> Report compiled and saved!
                      </div>
                    )}
                  </div>
                </div>
              </div>
            </div>

            {/* Right Columns: Proposal Generator, Chat Terminal (2/5 width) */}
            <div className="xl:col-span-2 flex flex-col gap-6">
              {/* Pitch draft composer */}
              <div className="flex-1">
                <NarrativeComposer state={agentState} />
              </div>
              
              {/* Live speech and chat terminal */}
              <div className="flex-1 min-h-[380px]">
                <ChatTerminal 
                  state={agentState} 
                  sendTextMessage={sendTextMessage} 
                  resetState={resetState} 
                />
              </div>
            </div>
          </div>
        ) : (
          <div className="flex flex-col items-center justify-center p-12 text-zinc-500 border border-dashed border-zinc-800 rounded-2xl bg-zinc-950/40">
            <User className="w-12 h-12 mb-3 text-zinc-600 animate-pulse" />
            <p className="text-sm font-medium">Select a client on the left to prepare their advisory profile.</p>
          </div>
        )}
      </div>
    </div>
  );
}
