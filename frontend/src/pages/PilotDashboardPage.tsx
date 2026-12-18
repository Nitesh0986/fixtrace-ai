import React from "react";
import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  CheckCircle2,
  ClipboardCheck,
  Download,
  Gauge,
  MapPin,
  RefreshCw,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../services/api";
import { DemoTag, StatusBadge } from "../components/StatusBadge";

interface PilotAnalyticsResponse {
  pilot_theme: string;
  contains_demo_data: boolean;
  demo_record_count: number;
  kpis: {
    monitored_locations: number;
    registered_interventions: number;
    verified_implementations: number;
    open_maintenance_alerts: number;
    inspection_completion_rate_pct: number;
    evidence_review_backlog: number;
    available_speed_observations: number;
    measured_speed_observations: number;
  };
  speed_observation_provenance: { source: string; count: number }[];
  data_quality_indicators: {
    metric: string;
    value: number;
    total: number;
    pct: number;
  }[];
  evidence_integrity: {
    total_evidence_files: number;
    flagged_low_quality_images: number;
    exif_gps_present_count: number;
    gps_policy: string;
  };
  deteriorated_or_flagged_sites: {
    code: string;
    title: string;
    location: string;
    status: string;
    verification_status: string;
    is_demo: boolean;
  }[];
}

const PROVENANCE_COLORS: Record<string, string> = {
  measured: "#35C98A",
  demo: "#4D8DFF",
  estimated: "#F5B942",
  unavailable: "#94A3B8",
};

export const PilotDashboardPage: React.FC = () => {
  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ["pilot-analytics"],
    queryFn: async () => (await api.get<PilotAnalyticsResponse>("/api/analytics/pilot")).data,
  });

  const downloadSummaryPdf = () => {
    const base = import.meta.env.VITE_API_URL || "";
    window.open(`${base}/api/reports/export-summary`, "_blank");
  };

  if (isLoading) {
    return (
      <div className="space-y-4 animate-pulse">
        <div className="h-10 w-80 bg-[#151F30] rounded-lg" />
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4, 5, 6, 7, 8].map((n) => (
            <div key={n} className="h-24 bg-[#151F30] border border-slate-800 rounded-xl" />
          ))}
        </div>
      </div>
    );
  }

  if (isError || !data) {
    return (
      <div
        role="alert"
        className="bg-[#151F30] border border-[#FF5C68]/40 rounded-xl p-6 flex items-center justify-between text-xs text-[#FF5C68]"
      >
        <span>Unable to load Pilot Analytics metrics from the backend API.</span>
        <button
          type="button"
          onClick={() => refetch()}
          className="px-3 py-1.5 rounded bg-[#101827] border border-slate-700 text-[#F4F7FC] inline-flex items-center gap-1"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Retry
        </button>
      </div>
    );
  }

  const k = data.kpis;
  const kpiCards = [
    { label: "Monitored Road Locations", value: k.monitored_locations, icon: MapPin, accent: "text-[#35D6C5]" },
    { label: "Registered Interventions", value: k.registered_interventions, icon: ShieldCheck, accent: "text-[#4D8DFF]" },
    { label: "Verified Implementations", value: k.verified_implementations, icon: CheckCircle2, accent: "text-[#35C98A]" },
    { label: "Open Maintenance Alerts", value: k.open_maintenance_alerts, icon: AlertTriangle, accent: "text-[#FF5C68]" },
    {
      label: "Inspection Completion Rate",
      value: `${k.inspection_completion_rate_pct}%`,
      icon: ClipboardCheck,
      accent: "text-[#35D6C5]",
    },
    { label: "Evidence Review Backlog", value: k.evidence_review_backlog, icon: Sparkles, accent: "text-[#F5B942]" },
    {
      label: "Speed Observations (Total)",
      value: k.available_speed_observations,
      icon: Gauge,
      accent: "text-[#4D8DFF]",
    },
    {
      label: "Measured Speed Records",
      value: k.measured_speed_observations,
      icon: Gauge,
      accent: k.measured_speed_observations > 0 ? "text-[#35C98A]" : "text-[#94A3B8]",
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="font-display text-2xl font-bold">Pilot Operations &amp; Evidence Quality Dashboard</h1>
            <DemoTag isDemo={data.contains_demo_data} />
          </div>
          <p className="text-sm text-[#94A3B8]">
            Pilot Scope: <strong className="text-[#F4F7FC]">{data.pilot_theme}</strong> — Live KPIs, review backlog, and evidence quality indicators.
          </p>
        </div>

        <button
          type="button"
          onClick={downloadSummaryPdf}
          className="px-4 py-2 rounded-lg bg-[#35D6C5] text-[#080D18] text-xs font-semibold hover:bg-[#2bc0b0] inline-flex items-center gap-1.5"
        >
          <Download className="w-4 h-4" /> Export Authority Portfolio PDF
        </button>
      </div>

      {/* Pilot KPI Grid */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {kpiCards.map(({ label, value, icon: Icon, accent }) => (
          <div key={label} className="bg-[#151F30] border border-slate-800 rounded-xl p-4 space-y-2">
            <div className="flex items-center justify-between text-xs text-[#94A3B8]">
              <span>{label}</span>
              <Icon className={`w-4 h-4 ${accent}`} />
            </div>
            <div className={`font-display text-2xl font-bold ${accent}`}>{value}</div>
          </div>
        ))}
      </div>

      {/* Data Quality Indicators & Speed Observation Provenance */}
      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 bg-[#151F30] border border-slate-800 rounded-xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold">Pilot Data Quality Indicators</h2>
              <p className="text-[11px] text-[#94A3B8]">
                Measures completeness of field evidence pairs, OpenCV sharpness/light checks, metadata logging, and human sign-off.
              </p>
            </div>
            <DemoTag isDemo={data.contains_demo_data} />
          </div>

          <div className="space-y-3 text-xs">
            {data.data_quality_indicators.map((dq) => (
              <div key={dq.metric} className="space-y-1">
                <div className="flex justify-between">
                  <span className="text-slate-200">{dq.metric}</span>
                  <span className="font-mono text-[#35D6C5]">
                    {dq.value}/{dq.total} ({dq.pct}%)
                  </span>
                </div>
                <div className="h-2 bg-[#080D18] rounded-full overflow-hidden border border-slate-800">
                  <div className="h-full bg-[#35D6C5]" style={{ width: `${Math.min(100, dq.pct)}%` }} />
                </div>
              </div>
            ))}
          </div>

          <div className="bg-[#101827] border border-slate-800 rounded-lg p-3 text-[11px] text-[#94A3B8] space-y-1">
            <div>
              <strong className="text-[#F4F7FC]">Evidence Chain Policy:</strong> {data.evidence_integrity.gps_policy}
            </div>
            <div className="font-mono text-slate-400">
              Evidence Files: {data.evidence_integrity.total_evidence_files} • Low-Quality Flagged:{" "}
              {data.evidence_integrity.flagged_low_quality_images} • Client EXIF GPS Present:{" "}
              {data.evidence_integrity.exif_gps_present_count}
            </div>
          </div>
        </div>

        <div className="lg:col-span-5 bg-[#151F30] border border-slate-800 rounded-xl p-5 space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold">Speed Observation Provenance</h2>
              <p className="text-[11px] text-[#94A3B8]">
                Distinguishes verified field counts from synthetic demo &amp; unavailable gaps.
              </p>
            </div>
            <DemoTag isDemo={data.contains_demo_data} />
          </div>

          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.speed_observation_provenance}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="source" stroke="#94A3B8" fontSize={11} />
                <YAxis stroke="#94A3B8" fontSize={11} allowDecimals={false} />
                <Tooltip contentStyle={{ backgroundColor: "#101827", borderColor: "#334155", color: "#F4F7FC" }} />
                <Bar dataKey="count" name="Period Records" radius={[4, 4, 0, 0]}>
                  {data.speed_observation_provenance.map((entry) => (
                    <Cell key={entry.source} fill={PROVENANCE_COLORS[entry.source] || "#94A3B8"} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Deteriorated / Escalated Corridors */}
      <div className="bg-[#151F30] border border-slate-800 rounded-xl overflow-hidden">
        <div className="px-5 py-3 border-b border-slate-800 flex items-center justify-between">
          <h2 className="text-sm font-semibold">Deteriorated Infrastructure &amp; Review Priorities</h2>
          <span className="text-xs text-[#94A3B8]">{data.deteriorated_or_flagged_sites.length} site(s)</span>
        </div>
        {data.deteriorated_or_flagged_sites.length === 0 ? (
          <div className="p-6 text-xs text-[#94A3B8] text-center">No sites currently flagged as deteriorated or not detected.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#101827] text-[#94A3B8] uppercase text-[11px]">
                <tr>
                  <th className="px-4 py-3">Code</th>
                  <th className="px-4 py-3">Intervention &amp; Location</th>
                  <th className="px-4 py-3">Lifecycle</th>
                  <th className="px-4 py-3">Verification</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {data.deteriorated_or_flagged_sites.map((site) => (
                  <tr key={site.code} className="hover:bg-[#101827]/60">
                    <td className="px-4 py-3 font-mono font-bold text-[#35D6C5]">{site.code}</td>
                    <td className="px-4 py-3">
                      <div className="font-medium text-[#F4F7FC]">{site.title}</div>
                      <div className="text-[11px] text-[#94A3B8]">{site.location}</div>
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge value={site.status} />
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge value={site.verification_status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
