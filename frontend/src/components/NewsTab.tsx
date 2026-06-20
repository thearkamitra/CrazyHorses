import React, { useState } from "react";
import { Newspaper, Users, AlertTriangle, Sparkles } from "lucide-react";

interface NewsItem {
  id: string;
  title: string;
  source?: string;
  timestamp?: string;
  affected_assets?: string;
  sentiment_score?: number;
  conflict_reason?: string;
}

interface NewsTabProps {
  newsItems: NewsItem[];
  handleSimulateNews: (headline: string) => Promise<void>;
  loading: boolean;
}

// Map tickers/keywords to client IDs and names
const CLIENT_HOLDINGS = {
  schneider: { name: "Hubertus Schneider", keywords: ["gpc", "global pharma", "nesn", "nestle", "novn", "novartis", "csgn", "ubs"] },
  huber: { name: "Marius Huber", keywords: ["epc", "ecopower", "rog", "roche", "zurn", "zurich", "l'oreal", "or.pa", "or"] },
  raeber: { name: "Renate Räber", keywords: ["msft", "microsoft", "sgsn", "sgs", "lonn", "lonza"] },
  ammann: { name: "Julian Ammann", keywords: ["nvda", "nvidia", "gebn", "geberit", "sren", "swiss re"] }
};

function getImpactedClients(title: string, affectedAssets?: string): string[] {
  const titleLower = title.toLowerCase();
  const assetsLower = (affectedAssets || "").toLowerCase();
  const impacted: string[] = [];

  for (const [, info] of Object.entries(CLIENT_HOLDINGS)) {
    if (info.keywords.some(kw => titleLower.includes(kw) || assetsLower.includes(kw))) {
      impacted.push(info.name);
    }
  }

  // General news rules
  if (impacted.length === 0) {
    if (titleLower.includes("chip") || titleLower.includes("hardware") || titleLower.includes("semiconductor") || titleLower.includes("tech")) {
      impacted.push(CLIENT_HOLDINGS.ammann.name, CLIENT_HOLDINGS.raeber.name);
    } else if (titleLower.includes("pharma") || titleLower.includes("fda") || titleLower.includes("drug") || titleLower.includes("clinical")) {
      impacted.push(CLIENT_HOLDINGS.schneider.name, CLIENT_HOLDINGS.huber.name);
    } else if (titleLower.includes("global") || titleLower.includes("market") || titleLower.includes("swiss") || titleLower.includes("inflation")) {
      impacted.push(
        CLIENT_HOLDINGS.schneider.name,
        CLIENT_HOLDINGS.huber.name,
        CLIENT_HOLDINGS.raeber.name,
        CLIENT_HOLDINGS.ammann.name
      );
    }
  }

  // Fallback hashing for demo purposes so every news has some impact count
  if (impacted.length === 0) {
    let hash = 0;
    for (let i = 0; i < title.length; i++) {
      hash = title.charCodeAt(i) + ((hash << 5) - hash);
    }
    const idx = Math.abs(hash) % 4;
    const names = Object.values(CLIENT_HOLDINGS).map(c => c.name);
    impacted.push(names[idx]);
    if (Math.abs(hash) % 2 === 0) {
      impacted.push(names[(idx + 1) % 4]);
    }
  }

  return Array.from(new Set(impacted));
}

export default function NewsTab({
  newsItems,
  handleSimulateNews,
  loading
}: NewsTabProps) {
  const [headline, setHeadline] = useState("");
  const [lastOpenedTime] = useState<number>(() => {
    if (typeof window === "undefined") {
      return Date.now() - 60000;
    }

    const saved = window.localStorage.getItem("chiron_news_last_opened");
    if (saved) {
      return parseInt(saved, 10);
    }

    const now = Date.now() - 60000;
    window.localStorage.setItem("chiron_news_last_opened", now.toString());
    return now;
  });
  const [isSimulating, setIsSimulating] = useState(false);

  React.useEffect(() => {
    if (typeof window !== "undefined") {
      window.localStorage.setItem("chiron_news_last_opened", Date.now().toString());
    }
  }, []);

  const onSubmitSimulation = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!headline.trim() || isSimulating) return;
    setIsSimulating(true);
    try {
      await handleSimulateNews(headline);
      setHeadline("");
    } catch (err) {
      console.error("Simulation failed:", err);
    } finally {
      setIsSimulating(false);
    }
  };

  // Compile news items with client impact lists and sort by impact count descending
  const compiledNews = newsItems.map(item => {
    const impacted = getImpactedClients(item.title, item.affected_assets);
    
    // Check if new based on timestamp or if created in current active session
    let isNew = false;
    if (item.timestamp) {
      const itemTime = new Date(item.timestamp).getTime();
      isNew = itemTime > lastOpenedTime;
    } else {
      isNew = true; // default recent
    }

    return {
      ...item,
      impacted,
      isNew
    };
  }).sort((a, b) => b.impacted.length - a.impacted.length);

  return (
    <div className="flex flex-col gap-4 sm:gap-6">
      {/* Simulation Box */}
      <div className="bg-zinc-950/40 border border-zinc-900 rounded-2xl p-4 sm:p-5 relative overflow-hidden transition-all hover:border-zinc-800">
        <div className="absolute top-0 right-0 w-48 h-48 bg-emerald-500/5 rounded-full filter blur-3xl pointer-events-none" />
        
        <div className="flex items-center justify-between border-b border-zinc-900 pb-3 mb-4 flex-wrap gap-4">
          <div>
            <h3 className="text-sm font-semibold text-zinc-100 flex items-center gap-2">
              <Sparkles className="w-4.5 h-4.5 text-emerald-400 animate-pulse" /> Live News Simulation & Audit
            </h3>
            <p className="text-[10px] text-zinc-500">Inject breaking global headlines to test real-time portfolio compliance audits.</p>
          </div>
        </div>

        <form onSubmit={onSubmitSimulation} className="flex flex-col sm:flex-row items-stretch gap-3 w-full">
          <label htmlFor="news-headline" className="sr-only">News headline</label>
          <input
            id="news-headline"
            type="text"
            value={headline}
            onChange={(e) => setHeadline(e.target.value)}
            placeholder="Simulate/Inject breaking news headline (e.g., FDA recalls Global Pharma product lines)..."
            className="flex-1 bg-zinc-950 border border-zinc-900 hover:border-zinc-800 focus:border-zinc-700 rounded-xl px-4 py-3 text-xs text-zinc-100 placeholder-zinc-700 outline-none transition-all font-sans focus-visible:ring-2 focus-visible:ring-emerald-500/60"
            disabled={isSimulating}
          />
          <button
            type="submit"
            disabled={!headline.trim() || isSimulating}
            className="px-5 py-3 bg-emerald-500 hover:bg-emerald-450 text-black font-bold text-xs rounded-xl cursor-pointer shadow transition-all shrink-0 font-sans disabled:opacity-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-500/60"
          >
            {isSimulating ? "Auditing News..." : loading ? "Refreshing Feed..." : "Audit News"}
          </button>
        </form>
      </div>

      {/* News List */}
      <div className="bg-zinc-950/40 border border-zinc-900 rounded-2xl p-4 sm:p-6 transition-all hover:border-zinc-800">
        <h3 className="text-sm font-semibold text-zinc-100 border-b border-zinc-900 pb-3.5 mb-5 flex items-center gap-2">
          <Newspaper className="w-4.5 h-4.5 text-emerald-400" /> Recent Breaking News Feed
        </h3>

        <div className="space-y-4">
          {compiledNews.length === 0 ? (
            <div className="p-8 rounded-2xl border border-dashed border-zinc-800 bg-zinc-950/40 text-center text-zinc-500 text-xs">
              No recent news has been ingested yet. Use the simulator above to inject breaking headlines.
            </div>
          ) : (
            compiledNews.map((news) => {
              const sentiment = news.sentiment_score ?? 0;
              const sentimentLabel = sentiment <= -0.4 ? "Negative" : sentiment >= 0.4 ? "Positive" : "Neutral";
              const sentimentColor = sentiment <= -0.4 ? "text-rose-400 bg-rose-500/10 border-rose-500/20" : sentiment >= 0.4 ? "text-emerald-400 bg-emerald-500/10 border-emerald-500/20" : "text-zinc-400 bg-zinc-800 border-zinc-700";

              return (
                <div 
                  key={news.id} 
                  className={`p-4 rounded-2xl border bg-zinc-950/30 transition-all hover:bg-zinc-900/10 flex flex-col gap-3 relative ${
                    news.isNew ? "border-emerald-500/30 shadow-[0_0_15px_rgba(16,185,129,0.02)]" : "border-zinc-900"
                  }`}
                >
                  {/* Glowing new tag indicator */}
                  {news.isNew && (
                    <div className="absolute top-4 right-4 flex items-center gap-1.5">
                      <span className="w-2 h-2 rounded-full bg-emerald-400 animate-ping" />
                      <span className="text-[9px] uppercase tracking-wider bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 px-1.5 py-0.5 rounded font-bold font-mono">
                        NEW
                      </span>
                    </div>
                  )}

                  <div className="flex flex-wrap items-center gap-3">
                    <span className="text-[9px] font-bold uppercase tracking-wider text-zinc-500 bg-zinc-900 px-2 py-0.5 border border-zinc-800 rounded">
                      {news.source || "Global Intake"}
                    </span>
                    <span className="text-[9px] text-zinc-600 font-medium">
                      {news.timestamp ? new Date(news.timestamp).toLocaleString() : "recent"}
                    </span>
                    <span className={`text-[9px] px-2 py-0.5 rounded font-bold uppercase tracking-wider border ${sentimentColor}`}>
                      {sentimentLabel} ({sentiment.toFixed(2)})
                    </span>
                  </div>

                  <h4 className="text-sm font-bold text-zinc-200 leading-relaxed pr-16">{news.title}</h4>

                  {/* Impact count & users */}
                  <div className="flex flex-wrap items-center gap-2.5 pt-1.5 border-t border-zinc-900/50">
                    <div className="flex items-center gap-1.5 text-xs text-zinc-400 font-semibold bg-zinc-900/40 px-2.5 py-1 border border-zinc-900 rounded-xl">
                      <Users className="w-3.5 h-3.5 text-emerald-400" />
                      <span>{news.impacted.length} Client{news.impacted.length !== 1 && "s"} Impacted</span>
                    </div>
                    
                    <div className="text-[11px] text-zinc-500 font-medium">
                      Impacts: <strong className="text-zinc-300">{news.impacted.join(", ")}</strong>
                    </div>
                  </div>

                  {news.conflict_reason && (
                    <div className="p-3 bg-amber-500/[0.02] border border-amber-500/15 rounded-xl text-xs text-amber-400 leading-relaxed flex items-start gap-2">
                      <AlertTriangle className="w-4 h-4 text-amber-500 shrink-0 mt-0.5" />
                      <div>
                        <strong>Compliance Alert: </strong>
                        {news.conflict_reason}
                      </div>
                    </div>
                  )}
                </div>
              );
            })
          )}
        </div>
      </div>
    </div>
  );
}
