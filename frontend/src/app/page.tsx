"use client";

import React from "react";
import Link from "next/link";
import { Layers, ShieldAlert, Award, FileSpreadsheet, Mic, ArrowRight, CheckCircle2, AlertCircle } from "lucide-react";

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-300 flex flex-col justify-between antialiased selection:bg-zinc-800 selection:text-white relative overflow-hidden font-sans">
      
      {/* Decorative background glow highlights */}
      <div className="absolute top-[-20%] left-[-10%] w-[500px] h-[500px] rounded-full bg-zinc-700/5 filter blur-[120px] pointer-events-none" />
      <div className="absolute bottom-[-10%] right-[-10%] w-[600px] h-[600px] rounded-full bg-zinc-600/5 filter blur-[150px] pointer-events-none" />

      {/* Header Navigation */}
      <header className="px-8 py-6 flex items-center justify-between border-b border-zinc-900/60 backdrop-blur-md sticky top-0 z-50">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-zinc-100 to-zinc-400 flex items-center justify-center shadow-lg">
            <Layers className="w-4.5 h-4.5 text-black" />
          </div>
          <span className="font-bold text-sm text-zinc-100 tracking-tight">Chiron Advisory</span>
        </div>
        <Link 
          href="/dashboard" 
          className="px-4 py-2 rounded-xl bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 hover:border-zinc-700 text-xs font-semibold text-zinc-300 hover:text-white transition-all cursor-pointer"
        >
          Launch Workbench
        </Link>
      </header>

      {/* Hero Section */}
      <main className="flex-1 max-w-4xl mx-auto px-6 py-20 z-10 flex flex-col items-center">
        
        {/* Chiron Brand Title with Metallic Gradient */}
        <div className="text-center mb-8">
          <h1 className="text-7xl sm:text-8xl md:text-9xl font-extrabold tracking-tighter bg-gradient-to-b from-zinc-50 via-zinc-400 to-zinc-600 bg-clip-text text-transparent drop-shadow-[0_4px_12px_rgba(255,255,255,0.05)] select-none leading-none mb-4">
            Chiron
          </h1>
          <p className="text-xl sm:text-2xl text-zinc-200 max-w-2xl font-bold tracking-tight mb-3">
            Hyper-personalized wealth advisory that scales.
          </p>
          <p className="text-sm sm:text-base text-zinc-500 max-w-xl mx-auto leading-relaxed">
            A values-led compliance co-pilot designed to help relationship managers scale bespoke portfolios without risking bank mandates.
          </p>
        </div>

        {/* CTA Launch Demo button */}
        <div className="mb-20 text-center">
          <Link 
            href="/dashboard"
            className="group inline-flex items-center gap-2 px-8 py-4 rounded-full bg-gradient-to-r from-zinc-100 to-zinc-300 hover:from-white hover:to-zinc-200 text-zinc-950 font-bold text-sm shadow-xl hover:shadow-zinc-300/10 hover:scale-[1.02] transition-all cursor-pointer active:scale-95 border border-white/20"
          >
            Start RM Workbench Demo
            <ArrowRight className="w-4 h-4 text-zinc-950 transition-transform group-hover:translate-x-1" />
          </Link>
        </div>

        <hr className="w-full border-zinc-900 mb-16" />

        {/* The Problem Section - YC Vibe */}
        <section className="w-full mb-16">
          <h2 className="text-xs font-semibold text-zinc-500 uppercase tracking-widest mb-6">The Problem</h2>
          <h3 className="text-2xl sm:text-3xl font-bold text-zinc-100 tracking-tight leading-snug mb-5">
            Relationship managers face a scaling paradox: <br />
            <span className="text-zinc-500">True personalization does not scale.</span>
          </h3>
          
          <div className="space-y-6 text-sm sm:text-base text-zinc-400 leading-relaxed max-w-3xl">
            <p>
              In wealth management, the best relationship managers know their clients inside out. They understand that individual values, specific business context, and career legacies shape how a client wants to invest.
            </p>
            <p>
              But delivering this level of bespoke care is humanly impossible once your client book exceeds a handful of names. RMs are held back by three structural bottlenecks:
            </p>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-4">
              <div className="p-4 bg-zinc-900/40 border border-zinc-900 rounded-xl flex gap-3">
                <AlertCircle className="w-5 h-5 text-rose-500 shrink-0 mt-0.5" />
                <div>
                  <h4 className="text-xs font-bold text-zinc-300 mb-1">Alert Fatigue</h4>
                  <p className="text-xs text-zinc-500">
                    Keeping track of breaking news, governance scandals, and ESG controversies across hundreds of stock holdings manually is a recipe for compliance leaks.
                  </p>
                </div>
              </div>
              
              <div className="p-4 bg-zinc-900/40 border border-zinc-900 rounded-xl flex gap-3">
                <AlertCircle className="w-5 h-5 text-rose-500 shrink-0 mt-0.5" />
                <div>
                  <h4 className="text-xs font-bold text-zinc-300 mb-1">Narrative Bottlenecks</h4>
                  <p className="text-xs text-zinc-500">
                    Drafting a tailored email pitch that respects a client's communication preference (analytical vs. inspiring) takes hours per transaction.
                  </p>
                </div>
              </div>

              <div className="p-4 bg-zinc-900/40 border border-zinc-900 rounded-xl flex gap-3 md:col-span-2">
                <AlertCircle className="w-5 h-5 text-rose-500 shrink-0 mt-0.5" />
                <div>
                  <h4 className="text-xs font-bold text-zinc-300 mb-1">Strict Mandate Constraints</h4>
                  <p className="text-xs text-zinc-500">
                    Every swap proposal must strictly respect the bank's mandate targets (the ±2.0pp drift threshold) and fit the authorized CIO recommendation list. Selecting compliant swaps manually requires complex cross-referencing.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </section>

        <hr className="w-full border-zinc-900 mb-16" />

        {/* The Solution Section - YC Vibe */}
        <section className="w-full mb-16">
          <h2 className="text-xs font-semibold text-zinc-500 uppercase tracking-widest mb-6">The Solution</h2>
          <h3 className="text-2xl sm:text-3xl font-bold text-zinc-100 tracking-tight leading-snug mb-5">
            Meet Chiron: <br />
            <span className="text-zinc-500">A dynamic, values-aligned co-pilot.</span>
          </h3>

          <div className="space-y-6 text-sm sm:text-base text-zinc-400 leading-relaxed max-w-3xl mb-10">
            <p>
              Chiron bridges the gap. By analyzing raw CRM files, it automatically maps each client's ESG boundaries, exclusions, and business background into a structured <strong>Client DNA</strong>. 
            </p>
            <p>
              When global events or bank rebalancing mandates trigger a conflict, Chiron identifies a compliant asset swap in the exact same sector, runs the explainability graph, and writes tailored narrative drafts.
            </p>
            <p>
              **The relationship manager stays in control:** Chiron drafts the strategy and explains the rationale, but the RM reviews, speaks directly with the client, and makes the final trade call.
            </p>
          </div>

          {/* Key pillars list */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
            <div className="p-5 bg-zinc-900/10 border border-zinc-900 rounded-2xl flex gap-3.5 hover:border-zinc-800 transition-colors">
              <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0 mt-0.5" />
              <div>
                <h4 className="text-sm font-bold text-zinc-200 mb-1.5">Explainable LangGraph Logic</h4>
                <p className="text-xs text-zinc-500 leading-relaxed">
                  Every asset proposal runs through an auditable, deterministic node flow. You always know exactly *why* Chiron is suggesting a swap.
                </p>
              </div>
            </div>

            <div className="p-5 bg-zinc-900/10 border border-zinc-900 rounded-2xl flex gap-3.5 hover:border-zinc-800 transition-colors">
              <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0 mt-0.5" />
              <div>
                <h4 className="text-sm font-bold text-zinc-200 mb-1.5">Interactive Client Speech Simulator</h4>
                <p className="text-xs text-zinc-500 leading-relaxed">
                  Engage in a live verbal conversation with the AI-Client directly in Safari. Test scenarios with voice inputs or simulated presets and hear response syntheses immediately.
                </p>
              </div>
            </div>
          </div>
        </section>

        <hr className="w-full border-zinc-900 mb-16" />

        {/* How it Works / Workflow steps */}
        <section className="w-full mb-16">
          <h2 className="text-xs font-semibold text-zinc-500 uppercase tracking-widest mb-8">How Chiron Works</h2>
          
          <div className="relative border-l border-zinc-900 ml-4 space-y-12">
            
            {/* Step 1 */}
            <div className="relative pl-8">
              <div className="absolute -left-[11px] top-1 w-[22px] h-[22px] rounded-full bg-zinc-950 border border-zinc-800 flex items-center justify-center text-[10px] font-bold text-zinc-400">
                1
              </div>
              <h3 className="text-sm font-bold text-zinc-200 mb-1">CRM Meeting Ingestion</h3>
              <p className="text-xs text-zinc-500 leading-relaxed max-w-2xl">
                Chiron reads years of raw RM notes to extract values (e.g. reforestation projects), exclusions (e.g. direct coal power), and risk boundaries.
              </p>
            </div>

            {/* Step 2 */}
            <div className="relative pl-8">
              <div className="absolute -left-[11px] top-1 w-[22px] h-[22px] rounded-full bg-zinc-950 border border-zinc-800 flex items-center justify-center text-[10px] font-bold text-zinc-400">
                2
              </div>
              <h3 className="text-sm font-bold text-zinc-200 mb-1">Live News & Mandate Auditing</h3>
              <p className="text-xs text-zinc-500 leading-relaxed max-w-2xl">
                The co-pilot audits portfolios continuously. It matches stock holdings against global news feeds (FDA recalls, deforesting partners) and flags mandate drift breaches instantly.
              </p>
            </div>

            {/* Step 3 */}
            <div className="relative pl-8">
              <div className="absolute -left-[11px] top-1 w-[22px] h-[22px] rounded-full bg-zinc-950 border border-zinc-800 flex items-center justify-center text-[10px] font-bold text-zinc-400">
                3
              </div>
              <h3 className="text-sm font-bold text-zinc-200 mb-1">Compliant Swap Selection</h3>
              <p className="text-xs text-zinc-500 leading-relaxed max-w-2xl">
                Chiron searches the CIO Buy recommendations for a compliant replacement in the same sector. It ensures the total transaction stays sector-neutral and corrects mandate drift.
              </p>
            </div>

            {/* Step 4 */}
            <div className="relative pl-8">
              <div className="absolute -left-[11px] top-1 w-[22px] h-[22px] rounded-full bg-zinc-950 border border-zinc-800 flex items-center justify-center text-[10px] font-bold text-zinc-400">
                4
              </div>
              <h3 className="text-sm font-bold text-zinc-200 mb-1">Personalized Draft Composer</h3>
              <p className="text-xs text-zinc-500 leading-relaxed max-w-2xl">
                Generates side-by-side communication drafts—precise and numbers-driven, or purpose-led and vision-driven—aligned to the client's communication profile.
              </p>
            </div>

          </div>
        </section>

        {/* Closing CTA */}
        <section className="w-full text-center py-12 bg-zinc-900/10 border border-zinc-900/60 rounded-3xl backdrop-blur-sm relative overflow-hidden">
          <div className="absolute top-0 right-0 w-48 h-48 bg-zinc-500/[0.01] rounded-full filter blur-xl" />
          <h3 className="text-xl sm:text-2xl font-bold text-zinc-100 tracking-tight mb-3">
            Ready to scale your relationship management?
          </h3>
          <p className="text-xs text-zinc-500 max-w-md mx-auto mb-8 leading-relaxed">
            Launch the workbench to interact with the simulated client profiles using your mic or simulated prompt injections.
          </p>
          <Link 
            href="/dashboard"
            className="group inline-flex items-center gap-2 px-8 py-4 rounded-full bg-gradient-to-r from-zinc-100 to-zinc-300 hover:from-white hover:to-zinc-200 text-zinc-950 font-bold text-sm shadow-xl hover:shadow-zinc-300/10 hover:scale-[1.02] transition-all cursor-pointer active:scale-95 border border-white/20"
          >
            Launch Chiron Workbench
            <ArrowRight className="w-4 h-4 text-zinc-950 transition-transform group-hover:translate-x-1" />
          </Link>
        </section>

      </main>

      {/* Footer bar */}
      <footer className="px-8 py-6 border-t border-zinc-900 text-center text-[10px] text-zinc-600 bg-zinc-950 flex items-center justify-between z-10">
        <span>© 2026 Chiron Advisory. Developed for next-generation relationship managers.</span>
        <span className="flex items-center gap-3">
          <span className="flex items-center gap-1.5"><Mic className="w-3.5 h-3.5" /> Speech Synthesis Active</span>
        </span>
      </footer>

    </div>
  );
}
