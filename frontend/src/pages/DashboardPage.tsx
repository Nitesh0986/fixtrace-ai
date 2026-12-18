import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { CircleMarker, MapContainer, Popup, TileLayer } from "react-leaflet";
import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  ArrowUpRight,
  Clock,
  Layers,
  MapPin,
  Plus,
  RefreshCw,
  ScanEye,
  Search,
  ShieldAlert,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../services/api";
import { DemoTag, StatusBadge } from "../components/StatusBadge";
import { AssistantPanel } from "../components/AssistantPanel";
import { Button } from "../components/ui/Button";
import { KpiCard, Panel } from "../components/ui/Card";
import { EmptyState } from "../components/ui/EmptyState";
import type { RiskPriorityItem } from "../types";

interface DashboardResponse {
  kpis: {
    registered_locations?: number;
    total_interventions: number;
    completed_interventions: number;
    visually_verified: number;
    pending_verification: number;
    failed_or_uncertain?: number;
    maintenance_alerts: number;
    overdue_inspections: number;
  };
  contains_demo_data: boolean;
  demo_record_count: number;
  locations_options?: { id: number; name: string }[];
  status_distribution: { name: string; value: number }[];
  verification_distribution: { name: string; value: number }[];
  type_distribution: { name: string; value: number }[];
  condition_trends: {
    month: string;
    good: number;
    fair: number;
    deteriorated: number;
    damaged_or_missing: number;
  }[];
  recent_inspections: {
    id: number;
    intervention_id: number;
    intervention_code: string;
    intervention_title: string;
    inspection_date: string;
    condition: string;
    requires_maintenance: boolean;
    notes: string;
    is_demo: boolean;
  }[];
  recent_activity?: {
    id: number;
    action: string;
    entity_type: string;
    entity_id?: string;
    actor: string;
    created_at: string;
  }[];
  pending_reviews?: {
    verification_id: number;
    intervention_id: number;
    intervention_code: string;
    intervention_title: string;
    verification_status: string;
    confidence_score: number;
  }[];
  recent_evidence?: {
    id: number;
    intervention_id: number;
    intervention_code: string | null;
    file_type: string;
    evidence_source: string;
    image_quality_status: string;
    is_demo: boolean;
  }[];
  critical_alerts: {
    id: number;
    intervention_id: number;
    intervention_code: string;
    title: string;
    severity: string;
    status: string;
    alert_type: string;
    is_demo: boolean;
  }[];
  geographic_distribution: {
    id: number;
    code: string;
    title: string;
    location_name: string;
    latitude: number;
    longitude: number;
    status?: string;
    verification_status: string;
    severity: string;
    is_demo: boolean;
  }[];
}

const PIE_COLORS = ["#35C98A", "#4D8DFF", "#F5B942", "#FF5C68", "#35D6C5", "#94A3B8"];

function markerColor(g: DashboardResponse["geographic_distribution"][number]): string {
  if (g.status === "maintenance_required" || g.verification_status === "damaged" || g.severity === "critical") {
    return "#FF5C68";
  }
  if (g.status === "under_inspection") return "#4D8DFF";
  if (g.verification_status === "verified_visually") return "#35C98A";
  return "#F5B942";
}

export const DashboardPage: React.FC = () => {
  const [searchInput, setSearchInput] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [locationFilter, setLocationFilter] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [selectedGeo, setSelectedGeo] = useState<DashboardResponse["geographic_distribution"][number] | null>(null);

  useEffect(() => {
    const t = setTimeout(() => setDebouncedSearch(searchInput), 280);
    return () => clearTimeout(t);
  }, [searchInput]);

  const { data, isLoading, isFetching, isError, refetch } = useQuery({
    queryKey: ["dashboard-analytics", debouncedSearch, locationFilter, dateFrom, dateTo],
    queryFn: async () => {
      const params = new URLSearchParams();
      if (debouncedSearch) params.set("search", debouncedSearch);
      if (locationFilter) params.set("location_id", locationFilter);
      if (dateFrom) params.set("date_from", dateFrom);
      if (dateTo) params.set("date_to", dateTo);
      const q = params.toString();
      return (await api.get<DashboardResponse>(q ? `/api/analytics/dashboard?${q}` : "/api/analytics/dashboard")).data;
    },
  });

  const { data: riskScores } = useQuery({
    queryKey: ["risk-prioritization"],
    queryFn: async () => (await api.get<RiskPriorityItem[]>("/api/analytics/risk-prioritization")).data,
  });

  if (isLoading) {
    return (
      <div className="space-y-6 animate-pulse" role="status" aria-label="Loading dashboard">
        <div className="h-10 w-72 bg-[#111A2B] rounded-lg" />
        <div className="grid grid-cols-2 lg:grid-cols-6 gap-4">
          {Array.from({ length: 6 }).map((_, idx) => (
            <div key={idx} className="h-28 bg-[#111A2B] rounded-xl border border-slate-800" />
          ))}
        </div>
        <div className="grid lg:grid-cols-2 gap-6">
          <div className="h-72 bg-[#111A2B] rounded-xl border border-slate-800" />
          <div className="h-72 bg-[#111A2B] rounded-xl border border-slate-800" />
        </div>
      </div>
    );
  }

  if (isError || !data || !data.kpis) {
    return (
      <div
        role="alert"
        className="bg-[#111A2B] border border-[#FF5C68]/40 rounded-xl p-6 flex flex-wrap items-center justify-between gap-4 text-sm text-[#FF5C68]"
      >
        <span>Unable to load dashboard analytics from the backend API.</span>
        <Button variant="secondary" onClick={() => refetch()} icon={<RefreshCw className="w-3.5 h-3.5" />}>
          Retry
        </Button>
      </div>
    );
  }

  const hasFilters = Boolean(debouncedSearch || locationFilter || dateFrom || dateTo);
  const isEmptyDb = data.kpis.total_interventions === 0 && !hasFilters;

  const kpis = [
    {
      label: "Registered Locations",
      val: data.kpis.registered_locations ?? data.geographic_distribution.length,
      icon: <MapPin className="w-4 h-4" />,
      accent: "text-[#35D6C5]",
      to: "/app/map",
    },
    {
      label: "Total Interventions",
      val: data.kpis.total_interventions,
      icon: <Layers className="w-4 h-4" />,
      accent: "text-[#F4F7FC]",
      to: "/app/interventions",
    },
    {
      label: "Verified Implementations",
      val: data.kpis.visually_verified,
      icon: <ScanEye className="w-4 h-4" />,
      accent: "text-[#35C98A]",
      to: "/app/interventions?verification_status=verified_visually",
    },
    {
      label: "Pending Verifications",
      val: data.kpis.pending_verification,
      icon: <Clock className="w-4 h-4" />,
      accent: "text-[#F5B942]",
      to: "/app/verification",
    },
    {
      label: "Open Maintenance Alerts",
      val: data.kpis.maintenance_alerts,
      icon: <AlertTriangle className="w-4 h-4" />,
      accent: "text-[#FF5C68]",
      to: "/app/alerts",
    },
    {
      label: "Overdue Inspections",
      val: data.kpis.overdue_inspections,
      icon: <ShieldAlert className="w-4 h-4" />,
      accent: "text-[#F5B942]",
      to: "/app/inspections",
    },
  ];

  const mapCenter: [number, number] =
    data.geographic_distribution.length > 0
      ? [data.geographic_distribution[0].latitude, data.geographic_distribution[0].longitude]
      : [12.8231, 80.0442];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="font-display text-2xl font-bold tracking-tight">Intelligence Overview</h1>
            {data.contains_demo_data && (
              <span className="px-2.5 py-0.5 rounded text-[11px] font-semibold bg-[#4D8DFF]/15 text-[#4D8DFF] border border-[#4D8DFF]/30">
                INCLUDES {data.demo_record_count} DEMO DATA RECORDS
              </span>
            )}
          </div>
          <p className="text-sm text-[#94A3B8]">
            Evidence-backed Mission Control across road interventions, verification states, inspection schedules, and spatial status.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <Button
            variant="secondary"
            loading={isFetching}
            onClick={() => refetch()}
            icon={<RefreshCw className="w-3.5 h-3.5" />}
          >
            Refresh
          </Button>
          <Link
            to="/app/interventions"
            className="px-3.5 py-2 rounded-lg bg-[#131D2E] border border-slate-700/80 hover:border-[#35D6C5]/60 text-xs font-semibold inline-flex items-center gap-1.5"
          >
            <Plus className="w-3.5 h-3.5" /> Register Intervention
          </Link>
          <Link
            to="/app/verification"
            className="px-3.5 py-2 rounded-lg bg-[#35D6C5] text-[#070C17] text-xs font-semibold hover:bg-[#2cc4b4] inline-flex items-center gap-1.5"
          >
            AI Verification Center
          </Link>
        </div>
      </div>

      {/* Filters Toolbar */}
      <Panel className="p-3.5 grid sm:grid-cols-2 lg:grid-cols-5 gap-3 text-xs">
        <div className="relative lg:col-span-2">
          <Search className="w-3.5 h-3.5 text-[#94A3B8] absolute left-3 top-2.5" />
          <input
            type="text"
            aria-label="Filter dashboard by road or code"
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            placeholder="Search intervention code, title, or highway..."
            className="w-full bg-[#070C17] border border-slate-700/80 rounded-lg pl-8 pr-3 py-2 text-xs text-[#F4F7FC] focus:outline-none focus:border-[#35D6C5]"
          />
        </div>
        <select
          aria-label="Filter by registered road location"
          value={locationFilter}
          onChange={(e) => setLocationFilter(e.target.value)}
          className="bg-[#070C17] border border-slate-700/80 rounded-lg px-3 py-2 text-xs text-[#F4F7FC]"
        >
          <option value="">All Registered Locations</option>
          {(data.locations_options || []).map((loc) => (
            <option key={loc.id} value={loc.id}>
              {loc.name}
            </option>
          ))}
        </select>
        <input
          type="date"
          aria-label="Filter from date"
          value={dateFrom}
          onChange={(e) => setDateFrom(e.target.value)}
          className="bg-[#070C17] border border-slate-700/80 rounded-lg px-2.5 py-2 text-xs text-[#F4F7FC]"
        />
        <div className="flex gap-2">
          <input
            type="date"
            aria-label="Filter to date"
            value={dateTo}
            onChange={(e) => setDateTo(e.target.value)}
            className="flex-1 min-w-0 bg-[#070C17] border border-slate-700/80 rounded-lg px-2.5 py-2 text-xs text-[#F4F7FC]"
          />
          {hasFilters && (
            <Button
              variant="ghost"
              size="sm"
              onClick={() => {
                setSearchInput("");
                setLocationFilter("");
                setDateFrom("");
                setDateTo("");
              }}
            >
              Clear
            </Button>
          )}
        </div>
      </Panel>

      {/* 6 Clickable KPIs */}
      <div className="grid grid-cols-2 sm:grid-cols-3 xl:grid-cols-6 gap-4">
        {kpis.map((k) => (
          <KpiCard
            key={k.label}
            label={k.label}
            value={k.val}
            icon={k.icon}
            accentClass={k.accent}
            to={k.to}
          />
        ))}
      </div>

      {/* Empty Database Production Onboarding State */}
      {isEmptyDb ? (
        <Panel className="p-8 space-y-6">
          <EmptyState
            icon={<Layers className="w-5 h-5" />}
            title="Production Database Initialized — Zero Records Logged Yet"
            description="FIXTRACE is running in clean Production Mode without synthetic demo records. Register your first hazardous road location and corrective intervention to begin photographic verification and speed telemetry tracking."
            actionLabel="Register First Road Intervention"
            actionTo="/app/interventions"
          />
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
            <Link to="/app/interventions" className="bg-[#0D1524] border border-slate-800 hover:border-[#35D6C5]/60 rounded-xl p-4 space-y-1 transition-colors">
              <div className="font-semibold text-[#35D6C5]">1. Register Road Location</div>
              <div className="text-[#94A3B8]">Log GPS coordinates, hazard severity, and proposed countermeasure.</div>
            </Link>
            <Link to="/app/verification" className="bg-[#0D1524] border border-slate-800 hover:border-[#35D6C5]/60 rounded-xl p-4 space-y-1 transition-colors">
              <div className="font-semibold text-[#35D6C5]">2. Upload Evidence Photo</div>
              <div className="text-[#94A3B8]">Attach before/after JPG or PNG imagery with EXIF privacy stripping.</div>
            </Link>
            <Link to="/app/inspections" className="bg-[#0D1524] border border-slate-800 hover:border-[#35D6C5]/60 rounded-xl p-4 space-y-1 transition-colors">
              <div className="font-semibold text-[#35D6C5]">3. Log Field Inspection</div>
              <div className="text-[#94A3B8]">Record weather, lighting, and physical wear condition logs.</div>
            </Link>
            <Link to="/app/analytics" className="bg-[#0D1524] border border-slate-800 hover:border-[#35D6C5]/60 rounded-xl p-4 space-y-1 transition-colors">
              <div className="font-semibold text-[#35D6C5]">4. Record Speed Observation</div>
              <div className="text-[#94A3B8]">Enter baseline radar counts with control corridor comparisons.</div>
            </Link>
          </div>
        </Panel>
      ) : (
        <>
          {/* Geographic Overview Map + Status Distribution */}
          <div className="grid lg:grid-cols-12 gap-6">
            <Panel className="lg:col-span-7 min-w-0 p-5 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-sm font-semibold">Geographic Corridor Overview</h2>
                  <p className="text-[11px] text-[#94A3B8]">
                    Click any GPS marker to inspect corridor verification state ({data.geographic_distribution.length} sites shown)
                  </p>
                </div>
                <Link to="/app/map" className="text-xs text-[#35D6C5] hover:underline inline-flex items-center gap-1">
                  Full Geospatial View <ArrowUpRight className="w-3.5 h-3.5" />
                </Link>
              </div>

              <div className="h-64 rounded-xl overflow-hidden border border-slate-800 relative z-0">
                <MapContainer center={mapCenter} zoom={8} className="w-full h-full">
                  <TileLayer
                    attribution="&copy; OpenStreetMap contributors"
                    url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                  />
                  {data.geographic_distribution.map((g) => (
                    <CircleMarker
                      key={g.id}
                      center={[g.latitude, g.longitude]}
                      radius={7}
                      pathOptions={{
                        color: markerColor(g),
                        fillColor: markerColor(g),
                        fillOpacity: 0.85,
                        weight: 2,
                      }}
                      eventHandlers={{
                        click: () => setSelectedGeo(g),
                      }}
                    >
                      <Popup>
                        <div className="text-xs space-y-1">
                          <div className="font-mono font-bold text-[#35D6C5]">{g.code}</div>
                          <div className="font-semibold">{g.title}</div>
                          <div className="text-slate-300">{g.location_name}</div>
                        </div>
                      </Popup>
                    </CircleMarker>
                  ))}
                </MapContainer>
              </div>

              {selectedGeo && (
                <div className="bg-[#0B1220] border border-slate-800 rounded-lg px-3.5 py-2.5 flex flex-wrap items-center justify-between gap-2 text-xs">
                  <div>
                    <span className="font-mono font-bold text-[#35D6C5] mr-2">{selectedGeo.code}</span>
                    <span className="font-medium text-[#F4F7FC]">{selectedGeo.location_name}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusBadge value={selectedGeo.verification_status} />
                    <Link
                      to={`/app/verification?interventionId=${selectedGeo.id}`}
                      className="text-[#35D6C5] font-semibold hover:underline"
                    >
                      Open Verification →
                    </Link>
                  </div>
                </div>
              )}
            </Panel>

            <Panel className="lg:col-span-5 min-w-0 p-5 space-y-4">
              <div className="flex items-center justify-between gap-2">
                <div>
                  <h2 className="text-sm font-semibold">Intervention Status Distribution</h2>
                  <p className="text-[11px] text-[#94A3B8]">Provenance: Live DB Registry ({data.kpis.total_interventions} records)</p>
                </div>
                <DemoTag isDemo={data.contains_demo_data} />
              </div>
              {data.status_distribution.length === 0 ? (
                <EmptyState
                  icon={<Layers className="w-4 h-4" />}
                  title="No Status Telemetry"
                  description="Adjust dashboard filters or register interventions."
                  className="h-56"
                />
              ) : (
                <>
                  <div className="h-48">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={data.status_distribution}
                          dataKey="value"
                          nameKey="name"
                          cx="50%"
                          cy="50%"
                          innerRadius={45}
                          outerRadius={74}
                          paddingAngle={3}
                        >
                          {data.status_distribution.map((entry, index) => (
                            <Cell key={entry.name} fill={PIE_COLORS[index % PIE_COLORS.length]} />
                          ))}
                        </Pie>
                        <Tooltip contentStyle={{ backgroundColor: "#0D1524", borderColor: "#334155", color: "#F4F7FC" }} />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                  <div className="grid grid-cols-2 gap-2 text-xs">
                    {data.status_distribution.map((s, idx) => (
                      <div key={s.name} className="flex items-center justify-between bg-[#0B1220] px-2.5 py-1.5 rounded border border-slate-800/80">
                        <span className="flex items-center gap-2 text-[#94A3B8] truncate">
                          <span className="w-2 h-2 rounded-full shrink-0" style={{ backgroundColor: PIE_COLORS[idx % PIE_COLORS.length] }} />
                          {s.name.replace(/_/g, " ")}
                        </span>
                        <span className="font-semibold tabular-nums text-[#F4F7FC]">{s.value}</span>
                      </div>
                    ))}
                  </div>
                </>
              )}
            </Panel>
          </div>

          {/* Trends & Pending Reviews */}
          <div className="grid lg:grid-cols-12 gap-6">
            <Panel className="lg:col-span-7 min-w-0 p-5 space-y-4">
              <div className="flex items-center justify-between gap-2">
                <div>
                  <h2 className="text-sm font-semibold">Infrastructure Condition Trends</h2>
                  <p className="text-[11px] text-[#94A3B8]">Provenance: Longitudinal Inspection Records</p>
                </div>
                <DemoTag isDemo={data.contains_demo_data} />
              </div>
              {data.condition_trends.length === 0 ? (
                <EmptyState
                  icon={<ScanEye className="w-4 h-4" />}
                  title="No Field Inspections Logged"
                  description="Create follow-up inspections to chart infrastructure condition over time."
                  actionLabel="Log Inspection"
                  actionTo="/app/inspections"
                  className="h-56"
                />
              ) : (
                <div className="h-60">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={data.condition_trends}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                      <XAxis dataKey="month" stroke="#94A3B8" fontSize={11} />
                      <YAxis stroke="#94A3B8" fontSize={11} allowDecimals={false} />
                      <Tooltip contentStyle={{ backgroundColor: "#0D1524", borderColor: "#334155", color: "#F4F7FC" }} />
                      <Area type="monotone" dataKey="good" stackId="1" stroke="#35C98A" fill="#35C98A" fillOpacity={0.35} />
                      <Area type="monotone" dataKey="fair" stackId="1" stroke="#4D8DFF" fill="#4D8DFF" fillOpacity={0.35} />
                      <Area type="monotone" dataKey="deteriorated" stackId="1" stroke="#F5B942" fill="#F5B942" fillOpacity={0.35} />
                      <Area type="monotone" dataKey="damaged_or_missing" stackId="1" stroke="#FF5C68" fill="#FF5C68" fillOpacity={0.45} />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              )}
            </Panel>

            <Panel className="lg:col-span-5 min-w-0 p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold">Pending Authority Reviews &amp; Evidence</h2>
                <Link to="/app/verification" className="text-xs text-[#35D6C5] hover:underline">
                  Verify Queue →
                </Link>
              </div>
              <div className="space-y-2 max-h-60 overflow-y-auto pr-1 text-xs">
                {(data.pending_reviews || []).map((pr) => (
                  <Link
                    key={pr.verification_id}
                    to={`/app/verification?interventionId=${pr.intervention_id}`}
                    className="block bg-[#0B1220] border border-slate-800 hover:border-[#F5B942]/50 rounded-lg p-3 transition-colors"
                  >
                    <div className="flex justify-between gap-2">
                      <span className="font-mono font-bold text-[#F5B942]">{pr.intervention_code}</span>
                      <StatusBadge value={pr.verification_status} />
                    </div>
                    <div className="text-[#F4F7FC] font-medium truncate mt-0.5">{pr.intervention_title}</div>
                  </Link>
                ))}
                {(data.recent_evidence || []).slice(0, 3).map((ev) => (
                  <div key={ev.id} className="bg-[#0B1220] border border-slate-800/80 rounded-lg px-3 py-2 flex items-center justify-between gap-2">
                    <span className="text-slate-300 truncate">
                      Evidence #{ev.id} ({ev.intervention_code}) • {ev.file_type}
                    </span>
                    <StatusBadge value={ev.image_quality_status} />
                  </div>
                ))}
                {(data.pending_reviews || []).length === 0 && (data.recent_evidence || []).length === 0 && (
                  <p className="text-[#94A3B8] py-4 text-center">No pending verification reviews or recent uploads.</p>
                )}
              </div>
            </Panel>
          </div>

          {/* Alerts, Inspections & Type Distribution */}
          <div className="grid lg:grid-cols-12 gap-6">
            <Panel className="lg:col-span-4 min-w-0 p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold">Critical &amp; Open Alerts</h2>
                <Link to="/app/alerts" className="text-xs text-[#35D6C5] hover:underline inline-flex items-center gap-1">
                  View All <ArrowUpRight className="w-3 h-3" />
                </Link>
              </div>
              <div className="space-y-2.5">
                {data.critical_alerts.length === 0 ? (
                  <p className="text-xs text-[#94A3B8]">No open maintenance alerts.</p>
                ) : (
                  data.critical_alerts.map((a) => (
                    <div key={a.id} className="bg-[#0B1220] border border-slate-800 rounded-lg p-3 space-y-1.5">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-mono text-xs text-[#35D6C5]">{a.intervention_code}</span>
                        <StatusBadge value={a.severity} />
                      </div>
                      <div className="text-xs font-medium text-[#F4F7FC]">{a.title}</div>
                      <div className="flex items-center justify-between text-[11px] text-[#94A3B8]">
                        <span>{a.alert_type.replace(/_/g, " ")}</span>
                        <DemoTag isDemo={a.is_demo} />
                      </div>
                    </div>
                  ))
                )}
              </div>
            </Panel>

            <Panel className="lg:col-span-4 min-w-0 p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold">Latest Inspections &amp; Audit Activity</h2>
                <Link to="/app/inspections" className="text-xs text-[#35D6C5] hover:underline inline-flex items-center gap-1">
                  Timeline <ArrowUpRight className="w-3 h-3" />
                </Link>
              </div>
              <div className="space-y-2.5 max-h-72 overflow-y-auto pr-1">
                {data.recent_inspections.map((ins) => (
                  <div key={`insp-${ins.id}`} className="bg-[#0B1220] border border-slate-800 rounded-lg p-3 space-y-1">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono text-xs text-[#4D8DFF]">{ins.intervention_code}</span>
                      <StatusBadge value={ins.condition} />
                    </div>
                    <div className="text-xs text-[#F4F7FC] line-clamp-2">{ins.notes || ins.intervention_title}</div>
                    <div className="text-[11px] text-[#94A3B8] flex justify-between">
                      <span>{ins.inspection_date}</span>
                      <DemoTag isDemo={ins.is_demo} />
                    </div>
                  </div>
                ))}
                {(data.recent_activity || []).slice(0, 4).map((act) => (
                  <div key={`act-${act.id}`} className="bg-[#070C17] border border-slate-800/80 rounded-lg px-3 py-2 text-[11px] flex items-center justify-between gap-2">
                    <span className="text-slate-300 truncate">
                      <span className="font-mono text-[#35D6C5] mr-1.5">{act.action}</span>
                      {act.entity_id || act.entity_type}
                    </span>
                    <span className="text-[#94A3B8] shrink-0">{act.actor.split(" ")[0]}</span>
                  </div>
                ))}
              </div>
            </Panel>

            <Panel className="lg:col-span-4 min-w-0 p-5 space-y-3">
              <h2 className="text-sm font-semibold">Interventions by Type</h2>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.type_distribution.slice(0, 6)}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                    <XAxis dataKey="name" stroke="#94A3B8" fontSize={10} tickFormatter={(v) => v.split("_")[0]} />
                    <YAxis stroke="#94A3B8" fontSize={10} allowDecimals={false} />
                    <Tooltip contentStyle={{ backgroundColor: "#0D1524", borderColor: "#334155", color: "#F4F7FC" }} />
                    <Bar dataKey="value" fill="#35D6C5" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Panel>
          </div>

          {/* Risk Prioritization + AI Inspection Assistant */}
          <div className="grid lg:grid-cols-12 gap-6">
            <Panel className="lg:col-span-6 min-w-0 p-5 space-y-3">
              <div>
                <h2 className="text-sm font-semibold">Transparent Maintenance Prioritization</h2>
                <p className="text-[11px] text-[#94A3B8]">
                  Operational rule index (0–100) from severity, road category, condition &amp; overdue status — not an accident probability.
                </p>
              </div>
              <div className="space-y-2 max-h-72 overflow-y-auto pr-1">
                {(riskScores || []).slice(0, 6).map((r) => (
                  <div key={r.intervention_id} className="bg-[#0B1220] border border-slate-800 rounded-lg p-3 flex items-center justify-between gap-3">
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-xs font-semibold text-[#35D6C5]">{r.code}</span>
                        <span className="text-xs font-medium truncate">{r.title}</span>
                      </div>
                      <div className="text-[11px] text-[#94A3B8] truncate">{r.location_name}</div>
                    </div>
                    <div className="text-right shrink-0">
                      <div className="font-display text-lg font-bold tabular-nums text-[#F4F7FC]">{r.priority_score}</div>
                      <div className="text-[10px] text-[#F5B942]">{r.priority_tier}</div>
                    </div>
                  </div>
                ))}
              </div>
            </Panel>

            <div className="lg:col-span-6 min-w-0">
              <AssistantPanel />
            </div>
          </div>
        </>
      )}
    </div>
  );
};
