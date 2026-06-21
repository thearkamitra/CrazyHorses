import React, { useState } from "react";
import { AlertTriangle, Calendar, User, Copy, Check, Send, Sparkles, CheckSquare } from "lucide-react";

interface ClientSummary {
  client_id: string;
  name: string;
  risk_profile: string;
  esg_focus: string;
  background: string;
}

interface ScheduleTabProps {
  clients: ClientSummary[];
  activeClientId: string;
  setActiveClientId: (id: string) => void;
}

// Client risk assessment dictionary
const RISK_METADATA: Record<string, {
  severity: "critical" | "high" | "medium" | "low";
  approximateDate: string;
  riskChecks: Array<{ label: string; checked: boolean }>;
  draftTemplate: string;
}> = {
  huber: {
    severity: "critical",
    approximateDate: "2026-06-22",
    riskChecks: [
      { label: "Exceeds direct coal sector exposure threshold", checked: true },
      { label: "EcoPower Corp acquired carbon-heavy energy supplement, violating ESG DNA restriction", checked: true },
      { label: "Minimum green asset weight target unmet (currently 8.0% vs 15.0% target)", checked: true },
      { label: "Client relationship at risk due to high integrity misalignment risk", checked: true }
    ],
    draftTemplate: `Subject: Portfolio Realignment: ESG Compliance Advisory Review

Dear Thomas,

I am writing to schedule a portfolio review session. Following our latest background news audit, we identified a mandate exclusion breach in EcoPower Corp (EPC) due to their recent coal supplement plant acquisition. 

To ensure strict alignment with your High ESG mandate, we suggest divesting and reallocating this 8.0% position into the Global Reforestation Fund (GRF).

Let's schedule a brief call around June 22, 2026, to finalize this trade.

Best regards,
[Relationship Manager Name]`
  },
  schneider: {
    severity: "high",
    approximateDate: "2026-06-25",
    riskChecks: [
      { label: "Global Pharma Corp (GPC) exposed to FDA product recall & regulatory shutdown", checked: true },
      { label: "Projected 30% revenue drop creates substantial single-stock tail risk", checked: true },
      { label: "Portfolio sector concentration limit close to limit (Pharma < 25%)", checked: true },
      { label: "Client prefers high corporate governance & low controversy exposure", checked: true }
    ],
    draftTemplate: `Subject: Urgent Portfolio Action: Global Pharma Corp FDA Controversy

Dear Hubertus,

I would like to arrange a call to discuss a critical compliance update in your portfolio. Global Pharma Corp (GPC) has been hit by a regulatory shutdown and product recalls, threatening a 30% revenue drop.

Given your preference for high corporate governance and low-controversy assets, we recommend trimming GPC and moving the 12.5% position to the Swiss Biotech Fund (SBT) to preserve healthcare exposure with lower single-stock volatility.

Could we connect on June 25, 2026, to review and authorize the swap?

Best regards,
[Relationship Manager Name]`
  },
  raeber: {
    severity: "medium",
    approximateDate: "2026-06-29",
    riskChecks: [
      { label: "US Tech sector allocation drift exceeds ±2.0 percentage points limit", checked: true },
      { label: "Microsoft Corp current allocation has drifted to 24.5% (exceeding 20% cap by 4.5pp)", checked: true },
      { label: "Portfolio allocation tracking error exceeding normal defensive boundaries", checked: true }
    ],
    draftTemplate: `Subject: Portfolio Rebalancing: US Tech Exposure Mandate Limits

Dear Renate,

I hope you are well. I wanted to propose a routine meeting to address a minor portfolio allocation drift. Due to the recent US tech rally, your Microsoft Corp holding has drifted to 24.5%, breaching your defensive 20% USA equity allocation cap.

To restore compliance, we suggest selling down the excess 4.5% and reallocating it to the Euro Stoxx Tech ETF (EUST).

Let's schedule a review on June 29, 2026, to discuss the drift statistics.

Best regards,
[Relationship Manager Name]`
  },
  ammann: {
    severity: "low",
    approximateDate: "2026-07-07",
    riskChecks: [
      { label: "AI & Disruptive Tech allocation is currently underweight (15% vs 20% target)", checked: true },
      { label: "Portfolio suffering cash drag, causing under-target growth deviation", checked: true }
    ],
    draftTemplate: `Subject: Portfolio Optimization: AI Allocation Top-Up Strategy

Dear Julian,

I would like to schedule a brief check-in to review our growth targets. Your portfolio is currently underweight in AI & Disruptive Tech by 5.0% due to cash drag, holding 15.0% instead of the 20.0% target.

We recommend trimming our Swiss Re position to purchase additional NVIDIA Corp shares, restoring compliance to your target disruptive technology mix.

Could we connect around July 7, 2026, to discuss this allocation adjustment?

Best regards,
[Relationship Manager Name]`
  }
};

type RiskMeta = {
  severity: "critical" | "high" | "medium" | "low";
  approximateDate: string;
  riskChecks: Array<{ label: string; checked: boolean }>;
  draftTemplate: string;
};

function OutreachComposer({ activeRisk }: { activeRisk: RiskMeta }) {
  const [draftMessage, setDraftMessage] = useState(activeRisk.draftTemplate);
  const [approxDate, setApproxDate] = useState(activeRisk.approximateDate);
  const [copied, setCopied] = useState(false);
  const [sent, setSent] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(draftMessage);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleSend = () => {
    setSent(true);
    setTimeout(() => setSent(false), 4000);
  };

  return (
    <div className="bg-white border border-zinc-200 rounded-2xl p-4 sm:p-6 transition-all hover:border-zinc-300 relative overflow-hidden shadow-sm">
      <div className="absolute top-0 right-0 w-48 h-48 bg-six-red/5 rounded-full filter blur-3xl pointer-events-none" />
      
      <h3 className="text-sm font-semibold text-zinc-900 border-b border-zinc-100 pb-3.5 mb-4 flex items-center gap-2">
        <Sparkles className="w-4.5 h-4.5 text-six-red" /> Outreach & Meeting Scheduler
      </h3>

      <div className="space-y-4">
        <div className="flex flex-col md:flex-row md:items-center gap-4">
          <div className="flex flex-col gap-1.5">
            <label className="text-[10px] uppercase font-bold text-zinc-400">Approximate Meeting Target Date</label>
            <div className="flex items-center gap-2">
              <Calendar className="w-4 h-4 text-six-red" />
              <input
                type="date"
                id="approx-date"
                value={approxDate}
                onChange={(e) => setApproxDate(e.target.value)}
                className="bg-zinc-50 border border-zinc-200 focus:border-zinc-300 rounded-xl px-3 py-2 text-xs text-zinc-900 placeholder-zinc-400 outline-none transition-all cursor-pointer font-sans focus-visible:ring-2 focus-visible:ring-six-red/60 shadow-inner"
              />
            </div>
          </div>
        </div>

        <div className="space-y-2">
          <div className="flex justify-between items-center">
            <label className="text-[10px] uppercase font-bold text-zinc-400">Outreach Message Draft</label>
            <button
              type="button"
              aria-label="Copy outreach draft"
              onClick={handleCopy}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-[10px] font-bold border transition-all cursor-pointer bg-white border-zinc-200 text-zinc-600 hover:text-zinc-800 hover:border-zinc-300 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-six-red/60 shadow-sm"
            >
              {copied ? (
                <>
                  <Check className="w-3.5 h-3.5 text-emerald-600" /> Copied!
                </>
              ) : (
                <>
                  <Copy className="w-3.5 h-3.5" /> Copy Draft
                </>
              )}
            </button>
          </div>

          <label htmlFor="draft-message" className="sr-only">Outreach message draft</label>
          <textarea
            id="draft-message"
            value={draftMessage}
            onChange={(e) => setDraftMessage(e.target.value)}
            rows={8}
            className="w-full bg-zinc-50 border border-zinc-200 focus:border-zinc-300 rounded-xl p-4 text-xs font-mono leading-relaxed text-zinc-800 placeholder-zinc-400 outline-none transition-all focus-visible:ring-2 focus-visible:ring-six-red/60 shadow-inner"
          />
        </div>

        <div className="flex items-center gap-4 pt-1">
          <button
            type="button"
            aria-label="Send schedule request"
            onClick={handleSend}
            className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-six-red hover:bg-six-red-hover text-white font-bold text-xs shadow hover:scale-[1.01] transition-all cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-six-red/60"
          >
            <Send className="w-3.5 h-3.5 text-white" /> Send Schedule Request
          </button>
          {sent && (
            <div className="text-xs text-emerald-600 font-semibold flex items-center gap-1.5 animate-pulse" aria-live="polite">
              <Check className="w-4 h-4" /> Invitation and draft sent to CRM queue!
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default function ScheduleTab({
  clients,
  activeClientId,
  setActiveClientId
}: ScheduleTabProps) {
  // Sort clients: Huber (critical) > Schneider (high) > Räber (medium) > Ammann (low)
  const severityRank = { critical: 4, high: 3, medium: 2, low: 1 };
  
  const sortedClients = [...clients].map(client => ({
    ...client,
    riskMeta: RISK_METADATA[client.client_id] || {
      severity: "low" as const,
      approximateDate: "2026-07-15",
      riskChecks: [],
      draftTemplate: ""
    }
  })).sort((a, b) => severityRank[b.riskMeta.severity] - severityRank[a.riskMeta.severity]);

  const activeClient = sortedClients.find(c => c.client_id === activeClientId);
  const activeRisk = activeClient?.riskMeta;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-4 gap-4 lg:gap-6 items-stretch">
      {/* Sidebar: Clients sorted by risk urgency */}
      <div className="lg:col-span-1 flex flex-col gap-4">
        <div className="bg-white border border-zinc-200 rounded-2xl p-4 sm:p-5 flex flex-col gap-3 shadow-sm">
          <h3 className="text-xs font-semibold text-zinc-500 uppercase tracking-wider flex items-center gap-1.5">
            <AlertTriangle className="w-4 h-4 text-six-red" /> Urgency Pipeline
          </h3>
          <div className="flex flex-col gap-2">
            {sortedClients.map((client) => {
              const isActive = client.client_id === activeClientId;
              const severity = client.riskMeta.severity;
              
              const severityBadges = {
                critical: "bg-six-red/10 text-six-red border border-six-red/20",
                high: "bg-amber-50 text-amber-600 border border-amber-200",
                medium: "bg-sky-50 text-sky-600 border border-sky-200",
                low: "bg-zinc-100 text-zinc-650 border border-zinc-200"
              };

              return (
                <button
                  key={client.client_id}
                  type="button"
                  aria-label={`Open ${client.name} risk review`}
                  onClick={() => setActiveClientId(client.client_id)}
                  className={`flex flex-col text-left p-3.5 rounded-xl border transition-all cursor-pointer relative overflow-hidden focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-six-red/60 ${
                    isActive
                      ? "bg-zinc-100 border-zinc-200 shadow-sm"
                      : "bg-white border-zinc-100 hover:border-zinc-200 hover:bg-zinc-50"
                  }`}
                >
                  {isActive && (
                    <div className="absolute top-0 bottom-0 left-0 w-1 bg-six-red" />
                  )}
                  <div className="flex justify-between items-start mb-2 gap-2">
                    <span className={`text-xs font-bold ${isActive ? "text-zinc-900" : "text-zinc-700"}`}>
                      {client.name}
                    </span>
                  </div>
                  <div className="flex justify-between items-center mt-1">
                    <span className={`text-[8px] px-1.5 py-0.5 rounded font-bold uppercase tracking-wider ${severityBadges[severity]}`}>
                      {severity}
                    </span>
                    <span className="text-[9px] text-zinc-400 font-semibold">{client.risk_profile}</span>
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* Main Content Area */}
      <div className="lg:col-span-3 flex flex-col gap-6">
        {activeClient && activeRisk ? (
          <>
            {/* Risk checklist */}
            <div className="bg-white border border-zinc-200 rounded-2xl p-4 sm:p-6 transition-all hover:border-zinc-300 shadow-sm">
              <h3 className="text-sm font-semibold text-zinc-900 border-b border-zinc-100 pb-3.5 mb-4 flex items-center gap-2">
                <CheckSquare className="w-4.5 h-4.5 text-six-red" /> Risk Violations Checklist
              </h3>
              
              <div className="space-y-3">
                {activeRisk.riskChecks.map((check, i) => (
                  <div key={i} className="flex items-start gap-3 p-3 bg-zinc-50 border border-zinc-100 rounded-xl transition-colors hover:bg-zinc-100/50">
                    <div className="p-0.5 bg-six-red/10 border border-six-red/20 rounded mt-0.5">
                      <AlertTriangle className="w-3.5 h-3.5 text-six-red" />
                    </div>
                    <span className="text-xs text-zinc-700 font-medium leading-relaxed">{check.label}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Schedule Outreach Composer */}
            {activeRisk ? <OutreachComposer activeRisk={activeRisk} /> : null}
          </>
        ) : (
          <div className="flex flex-col items-center justify-center p-12 text-zinc-400 border border-dashed border-zinc-200 rounded-2xl bg-white shadow-sm">
            <User className="w-12 h-12 mb-3 text-zinc-300 animate-pulse" />
            <p className="text-sm font-medium">Select a client on the left to schedule their compliance outreach.</p>
          </div>
        )}
      </div>
    </div>
  );
}
