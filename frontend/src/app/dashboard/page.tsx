"use client";

import React, { useState, useEffect } from "react";
import { useAudioRecorder } from "../../hooks/useAudioRecorder";
import PreparationTab from "../../components/PreparationTab";
import ScheduleTab from "../../components/ScheduleTab";
import NewsTab from "../../components/NewsTab";
import { LayoutDashboard, RefreshCw, Layers, ArrowLeft, Calendar, AlertTriangle, Newspaper } from "lucide-react";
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
  const [activeTab, setActiveTab] = useState<"preparation" | "schedule" | "news">("preparation");

  // Initialize state synchronization hook
  const { agentState, resetState, sendTextMessage, simulateNews } = useAudioRecorder(activeClientId);
  const resolvedActiveClientId = clients.some((client) => client.client_id === activeClientId)
    ? activeClientId
    : clients[0]?.client_id ?? activeClientId;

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
      const res = await fetch(`${API_BASE_URL}/api/news/recent?limit=20`);
      if (res.ok) {
        const data = await res.json();
        setNewsItems(Array.isArray(data) ? data : []);
      }
    } catch (err) {
      console.warn("[Dashboard] Could not load news feed from backend:", err);
    }
  };

  useEffect(() => {
    const timeoutId = window.setTimeout(() => {
      void fetchNews();
    }, 0);

    return () => window.clearTimeout(timeoutId);
  }, []);

  const handleResetSession = async () => {
    await resetState();
  };

  const handleSimulateNews = async (headline: string) => {
    await simulateNews(headline);
    await fetchNews(); // refresh live feed list too
  };

  return (
    <div className="min-h-screen bg-zinc-50 text-zinc-800 flex flex-col antialiased">
      {/* Header bar */}
      <header className="sticky top-0 z-50 bg-white/80 backdrop-blur-md border-b border-zinc-200 px-4 py-4 sm:px-6 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <Link 
            href="/"
            className="p-2 bg-white hover:bg-zinc-50 border border-zinc-200 rounded-xl text-zinc-500 hover:text-zinc-800 transition-colors flex items-center justify-center cursor-pointer shadow-sm"
            title="Return to Chiron Landing Page"
          >
            <ArrowLeft className="w-4 h-4" />
          </Link>
          
          <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-six-red to-six-red-hover flex items-center justify-center shadow-lg">
            <Layers className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight text-zinc-900 flex items-center gap-1.5">
              Chiron <span className="text-[10px] uppercase bg-zinc-100 text-zinc-700 border border-zinc-200 px-1.5 py-0.5 rounded font-mono font-bold tracking-normal">RM Workbench</span>
            </h1>
            <p className="text-[10px] text-zinc-500">Value-Led Client Relationship Co-pilot</p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2 sm:gap-4">
          <button
            onClick={handleResetSession}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold border transition-all cursor-pointer bg-white border-zinc-200 text-zinc-600 hover:text-zinc-800 hover:border-zinc-300 shadow-sm"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Reset Client State
          </button>

          <div className="flex items-center gap-1.5 bg-white border border-zinc-200 rounded-xl px-3 py-1.5 text-xs text-zinc-600 shadow-sm">
            <LayoutDashboard className="w-4 h-4 text-emerald-500" />
            <span>Workspace: <strong>Zurich</strong></span>
          </div>
        </div>
      </header>

      {/* Glassmorphic Tab switcher */}
      <section className="bg-white border-b border-zinc-200 p-3 sm:p-4">
        <div className="max-w-[1600px] mx-auto flex flex-wrap items-center gap-2 sm:gap-4" role="tablist" aria-label="Workbench sections">
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === "preparation"}
            aria-controls="preparation-panel"
            onClick={() => setActiveTab("preparation")}
            className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-bold border transition-all cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-500/60 ${
              activeTab === "preparation"
                ? "bg-zinc-100 border-zinc-200 text-zinc-900 shadow-sm"
                : "bg-transparent border-transparent text-zinc-500 hover:text-zinc-800"
            }`}
          >
            <Calendar className="w-4 h-4 text-emerald-500" />
            <span>Preparation</span>
          </button>

          <button
            type="button"
            role="tab"
            aria-selected={activeTab === "schedule"}
            aria-controls="schedule-panel"
            onClick={() => setActiveTab("schedule")}
            className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-bold border transition-all cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-six-red/60 ${
              activeTab === "schedule"
                ? "bg-zinc-100 border-zinc-200 text-zinc-900 shadow-sm"
                : "bg-transparent border-transparent text-zinc-500 hover:text-zinc-800"
            }`}
          >
            <AlertTriangle className="w-4 h-4 text-six-red" />
            <span>Schedule Appointment</span>
          </button>

          <button
            type="button"
            role="tab"
            aria-selected={activeTab === "news"}
            aria-controls="news-panel"
            onClick={() => setActiveTab("news")}
            className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-bold border transition-all cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-500/60 ${
              activeTab === "news"
                ? "bg-zinc-100 border-zinc-200 text-zinc-900 shadow-sm"
                : "bg-transparent border-transparent text-zinc-500 hover:text-zinc-800"
            }`}
          >
            <Newspaper className="w-4 h-4 text-emerald-500" />
            <span>News Feed</span>
          </button>
        </div>
      </section>

      {/* Main Tab Content */}
      <main className="flex-1 max-w-[1600px] w-full mx-auto p-4 sm:p-6 lg:p-8">
        {activeTab === "preparation" && (
          <div id="preparation-panel" role="tabpanel" tabIndex={0}>
            <PreparationTab
              clients={clients}
              activeClientId={resolvedActiveClientId}
              setActiveClientId={setActiveClientId}
              agentState={agentState}
              newsItems={newsItems}
              sendTextMessage={sendTextMessage}
              resetState={resetState}
            />
          </div>
        )}
        {activeTab === "schedule" && (
          <div id="schedule-panel" role="tabpanel" tabIndex={0}>
            <ScheduleTab
              clients={clients}
              activeClientId={resolvedActiveClientId}
              setActiveClientId={setActiveClientId}
            />
          </div>
        )}
        {activeTab === "news" && (
          <div id="news-panel" role="tabpanel" tabIndex={0}>
            <NewsTab
            newsItems={newsItems}
            handleSimulateNews={handleSimulateNews}
            loading={loading}
            />
          </div>
        )}
      </main>

      {/* Footer info bar */}
      <footer className="border-t border-zinc-200 py-3.5 px-6 text-center text-[10px] text-zinc-500 bg-white flex items-center justify-between">
        <span>© 2026 Chiron Wealth Systems. Client values aligned under bank investment mandates.</span>
        <span className="flex items-center gap-1">
          System Mode: <strong className="text-zinc-600">Active Advisory Engine</strong>
        </span>
      </footer>
    </div>
  );
}
