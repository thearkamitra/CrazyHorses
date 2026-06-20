"use client";

import React, { useState, useEffect } from "react";
import { useAudioRecorder } from "../../hooks/useAudioRecorder";
import ClientDNA from "../../components/ClientDNA";
import PortfolioSwap from "../../components/PortfolioSwap";
import NarrativeComposer from "../../components/NarrativeComposer";
import ChatTerminal from "../../components/ChatTerminal";
import { LayoutDashboard, Users, RefreshCw, Layers, ArrowLeft, Newspaper } from "lucide-react";
import Link from "next/link";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface ClientSummary {
  client_id: string;
  name: string;
  risk_profile: string;
  esg_focus: string;
  background: string;
}

const DEFAULT_CLIENTS: ClientSummary[] = [];

interface NewsItem {
  id: string;
  title: string;
  source?: string;
  timestamp?: string;
  affected_assets?: string;
  sentiment_score?: number;
  conflict_reason?: string;
}

export default function Dashboard() {
  const [clients, setClients] = useState<ClientSummary[]>(DEFAULT_CLIENTS);
  const [newsItems, setNewsItems] = useState<NewsItem[]>([]);
  const [activeClientId, setActiveClientId] = useState<string>("schneider");
  const [loading, setLoading] = useState(false);

  // Initialize state synchronization hook
  const { agentState, resetState, sendTextMessage, simulateNews, loadClientState } = useAudioRecorder(activeClientId);

  // Attempt to fetch clients from backend REST endpoint, fallback to defaults if fails
  useEffect(() => {
    async function fetchClients() {
      setLoading(true);
      try {
        const res = await fetch(`${API_BASE_URL}/api/clients`);
        if (res.ok) {
          const data = await res.json();
          if (data && data.length > 0) {
            setClients(data);
          }
        }
      } catch (err) {
        console.warn("[Dashboard] Could not fetch clients from REST endpoint, using static fallback:", err);
      } finally {
        setLoading(false);
      }
    }
    fetchClients();
  }, []);

  const fetchNews = async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/news/recent?limit=5`);
      if (res.ok) {
        const data = await res.json();
        setNewsItems(Array.isArray(data) ? data : []);
      }
    } catch (err) {
      console.warn("[Dashboard] Could not load news feed from backend:", err);
    }
  };

  useEffect(() => {
    fetchNews();
  }, []);

  useEffect(() => {
    if (clients.length > 0 && !clients.some((client) => client.client_id === activeClientId)) {
      setActiveClientId(clients[0].client_id);
    }
  }, [clients, activeClientId]);

  const handleResetSession = async () => {
    await resetState();
  };

  const handleSimulateNews = async (headline: string) => {
    await simulateNews(headline);
    await fetchNews(); // refresh live feed list too
  };

  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-100 flex flex-col antialiased">
      {/* Header bar */}
      <header className="sticky top-0 z-50 bg-zinc-950/80 backdrop-blur-md border-b border-zinc-900 px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Link 
            href="/"
            className="p-2 bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 rounded-xl text-zinc-400 hover:text-zinc-200 transition-colors flex items-center justify-center cursor-pointer"
            title="Return to Chiron Landing Page"
          >
            <ArrowLeft className="w-4 h-4" />
          </Link>
          
          <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-zinc-100 to-zinc-400 flex items-center justify-center shadow-lg">
            <Layers className="w-5 h-5 text-black" />
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight text-white flex items-center gap-1.5">
              Chiron <span className="text-[10px] uppercase bg-zinc-500/10 text-zinc-300 border border-zinc-500/20 px-1.5 py-0.5 rounded font-mono font-bold tracking-normal">RM Workbench</span>
            </h1>
            <p className="text-[10px] text-zinc-500">Value-Led Client Relationship Co-pilot</p>
          </div>
        </div>

        <div className="flex items-center gap-4">
          <button
            onClick={handleResetSession}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold border transition-all cursor-pointer bg-zinc-900 border-zinc-800 text-zinc-400 hover:text-zinc-200 hover:border-zinc-700"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Reset Client State
          </button>

          <div className="flex items-center gap-1.5 bg-zinc-900 border border-zinc-800 rounded-xl px-3 py-1.5 text-xs text-zinc-400">
            <LayoutDashboard className="w-4 h-4 text-emerald-400" />
            <span>Workspace: <strong>Zurich</strong></span>
          </div>
        </div>
      </header>

      {/* Client selector panel */}
      <section className="bg-zinc-900/10 border-b border-zinc-900/60 p-6">
        <div className="max-w-[1600px] mx-auto">
          <h2 className="text-xs font-semibold text-zinc-500 uppercase tracking-wider mb-3.5 flex items-center gap-1.5">
            <Users className="w-3.5 h-3.5" /> Select Active Client Relationship
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {clients.length === 0 ? (
              <div className="col-span-4 p-6 rounded-2xl border border-red-500/20 bg-red-500/5 text-red-400 text-sm flex items-center gap-3">
                <span className="w-2 h-2 rounded-full bg-red-500 animate-pulse shrink-0" />
                <span>Could not connect to the wealth advisory backend database. Please ensure the backend server is running at http://127.0.0.1:8000.</span>
              </div>
            ) : (
              clients.map((client) => {
                const isActive = client.client_id === activeClientId;
                const hasAlert = agentState?.client_id === client.client_id && agentState.active_alerts.length > 0;

                return (
                  <button
                    key={client.client_id}
                    onClick={() => setActiveClientId(client.client_id)}
                    className={`flex flex-col text-left p-4 rounded-2xl border transition-all cursor-pointer relative overflow-hidden group ${
                      isActive
                        ? "bg-zinc-900 border-zinc-600/30 shadow-lg"
                        : "bg-zinc-950/40 border-zinc-900 hover:border-zinc-800 hover:bg-zinc-900/10"
                    }`}
                  >
                    {/* Subtle active glow indicator */}
                    {isActive && (
                      <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-zinc-200 via-zinc-400 to-zinc-200" />
                    )}

                    <div className="flex items-start justify-between w-full mb-2">
                      <span className={`text-sm font-bold transition-colors ${isActive ? "text-white" : "text-zinc-300 group-hover:text-white"}`}>
                        {client.name}
                      </span>
                      
                      {/* Urgency Alert badge */}
                      {hasAlert ? (
                        <span className="flex h-2 w-2 relative">
                          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-rose-400 opacity-75"></span>
                          <span className="relative inline-flex rounded-full h-2 w-2 bg-rose-500"></span>
                        </span>
                      ) : (
                        isActive && (
                          <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                        )
                      )}
                    </div>

                    <p className="text-[10px] text-zinc-500 leading-relaxed truncate w-full mb-2">
                      {client.background}
                    </p>

                    <div className="flex items-center gap-2 mt-auto">
                      <span className="text-[9px] px-1.5 py-0.5 rounded bg-zinc-900 text-zinc-400 font-semibold border border-zinc-800">
                        {client.risk_profile}
                      </span>
                      <span className="text-[9px] px-1.5 py-0.5 rounded bg-zinc-900 text-zinc-400 font-semibold border border-zinc-800">
                        {client.esg_focus}
                      </span>
                    </div>
                  </button>
                );
              })
            )}
          </div>
        </div>
      </section>

      {/* Live News Intake Card with simulator */}
      <section className="bg-zinc-900/10 border-b border-zinc-900/60 p-6">
        <div className="max-w-[1600px] mx-auto">
          <div className="flex items-center justify-between gap-4 mb-3.5 flex-wrap">
            <div className="flex items-center gap-2">
              <Newspaper className="w-3.5 h-3.5 text-emerald-400" />
              <h2 className="text-xs font-semibold text-zinc-500 uppercase tracking-wider">Live News Intake</h2>
            </div>
            
            {/* Headline simulator form */}
            <form 
              onSubmit={(e) => {
                e.preventDefault();
                const form = e.currentTarget;
                const fd = new FormData(form);
                const val = fd.get("newsHeadline") as string;
                if (val && val.trim()) {
                  handleSimulateNews(val);
                  form.reset();
                }
              }}
              className="flex items-center gap-2 max-w-lg w-full sm:w-auto"
            >
              <input
                type="text"
                name="newsHeadline"
                placeholder="Simulate/Inject breaking news headline..."
                className="bg-zinc-950 border border-zinc-900 hover:border-zinc-800 rounded-xl px-3 py-1.5 text-xs text-zinc-100 placeholder-zinc-700 outline-none w-full sm:w-80 transition-all font-sans"
              />
              <button
                type="submit"
                className="px-3 py-1.5 bg-emerald-500 hover:bg-emerald-450 text-black font-semibold text-xs rounded-xl cursor-pointer shadow transition-all shrink-0 font-sans"
              >
                Audit News
              </button>
            </form>
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {newsItems.length === 0 ? (
              <div className="p-4 rounded-2xl border border-zinc-800 bg-zinc-950/40 text-sm text-zinc-500">
                No recent news has been ingested yet. The backend news agent will populate this feed automatically.
              </div>
            ) : (
              newsItems.map((item) => (
                <div key={item.id} className="rounded-2xl border border-zinc-800 bg-zinc-950/40 p-4">
                  <div className="flex items-center justify-between gap-2 mb-2">
                    <span className="text-[10px] uppercase tracking-wider text-zinc-500">{item.source || "News"}</span>
                    <span className="text-[10px] text-zinc-600">{item.timestamp ? new Date(item.timestamp).toLocaleString() : "recent"}</span>
                  </div>
                  <p className="text-sm font-semibold text-zinc-200">{item.title}</p>
                  {item.affected_assets ? (
                    <p className="mt-2 text-[11px] text-zinc-500">Affected assets: {item.affected_assets}</p>
                  ) : null}
                  {item.conflict_reason ? (
                    <p className="mt-2 text-[11px] text-amber-400">{item.conflict_reason}</p>
                  ) : null}
                </div>
              ))
            )}
          </div>
        </div>
      </section>

      {/* Main dashboard content */}
      <main className="flex-1 max-w-[1600px] w-full mx-auto p-6 grid grid-cols-1 xl:grid-cols-2 gap-6 items-stretch">
        
        {/* Left Column - CRM DNA & Portfolio Asset Allocation */}
        <div className="flex flex-col gap-6">
          <div className="h-[430px] xl:h-[390px]">
            <ClientDNA state={agentState} onRefresh={loadClientState} />
          </div>
          <div className="flex-1 min-h-[400px]">
            <PortfolioSwap state={agentState} />
          </div>
        </div>

        {/* Right Column - Advisory Narrative Composer & Chat Terminal */}
        <div className="flex flex-col gap-6">
          <div className="flex-1">
            <NarrativeComposer state={agentState} />
          </div>
          <div className="flex-1 min-h-[380px]">
            <ChatTerminal state={agentState} sendTextMessage={sendTextMessage} resetState={resetState} />
          </div>
        </div>

      </main>

      {/* Footer info bar */}
      <footer className="border-t border-zinc-900 py-3.5 px-6 text-center text-[10px] text-zinc-600 bg-zinc-950 flex items-center justify-between">
        <span>© 2026 Chiron Wealth Systems. Client values aligned under bank investment mandates.</span>
        <span className="flex items-center gap-1">
          System Mode: <strong className="text-zinc-500">Active Advisory Engine</strong>
        </span>
      </footer>
    </div>
  );
}
