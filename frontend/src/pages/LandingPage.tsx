import React, { useState } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  BarChart3,
  Camera,
  CheckCircle2,
  Cpu,
  Database,
  Eye,
  FileCheck2,
  Layers,
  MapPin,
  ScanEye,
  ShieldAlert,
  ShieldCheck,
  TrendingDown,
} from "lucide-react";

const LIFECYCLE_STAGES = [
  {
    step: "01",
    title: "Identify Hazard",
    subtitle: "Register high-risk blackspot & baseline photo",
    detail:
      "Authorities log GPS coordinates, road category (NH/SH/Rural), hazard severity, and pre-intervention evidence.",
    badge: "STAGE 1: IDENTIFY",
    status: "Missing 40 km/h speed sign at rural school approach",
    icon: MapPin,
  },
  {
    step: "02",
    title: "Register Intervention",
    subtitle: "Assign corrective countermeasure & authority",
    detail:
      "Record proposed signage, rumble strips, crash barriers, crossings, or lighting with target completion dates.",
    badge: "STAGE 2: REGISTER",
    status: "Assigned to NHAI Tamil Nadu Safety Division",
    icon: Layers,
  },
  {
    step: "03",
    title: "AI Visual Verification",
    subtitle: "Computer vision + human-in-the-loop audit",
    detail:
      "YOLOv8 + OpenCV + optional Gemini Vision inspect after-images, compare before/after frames, and flag uncertainty for human review.",
    badge: "STAGE 3: VERIFY",
    status: "Speed sign detected (0.87 conf) — Human review logged",
    icon: ScanEye,
  },
  {
    step: "04",
    title: "Monitor Condition",
    subtitle: "Track longitudinal wear & trigger alerts",
    detail:
      "Follow-up field inspections preserve historical evidence and automatically raise alerts on damaged, faded, or obstructed assets.",
    badge: "STAGE 4: MONITOR",
    status: "Monsoon inspection flagged bent post → Alert opened",
    icon: AlertTriangle,
  },
  {
    step: "05",
    title: "Measure Effectiveness",
    subtitle: "Evidence-based speed & conflict analysis",
    detail:
      "Compare average speed, 85th percentile speed, and violation rates while separating measured, demo, and unavailable records.",
    badge: "STAGE 5: MEASURE",
    status: "85th percentile speed tracked transparently",
    icon: BarChart3,
  },
  {
    step: "06",
    title: "Accountability Dossier",
    subtitle: "Export audit-ready PDF reports",
    detail:
      "Generate downloadable PDF reports combining original hazard, photographic evidence, AI results, inspection trail, and next action.",
    badge: "STAGE 6: REPORT",
    status: "Audit-ready PDF exported for transport commissioner",
    icon: FileCheck2,
  },
];

export const LandingPage: React.FC = () => {
  const [activeStage, setActiveStage] = useState(0);
  const current = LIFECYCLE_STAGES[activeStage];
  const StageIcon = current.icon;

  return (
    <div className="min-h-screen bg-[#080D18] text-[#F4F7FC]">
      {/* Top Navbar */}
      <header className="sticky top-0 z-40 bg-[#080D18]/90 backdrop-blur-md border-b border-slate-800/80">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-lg bg-[#35D6C5]/15 border border-[#35D6C5]/40 flex items-center justify-center text-[#35D6C5]">
              <ShieldCheck className="w-5 h-5" />
            </div>
            <div>
              <div className="font-display font-bold text-lg tracking-tight">FIXTRACE</div>
              <div className="text-[10px] tracking-widest text-[#94A3B8] uppercase">
                Road Safety Accountability
              </div>
            </div>
          </div>

          <div className="hidden md:flex items-center gap-6 text-sm text-[#94A3B8]">
            <a href="#problem" className="hover:text-[#F4F7FC]">Problem</a>
            <a href="#how-it-works" className="hover:text-[#F4F7FC]">Workflow</a>
            <a href="#ai-capabilities" className="hover:text-[#F4F7FC]">Responsible AI</a>
            <a href="#architecture" className="hover:text-[#F4F7FC]">Architecture</a>
          </div>

          <div className="flex items-center gap-3">
            <Link
              to="/login"
              className="text-sm text-[#94A3B8] hover:text-[#F4F7FC] px-3 py-1.5"
            >
              Sign In
            </Link>
            <Link
              to="/app/dashboard"
              className="px-4 py-2 rounded-lg bg-[#35D6C5] text-[#080D18] font-semibold text-sm hover:bg-[#2bc0b0] transition-colors inline-flex items-center gap-1.5"
            >
              Explore Dashboard
              <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </div>
      </header>

      {/* 1. Hero Section */}
      <section className="relative overflow-hidden border-b border-slate-800/70">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-20 lg:py-28 grid lg:grid-cols-12 gap-12 items-center">
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.45 }}
            className="lg:col-span-7 space-y-6"
          >
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#151F30] border border-slate-700 text-xs text-[#35D6C5] font-medium">
              <ShieldCheck className="w-3.5 h-3.5" />
              IIT Madras Road Safety Hackathon 2027 • Safer Speeds & Pedestrian Safety
            </div>

            <h1 className="font-display text-4xl sm:text-5xl lg:text-6xl font-bold tracking-tight leading-[1.08]">
              Road Safety Doesn&apos;t End When Repairs Begin.
            </h1>

            <p className="text-lg text-[#94A3B8] max-w-2xl leading-relaxed">
              FIXTRACE transforms road-safety interventions into verifiable, continuously monitored
              and accountable infrastructure improvements.
            </p>

            <p className="text-xs uppercase tracking-[0.2em] text-[#35D6C5] font-semibold">
              Every Intervention. Verified. Every Road. Accountable.
            </p>

            <div className="flex flex-wrap gap-3 pt-2">
              <Link
                to="/app/dashboard"
                className="px-6 py-3 rounded-xl bg-[#35D6C5] text-[#080D18] font-semibold text-sm hover:bg-[#2bc0b0] transition-colors inline-flex items-center gap-2"
              >
                Explore Intelligence Dashboard
                <ArrowRight className="w-4 h-4" />
              </Link>
              <a
                href="#how-it-works"
                className="px-6 py-3 rounded-xl bg-[#151F30] border border-slate-700 text-[#F4F7FC] font-semibold text-sm hover:border-[#35D6C5] transition-colors"
              >
                See How It Works
              </a>
            </div>
          </motion.div>

          {/* Mission Control Preview Card */}
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.1 }}
            className="lg:col-span-5 bg-[#101827] border border-slate-800 rounded-2xl p-6 space-y-4 shadow-2xl"
          >
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <span className="text-xs font-semibold uppercase tracking-wider text-[#94A3B8]">
                6 Accountability Questions
              </span>
              <span className="text-[11px] px-2 py-0.5 rounded bg-[#35D6C5]/15 text-[#35D6C5] border border-[#35D6C5]/30">
                Lifecycle Engine
              </span>
            </div>
            <ul className="space-y-3 text-sm">
              {[
                "What was the original road safety problem?",
                "What corrective intervention was proposed?",
                "Was the intervention actually implemented?",
                "Is the infrastructure still in acceptable condition?",
                "Is it producing the intended speed or safety outcome?",
                "Does the location require another inspection or maintenance?",
              ].map((q, idx) => (
                <li key={q} className="flex items-start gap-3">
                  <span className="w-5 h-5 rounded bg-[#151F30] border border-slate-700 text-[11px] font-mono text-[#35D6C5] flex items-center justify-center shrink-0 mt-0.5">
                    {idx + 1}
                  </span>
                  <span className="text-slate-200">{q}</span>
                </li>
              ))}
            </ul>
          </motion.div>
        </div>
      </section>

      {/* 2. Problem Statement & 3. FIXTRACE Solution */}
      <section id="problem" className="max-w-7xl mx-auto px-4 sm:px-6 py-20 grid md:grid-cols-2 gap-8">
        <div className="bg-[#101827] border border-slate-800 rounded-2xl p-8 space-y-4">
          <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[#FF5C68]">
            <ShieldAlert className="w-4 h-4" />
            The Verification Gap
          </div>
          <h2 className="font-display text-2xl font-bold">
            Rectification Without Independent Verification
          </h2>
          <p className="text-sm text-[#94A3B8] leading-relaxed">
            India invests heavily in blackspot rectifications—speed-limit signs, rumble strips,
            chevron boards, crash barriers, zebra crossings, and highway lighting. Yet once work
            orders close, authorities lack an independent system to prove whether assets were
            installed as specified or remained functional after monsoon and freight wear.
          </p>
        </div>

        <div className="bg-[#101827] border border-[#35D6C5]/30 rounded-2xl p-8 space-y-4">
          <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[#35D6C5]">
            <CheckCircle2 className="w-4 h-4" />
            The FIXTRACE Solution
          </div>
          <h2 className="font-display text-2xl font-bold">
            End-to-End Infrastructure Accountability
          </h2>
          <p className="text-sm text-[#94A3B8] leading-relaxed">
            FIXTRACE is not another accident prediction dashboard. It is a closed-loop verification
            and condition monitoring platform combining geospatial tracking, computer vision visual
            auditing, longitudinal inspection histories, maintenance alerts, and evidence-backed
            before-after speed evaluations.
          </p>
        </div>
      </section>

      {/* 4. How the Platform Works + 6. Interactive Intervention Lifecycle */}
      <section id="how-it-works" className="bg-[#101827]/70 border-y border-slate-800/80 py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 space-y-10">
          <div className="max-w-2xl space-y-2">
            <span className="text-xs font-semibold uppercase tracking-wider text-[#35D6C5]">
              Interactive Lifecycle Workflow
            </span>
            <h2 className="font-display text-3xl font-bold">
              Six Stages from Hazard Identification to Audited Report
            </h2>
            <p className="text-sm text-[#94A3B8]">
              Select any stage below to inspect how FIXTRACE maintains an unbroken chain of evidence.
            </p>
          </div>

          <div className="grid lg:grid-cols-12 gap-6 items-start">
            <div className="lg:col-span-5 grid sm:grid-cols-2 lg:grid-cols-1 gap-2.5">
              {LIFECYCLE_STAGES.map((stage, idx) => {
                const active = idx === activeStage;
                return (
                  <button
                    key={stage.step}
                    type="button"
                    onClick={() => setActiveStage(idx)}
                    className={`text-left p-4 rounded-xl border transition-all flex items-center gap-3.5 ${
                      active
                        ? "bg-[#151F30] border-[#35D6C5] shadow-lg"
                        : "bg-[#080D18]/70 border-slate-800 hover:border-slate-700"
                    }`}
                  >
                    <span
                      className={`font-mono text-xs font-bold px-2 py-1 rounded ${
                        active
                          ? "bg-[#35D6C5] text-[#080D18]"
                          : "bg-[#151F30] text-[#94A3B8]"
                      }`}
                    >
                      {stage.step}
                    </span>
                    <div>
                      <div className="text-sm font-semibold text-[#F4F7FC]">{stage.title}</div>
                      <div className="text-xs text-[#94A3B8]">{stage.subtitle}</div>
                    </div>
                  </button>
                );
              })}
            </div>

            <div className="lg:col-span-7 bg-[#151F30] border border-slate-800 rounded-2xl p-8 space-y-6">
              <div className="flex items-center justify-between">
                <span className="px-2.5 py-1 rounded text-[11px] font-semibold tracking-wider bg-[#35D6C5]/15 text-[#35D6C5] border border-[#35D6C5]/30">
                  {current.badge}
                </span>
                <StageIcon className="w-6 h-6 text-[#35D6C5]" />
              </div>
              <div className="space-y-3">
                <h3 className="font-display text-2xl font-bold">{current.title}</h3>
                <p className="text-sm text-[#94A3B8] leading-relaxed">{current.detail}</p>
              </div>
              <div className="bg-[#080D18] border border-slate-800 rounded-xl p-4 flex items-center justify-between gap-4">
                <div>
                  <div className="text-[11px] uppercase tracking-wider text-[#94A3B8]">
                    Sample Lifecycle Record
                  </div>
                  <div className="text-sm font-medium text-[#F4F7FC] mt-0.5">{current.status}</div>
                </div>
                <Link
                  to="/app/verification"
                  className="shrink-0 text-xs font-semibold text-[#35D6C5] hover:underline inline-flex items-center gap-1"
                >
                  Open Module <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 5. AI Capabilities & 7. Road Safety Impact */}
      <section id="ai-capabilities" className="max-w-7xl mx-auto px-4 sm:px-6 py-20 space-y-12">
        <div className="grid md:grid-cols-3 gap-6">
          {[
            {
              icon: Camera,
              title: "Modular CV Pipeline",
              desc: "Combines Ultralytics YOLO with OpenCV geometric, stripe-periodicity, guardrail contour, and luminaire analyzers across 8 priority road assets.",
            },
            {
              icon: Eye,
              title: "Responsible AI Guardrails",
              desc: "Never claims 100% engineering compliance from a photo alone. Reports real confidence scores, viewpoint limitations, and flags human review.",
            },
            {
              icon: TrendingDown,
              title: "Honest Speed Outcomes",
              desc: "Evaluates average speed, 85th percentile speed, and violation rates while separating measured field data from demo or unavailable records.",
            },
          ].map((c) => (
            <div key={c.title} className="bg-[#101827] border border-slate-800 rounded-2xl p-6 space-y-3">
              <div className="w-10 h-10 rounded-lg bg-[#35D6C5]/15 border border-[#35D6C5]/30 flex items-center justify-center text-[#35D6C5]">
                <c.icon className="w-5 h-5" />
              </div>
              <h3 className="font-display text-lg font-semibold">{c.title}</h3>
              <p className="text-sm text-[#94A3B8] leading-relaxed">{c.desc}</p>
            </div>
          ))}
        </div>

        {/* 8. Technology Architecture */}
        <div id="architecture" className="bg-[#101827] border border-slate-800 rounded-2xl p-8 space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <span className="text-xs font-semibold uppercase tracking-wider text-[#4D8DFF]">
                Production Stack
              </span>
              <h2 className="font-display text-2xl font-bold mt-1">
                Modular Full-Stack Infrastructure Architecture
              </h2>
            </div>
            <Link
              to="/app/map"
              className="text-xs font-semibold px-3 py-1.5 rounded-lg bg-[#151F30] border border-slate-700 hover:border-[#35D6C5] text-[#35D6C5]"
            >
              Inspect Live Geospatial Map
            </Link>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4 text-sm">
            {[
              { icon: Activity, label: "Frontend", val: "React 18, TypeScript, Tailwind, Leaflet, Recharts" },
              { icon: Cpu, label: "Backend API", val: "Python FastAPI, Pydantic v2, JWT RBAC, ReportLab PDF" },
              { icon: ScanEye, label: "AI / Vision", val: "OpenCV, Ultralytics YOLO, Pillow, Optional Gemini Vision" },
              { icon: Database, label: "Geospatial DB", val: "PostgreSQL + PostGIS (SQLite fallback in dev)" },
            ].map((item) => (
              <div key={item.label} className="bg-[#151F30] border border-slate-800 rounded-xl p-4 space-y-1.5">
                <div className="flex items-center gap-2 text-xs font-semibold text-[#35D6C5]">
                  <item.icon className="w-4 h-4" />
                  {item.label}
                </div>
                <div className="text-xs text-[#94A3B8] leading-relaxed">{item.val}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 9. CTA Section */}
      <section className="border-t border-slate-800 bg-[#101827]/90 py-16">
        <div className="max-w-4xl mx-auto px-4 text-center space-y-6">
          <h2 className="font-display text-3xl font-bold">
            Audit Every Road Safety Countermeasure with Evidence
          </h2>
          <p className="text-sm text-[#94A3B8]">
            Explore the live dashboard seeded with 12 realistic demonstration scenarios across
            Tamil Nadu highways and rural corridors, or sign in to upload and verify new evidence.
          </p>
          <div className="flex flex-wrap justify-center gap-3">
            <Link
              to="/app/dashboard"
              className="px-6 py-3 rounded-xl bg-[#35D6C5] text-[#080D18] font-semibold text-sm hover:bg-[#2bc0b0]"
            >
              Launch Intelligence Dashboard
            </Link>
            <Link
              to="/login"
              className="px-6 py-3 rounded-xl bg-[#151F30] border border-slate-700 text-[#F4F7FC] font-semibold text-sm hover:border-[#35D6C5]"
            >
              Sign In with Demo Roles
            </Link>
          </div>
        </div>
      </section>

      {/* 10. Footer */}
      <footer className="border-t border-slate-800/80 py-8 text-xs text-[#94A3B8]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div>
            FIXTRACE — AI-Powered Road Safety Intervention Verification Platform • IIT Madras Road Safety Hackathon 2027
          </div>
          <div>All demonstration records are explicitly tagged DEMO DATA.</div>
        </div>
      </footer>
    </div>
  );
};
