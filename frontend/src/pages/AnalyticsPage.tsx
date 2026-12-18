import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertCircle, BarChart3, Plus, RefreshCw } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api, getApiErrorMessage } from "../services/api";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import { DemoTag, StatusBadge } from "../components/StatusBadge";
import { Button } from "../components/ui/Button";
import { Panel } from "../components/ui/Card";
import { EmptyState } from "../components/ui/EmptyState";
import type { EffectivenessComparison, Intervention } from "../types";

interface InterventionStatsResponse {
  total: number;
  contains_demo_data?: boolean;
  by_road_category: { category: string; count: number }[];
  by_intervention_type?: { type: string; count: number }[];
  by_severity: { severity: string; count: number }[];
  by_verification_status?: { status: string; value: number }[];
  maintenance_by_status?: { status: string; count: number }[];
  inspection_completion?: { stage: string; count: number }[];
}

const OUTCOME_COLORS = ["#35C98A", "#F5B942", "#FF5C68", "#4D8DFF", "#35D6C5", "#94A3B8"];

export const AnalyticsPage: React.FC = () => {
  const { user } = useAuth();
  const { addToast } = useToast();
  const queryClient = useQueryClient();

  const canLogMeasurement = !!user && ["admin", "authority", "inspector"].includes(user.role);

  const [showAdd, setShowAdd] = useState(false);
  const [interventionId, setInterventionId] = useState<string>("");
  const [period, setPeriod] = useState<"before" | "after">("after");
  const [sourceType, setSourceType] = useState<"measured" | "demo" | "estimated" | "unavailable">("measured");
  const [avgSpeed, setAvgSpeed] = useState("");
  const [medianSpeed, setMedianSpeed] = useState("");
  const [p85Speed, setP85Speed] = useState("");
  const [speedLimit, setSpeedLimit] = useState("40");
  const [violationRate, setViolationRate] = useState("");
  const [vehicleCount, setVehicleCount] = useState("");
  const [accidents, setAccidents] = useState("");
  const [nearMisses, setNearMisses] = useState("");
  const [windowLabel, setWindowLabel] = useState("14-day radar spot survey");
  const [timeOfDay, setTimeOfDay] = useState("07:00-11:00 & 16:00-20:00");
  const [trafficVolumeVph, setTrafficVolumeVph] = useState("");
  const [heavyVehiclePct, setHeavyVehiclePct] = useState("");
  const [weatherCondition, setWeatherCondition] = useState("clear_dry");
  const [enforcementPresent, setEnforcementPresent] = useState("no");
  const [studyDesign, setStudyDesign] = useState("before_after_with_control");
  const [controlSiteName, setControlSiteName] = useState("");
  const [controlAvgSpeed, setControlAvgSpeed] = useState("");

  const {
    data: effData,
    isLoading: effLoading,
    isError: effError,
    refetch: refetchEff,
  } = useQuery({
    queryKey: ["effectiveness-analytics"],
    queryFn: async () =>
      (
        await api.get<{
          comparisons: EffectivenessComparison[];
          data_integrity_notice: string;
        }>("/api/analytics/effectiveness")
      ).data,
  });

  const {
    data: intStats,
    isLoading: statsLoading,
    isError: statsError,
    refetch: refetchStats,
  } = useQuery({
    queryKey: ["intervention-stats-analytics"],
    queryFn: async () =>
      (await api.get<InterventionStatsResponse>("/api/analytics/interventions")).data,
  });

  const { data: interventions = [] } = useQuery({
    queryKey: ["interventions"],
    queryFn: async () => (await api.get<Intervention[]>("/api/interventions")).data,
  });

  const { data: pilotQuality } = useQuery({
    queryKey: ["analytics-pilot-quality"],
    queryFn: async () =>
      (
        await api.get<{
          contains_demo_data: boolean;
          data_quality_indicators: { metric: string; value: number; total: number; pct: number }[];
          speed_observation_provenance: { source: string; count: number }[];
        }>("/api/analytics/pilot")
      ).data,
  });

  const addMutation = useMutation({
    mutationFn: async () => {
      const targetId = Number(interventionId || interventions[0]?.id);
      return (
        await api.post("/api/analytics/effectiveness", {
          intervention_id: targetId,
          period,
          data_source_type: sourceType,
          measurement_window: windowLabel,
          avg_speed_kmh: avgSpeed ? Number(avgSpeed) : null,
          median_speed_kmh: medianSpeed ? Number(medianSpeed) : null,
          p85_speed_kmh: p85Speed ? Number(p85Speed) : null,
          speed_limit_kmh: speedLimit ? Number(speedLimit) : null,
          violation_rate_pct: violationRate ? Number(violationRate) : null,
          vehicle_count: vehicleCount ? Number(vehicleCount) : null,
          time_of_day_window: timeOfDay || null,
          traffic_volume_vph: trafficVolumeVph ? Number(trafficVolumeVph) : null,
          heavy_vehicle_pct: heavyVehiclePct ? Number(heavyVehiclePct) : null,
          weather_condition: weatherCondition || null,
          enforcement_present: enforcementPresent || null,
          study_design: studyDesign || null,
          control_site_name: controlSiteName || null,
          control_avg_speed_kmh: controlAvgSpeed ? Number(controlAvgSpeed) : null,
          accident_count: accidents ? Number(accidents) : null,
          near_miss_count: nearMisses ? Number(nearMisses) : null,
        })
      ).data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["effectiveness-analytics"] });
      setShowAdd(false);
      addToast("Effectiveness observation recorded.", "success");
    },
    onError: (err) => addToast(getApiErrorMessage(err), "error"),
  });

  const comparisons = effData?.comparisons || [];
  const chartData = comparisons
    .filter((c) => c.before?.avg_speed_kmh || c.after?.avg_speed_kmh)
    .map((c) => ({
      code: c.intervention_code,
      beforeAvg: c.before?.avg_speed_kmh ?? 0,
      afterAvg: c.after?.avg_speed_kmh ?? 0,
      beforeP85: c.before?.p85_speed_kmh ?? 0,
      afterP85: c.after?.p85_speed_kmh ?? 0,
    }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold">Program &amp; Speed Effectiveness Analytics</h1>
          <p className="text-sm text-[#94A3B8]">
            Stage 5: Category distribution, verification outcomes, maintenance &amp; inspection trends, and speed observations with explicit provenance.
          </p>
        </div>

        {canLogMeasurement && (
          <Button
            variant="primary"
            onClick={() => setShowAdd(!showAdd)}
            icon={<Plus className="w-4 h-4" />}
          >
            Log Speed / Safety Observation
          </Button>
        )}
      </div>

      {/* Data Integrity Banner */}
      <div className="bg-[#4D8DFF]/10 border border-[#4D8DFF]/30 rounded-xl p-4 flex items-start gap-3 text-xs text-slate-200">
        <AlertCircle className="w-4 h-4 text-[#4D8DFF] shrink-0 mt-0.5" />
        <div>
          <strong className="text-[#4D8DFF]">Data Integrity &amp; Provenance Policy:</strong>{" "}
          {effData?.data_integrity_notice ||
            "Records explicitly distinguish MEASURED field observations from DEMO DATA, ESTIMATED values, and UNAVAILABLE records. No fabricated accident reduction percentages are generated."}
        </div>
      </div>

      {(effError || statsError) && (
        <div
          role="alert"
          className="bg-[#FF5C68]/10 border border-[#FF5C68]/40 rounded-xl p-4 flex items-center justify-between gap-3 text-xs text-[#FF5C68]"
        >
          <span>One or more analytics endpoints failed to load from the backend API.</span>
          <button
            type="button"
            onClick={() => {
              refetchEff();
              refetchStats();
            }}
            className="px-3 py-1.5 rounded bg-[#101827] border border-slate-700 text-[#F4F7FC] inline-flex items-center gap-1"
          >
            <RefreshCw className="w-3.5 h-3.5" /> Retry
          </button>
        </div>
      )}

      {/* Add Observation Form */}
      {showAdd && canLogMeasurement && (
        <div className="bg-[#151F30] border border-slate-800 rounded-xl p-5 space-y-4 text-xs">
          <h2 className="font-semibold text-sm">Record Speed / Conflict Measurement</h2>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              addMutation.mutate();
            }}
            className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3"
          >
            <div>
              <label htmlFor="eff-int" className="block text-[#94A3B8] mb-1">Intervention</label>
              <select
                id="eff-int"
                value={interventionId || interventions[0]?.id || ""}
                onChange={(e) => setInterventionId(e.target.value)}
                className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2.5 py-2"
              >
                {interventions.map((i) => (
                  <option key={i.id} value={i.id}>
                    {i.code} — {i.title}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="eff-period" className="block text-[#94A3B8] mb-1">Period</label>
              <select
                id="eff-period"
                value={period}
                onChange={(e) => setPeriod(e.target.value as "before" | "after")}
                className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2.5 py-2"
              >
                <option value="before">Before Intervention</option>
                <option value="after">After Intervention</option>
              </select>
            </div>

            <div>
              <label htmlFor="eff-source" className="block text-[#94A3B8] mb-1">Data Provenance</label>
              <select
                id="eff-source"
                value={sourceType}
                onChange={(e) =>
                  setSourceType(e.target.value as "measured" | "demo" | "estimated" | "unavailable")
                }
                className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2.5 py-2"
              >
                <option value="measured">Actual Measured Data</option>
                <option value="estimated">Estimated Value</option>
                <option value="demo">Demonstration Data</option>
                <option value="unavailable">Missing / Unavailable</option>
              </select>
            </div>

            <div>
              <label htmlFor="eff-win" className="block text-[#94A3B8] mb-1">Measurement Window</label>
              <input
                id="eff-win"
                value={windowLabel}
                onChange={(e) => setWindowLabel(e.target.value)}
                className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2.5 py-2"
              />
            </div>

            <div>
              <label htmlFor="eff-avg" className="block text-[#94A3B8] mb-1">Mean Speed (km/h)</label>
              <input
                id="eff-avg"
                type="number"
                step="0.1"
                value={avgSpeed}
                onChange={(e) => setAvgSpeed(e.target.value)}
                className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2.5 py-2"
              />
            </div>

            <div>
              <label htmlFor="eff-med" className="block text-[#94A3B8] mb-1">Median Speed (km/h)</label>
              <input
                id="eff-med"
                type="number"
                step="0.1"
                value={medianSpeed}
                onChange={(e) => setMedianSpeed(e.target.value)}
                className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2.5 py-2"
              />
            </div>

            <div>
              <label htmlFor="eff-p85" className="block text-[#94A3B8] mb-1">85th %ile Speed (km/h)</label>
              <input
                id="eff-p85"
                type="number"
                step="0.1"
                value={p85Speed}
                onChange={(e) => setP85Speed(e.target.value)}
                className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2.5 py-2"
              />
            </div>

            <div>
              <label htmlFor="eff-lim" className="block text-[#94A3B8] mb-1">Speed Limit (km/h)</label>
              <input
                id="eff-lim"
                type="number"
                value={speedLimit}
                onChange={(e) => setSpeedLimit(e.target.value)}
                className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2.5 py-2"
              />
            </div>

            <div>
              <label htmlFor="eff-viol" className="block text-[#94A3B8] mb-1">Exceeding Limit (%)</label>
              <input
                id="eff-viol"
                type="number"
                step="0.1"
                value={violationRate}
                onChange={(e) => setViolationRate(e.target.value)}
                className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2.5 py-2"
              />
            </div>

            <div>
              <label htmlFor="eff-vc" className="block text-[#94A3B8] mb-1">Vehicle Count</label>
              <input
                id="eff-vc"
                type="number"
                min={0}
                value={vehicleCount}
                onChange={(e) => setVehicleCount(e.target.value)}
                className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2.5 py-2"
              />
            </div>

            <div>
              <label htmlFor="eff-tod" className="block text-[#94A3B8] mb-1">Time of Day</label>
              <input
                id="eff-tod"
                value={timeOfDay}
                onChange={(e) => setTimeOfDay(e.target.value)}
                className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2.5 py-2"
              />
            </div>

            <div>
              <label htmlFor="eff-vph" className="block text-[#94A3B8] mb-1">Volume (veh/hr)</label>
              <input
                id="eff-vph"
                type="number"
                value={trafficVolumeVph}
                onChange={(e) => setTrafficVolumeVph(e.target.value)}
                className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2.5 py-2"
              />
            </div>

            <div>
              <label htmlFor="eff-hv" className="block text-[#94A3B8] mb-1">Heavy Vehicles (%)</label>
              <input
                id="eff-hv"
                type="number"
                step="0.1"
                value={heavyVehiclePct}
                onChange={(e) => setHeavyVehiclePct(e.target.value)}
                className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2.5 py-2"
              />
            </div>

            <div>
              <label htmlFor="eff-wx" className="block text-[#94A3B8] mb-1">Weather</label>
              <select
                id="eff-wx"
                value={weatherCondition}
                onChange={(e) => setWeatherCondition(e.target.value)}
                className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2.5 py-2"
              >
                <option value="clear_dry">Clear / Dry</option>
                <option value="rain_wet">Rain / Wet</option>
                <option value="fog">Fog</option>
                <option value="unavailable">Unavailable</option>
              </select>
            </div>

            <div>
              <label htmlFor="eff-enf" className="block text-[#94A3B8] mb-1">Enforcement Active</label>
              <select
                id="eff-enf"
                value={enforcementPresent}
                onChange={(e) => setEnforcementPresent(e.target.value)}
                className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2.5 py-2"
              >
                <option value="no">No</option>
                <option value="yes">Yes (Police/Camera)</option>
                <option value="intermittent">Intermittent</option>
                <option value="unavailable">Unavailable</option>
              </select>
            </div>

            <div>
              <label htmlFor="eff-sd" className="block text-[#94A3B8] mb-1">Study Design</label>
              <select
                id="eff-sd"
                value={studyDesign}
                onChange={(e) => setStudyDesign(e.target.value)}
                className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2.5 py-2"
              >
                <option value="before_after_with_control">Before/After + Control</option>
                <option value="simple_before_after">Simple Before/After</option>
                <option value="empirical_bayes_planned">Empirical Bayes (EB)</option>
              </select>
            </div>

            <div>
              <label htmlFor="eff-ctrl" className="block text-[#94A3B8] mb-1">Control Site (opt.)</label>
              <input
                id="eff-ctrl"
                placeholder="Matched corridor name"
                value={controlSiteName}
                onChange={(e) => setControlSiteName(e.target.value)}
                className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2.5 py-2"
              />
            </div>

            <div>
              <label htmlFor="eff-ctrl-spd" className="block text-[#94A3B8] mb-1">Control Mean Speed</label>
              <input
                id="eff-ctrl-spd"
                type="number"
                step="0.1"
                value={controlAvgSpeed}
                onChange={(e) => setControlAvgSpeed(e.target.value)}
                className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2.5 py-2"
              />
            </div>

            <div>
              <label htmlFor="eff-acc" className="block text-[#94A3B8] mb-1">Recorded Accidents</label>
              <input
                id="eff-acc"
                type="number"
                value={accidents}
                onChange={(e) => setAccidents(e.target.value)}
                className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2.5 py-2"
              />
            </div>

            <div>
              <label htmlFor="eff-nm" className="block text-[#94A3B8] mb-1">Near-Miss Records</label>
              <input
                id="eff-nm"
                type="number"
                value={nearMisses}
                onChange={(e) => setNearMisses(e.target.value)}
                className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2.5 py-2"
              />
            </div>

            <div className="sm:col-span-2 flex items-end justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowAdd(false)}
                className="px-4 py-2 rounded-lg bg-[#101827] border border-slate-700"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={addMutation.isPending}
                className="px-4 py-2 rounded-lg bg-[#35D6C5] text-[#080D18] font-semibold"
              >
                Save Measurement
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Program Distribution & Operations Charts */}
      <div className="grid md:grid-cols-2 gap-6">
        <div className="bg-[#151F30] border border-slate-800 rounded-xl p-5 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-semibold">1. Intervention Category Distribution</h2>
              <p className="text-[11px] text-[#94A3B8]">
                Provenance: DB Intervention Registry ({intStats?.total ?? 0} records)
              </p>
            </div>
            <DemoTag isDemo={intStats?.contains_demo_data} />
          </div>
          <div className="h-60">
            {statsLoading ? (
              <div className="h-full flex items-center justify-center text-xs text-[#94A3B8]">Loading chart...</div>
            ) : !(intStats?.by_intervention_type?.length || intStats?.by_road_category?.length) ? (
              <EmptyState
                icon={<BarChart3 className="w-4 h-4" />}
                title="No Interventions Recorded"
                description="Register interventions to populate category breakdowns."
                className="h-full"
              />
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={intStats?.by_intervention_type || intStats?.by_road_category || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                  <XAxis dataKey={intStats?.by_intervention_type ? "type" : "category"} stroke="#94A3B8" fontSize={10} />
                  <YAxis stroke="#94A3B8" fontSize={11} allowDecimals={false} />
                  <Tooltip contentStyle={{ backgroundColor: "#0D1524", borderColor: "#334155", color: "#F4F7FC" }} />
                  <Bar dataKey="count" name="Interventions" fill="#35D6C5" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        <div className="bg-[#151F30] border border-slate-800 rounded-xl p-5 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-semibold">2. Verification Outcomes</h2>
              <p className="text-[11px] text-[#94A3B8]">
                Provenance: AI &amp; Human Review State ({intStats?.total ?? 0} sites)
              </p>
            </div>
            <DemoTag isDemo={intStats?.contains_demo_data} />
          </div>
          <div className="h-60">
            {statsLoading ? (
              <div className="h-full flex items-center justify-center text-xs text-[#94A3B8]">Loading chart...</div>
            ) : !(intStats?.by_verification_status?.length) ? (
              <EmptyState
                icon={<BarChart3 className="w-4 h-4" />}
                title="No Verification Records"
                description="Upload evidence and run AI verification to view outcomes."
                className="h-full"
              />
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={intStats?.by_verification_status || []}
                    dataKey="value"
                    nameKey="status"
                    cx="50%"
                    cy="50%"
                    innerRadius={48}
                    outerRadius={78}
                    paddingAngle={3}
                  >
                    {(intStats?.by_verification_status || []).map((entry, idx) => (
                      <Cell key={entry.status} fill={OUTCOME_COLORS[idx % OUTCOME_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip contentStyle={{ backgroundColor: "#0D1524", borderColor: "#334155", color: "#F4F7FC" }} />
                  <Legend wrapperStyle={{ fontSize: "11px" }} />
                </PieChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        <div className="bg-[#151F30] border border-slate-800 rounded-xl p-5 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-semibold">3. Maintenance Alert Lifecycle</h2>
              <p className="text-[11px] text-[#94A3B8]">Provenance: DB Maintenance Alerts</p>
            </div>
            <DemoTag isDemo={intStats?.contains_demo_data} />
          </div>
          <div className="h-56">
            {!(intStats?.maintenance_by_status?.length) ? (
              <EmptyState
                icon={<BarChart3 className="w-4 h-4" />}
                title="No Alerts Logged"
                description="Maintenance alert lifecycle counts will appear once alerts are generated."
                className="h-full"
              />
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={intStats?.maintenance_by_status || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                  <XAxis dataKey="status" stroke="#94A3B8" fontSize={11} />
                  <YAxis stroke="#94A3B8" fontSize={11} allowDecimals={false} />
                  <Tooltip contentStyle={{ backgroundColor: "#0D1524", borderColor: "#334155", color: "#F4F7FC" }} />
                  <Bar dataKey="count" name="Alerts" fill="#F5B942" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        <div className="bg-[#151F30] border border-slate-800 rounded-xl p-5 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-semibold">4. Inspection Completion Overview</h2>
              <p className="text-[11px] text-[#94A3B8]">Provenance: DB Field Inspections &amp; Due Dates</p>
            </div>
            <DemoTag isDemo={intStats?.contains_demo_data} />
          </div>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={intStats?.inspection_completion || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="stage" stroke="#94A3B8" fontSize={10} />
                <YAxis stroke="#94A3B8" fontSize={11} allowDecimals={false} />
                <Tooltip contentStyle={{ backgroundColor: "#0D1524", borderColor: "#334155", color: "#F4F7FC" }} />
                <Bar dataKey="count" name="Locations" fill="#4D8DFF" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Before vs After Speed Chart */}
      <div className="bg-[#151F30] border border-slate-800 rounded-xl p-5 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <div className="flex items-center gap-2">
              <BarChart3 className="w-4 h-4 text-[#35D6C5]" />
              <h2 className="text-sm font-semibold">Before vs. After Speed Observations (km/h)</h2>
            </div>
            <p className="text-[11px] text-[#94A3B8]">
              Provenance: Paired Speed Surveys ({comparisons.length} corridor comparison(s) — see table below for period &amp; source provenance)
            </p>
          </div>
          <DemoTag isDemo={comparisons.some((c) => c.is_demo)} />
        </div>

        {effLoading ? (
          <div className="h-64 flex items-center justify-center text-xs text-[#94A3B8]">Loading speed data...</div>
        ) : chartData.length === 0 ? (
          <EmptyState
            icon={<BarChart3 className="w-5 h-5" />}
            title="No Before/After Speed Observations Available"
            description="No speed radar or spot survey measurements are currently stored. Record baseline and post-intervention speed surveys with sample size and confounder metadata to compare Mean, Median, and 85th Percentile speeds."
            actionLabel={canLogMeasurement ? "Record Speed Observation" : undefined}
            onAction={canLogMeasurement ? () => setShowAdd(true) : undefined}
          />
        ) : (
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="code" stroke="#94A3B8" fontSize={12} />
                <YAxis stroke="#94A3B8" fontSize={12} unit=" km/h" />
                <Tooltip contentStyle={{ backgroundColor: "#101827", borderColor: "#334155", color: "#F4F7FC" }} />
                <Legend />
                <Bar dataKey="beforeAvg" name="Before Avg Speed" fill="#FF5C68" radius={[4, 4, 0, 0]} />
                <Bar dataKey="afterAvg" name="After Avg Speed" fill="#35C98A" radius={[4, 4, 0, 0]} />
                <Bar dataKey="beforeP85" name="Before 85th %ile" fill="#F5B942" radius={[4, 4, 0, 0]} />
                <Bar dataKey="afterP85" name="After 85th %ile" fill="#35D6C5" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* Before vs After Speed Distribution (when speed_distribution bins exist) */}
      {(() => {
        const distSite = comparisons.find(
          (c) => c.before?.speed_distribution && c.after?.speed_distribution
        );
        if (!distSite || !distSite.before?.speed_distribution || !distSite.after?.speed_distribution) {
          return null;
        }
        const b = distSite.before.speed_distribution;
        const a = distSite.after.speed_distribution;
        const distData = [
          { bin: "Under Limit", beforePct: b.under_limit_pct ?? 0, afterPct: a.under_limit_pct ?? 0 },
          { bin: "+0 to +10 km/h", beforePct: b.limit_to_plus10_pct ?? 0, afterPct: a.limit_to_plus10_pct ?? 0 },
          { bin: "+10 to +20 km/h", beforePct: b.plus10_to_plus20_pct ?? 0, afterPct: a.plus10_to_plus20_pct ?? 0 },
          { bin: "> +20 km/h", beforePct: b.over_plus20_pct ?? 0, afterPct: a.over_plus20_pct ?? 0 },
        ];
        return (
          <div className="bg-[#151F30] border border-slate-800 rounded-xl p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-sm font-semibold">
                  Before/After Speed Distribution ({distSite.intervention_code})
                </h2>
                <p className="text-[11px] text-[#94A3B8]">
                  Share of observed vehicles across posted speed-limit compliance bins (Source:{" "}
                  {(distSite.after.data_source_type || "demo").toUpperCase()})
                </p>
              </div>
              <DemoTag isDemo={distSite.is_demo} />
            </div>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={distData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                  <XAxis dataKey="bin" stroke="#94A3B8" fontSize={11} />
                  <YAxis stroke="#94A3B8" fontSize={11} unit="%" />
                  <Tooltip contentStyle={{ backgroundColor: "#101827", borderColor: "#334155", color: "#F4F7FC" }} />
                  <Legend />
                  <Bar dataKey="beforePct" name="Before (%)" fill="#FF5C68" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="afterPct" name="After (%)" fill="#35C98A" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        );
      })()}

      {/* 6. Detailed Comparison Table */}
      <div className="bg-[#151F30] border border-slate-800 rounded-xl overflow-hidden">
        <div className="px-5 py-3 border-b border-slate-800 flex items-center justify-between text-sm font-semibold">
          <span>6. Before-and-After Site Effectiveness Telemetry</span>
          <span className="text-xs font-normal text-[#94A3B8]">{comparisons.length} corridor(s)</span>
        </div>
        {comparisons.length === 0 ? (
          <div className="p-6">
            <EmptyState
              icon={<BarChart3 className="w-5 h-5" />}
              title="No Effectiveness Comparisons Logged"
              description="Record before and after speed surveys for registered interventions to populate site comparisons."
              actionLabel={canLogMeasurement ? "Record Speed Observation" : undefined}
              onAction={canLogMeasurement ? () => setShowAdd(true) : undefined}
            />
          </div>
        ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#101827] text-[#94A3B8] uppercase text-[11px]">
              <tr>
                <th className="px-4 py-3">Intervention &amp; Context</th>
                <th className="px-4 py-3">Data Type</th>
                <th className="px-4 py-3">Mean / Median (km/h)</th>
                <th className="px-4 py-3">85th %ile Speed</th>
                <th className="px-4 py-3">Violation % / Vehicles</th>
                <th className="px-4 py-3">Accidents / Near-Miss</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {comparisons.map((c) => {
                const src = c.after?.data_source_type || c.before?.data_source_type || "unavailable";
                const ctx = c.after || c.before;
                return (
                  <tr key={c.intervention_id} className="hover:bg-[#101827]/60">
                    <td className="px-4 py-3">
                      <div className="font-mono font-bold text-[#35D6C5]">{c.intervention_code}</div>
                      <div className="text-[#F4F7FC] font-medium">{c.intervention_title}</div>
                      <div className="text-[11px] text-[#94A3B8]">{c.location_name}</div>
                      {(c.before?.measurement_window || c.after?.measurement_window) && (
                        <div className="text-[10px] text-slate-400 mt-0.5">
                          Window: {c.before?.measurement_window || "—"} → {c.after?.measurement_window || "—"}
                        </div>
                      )}
                      {ctx && (
                        <div className="flex flex-wrap gap-1 mt-1 text-[10px] text-slate-400">
                          {ctx.study_design && (
                            <span className="px-1.5 py-0.5 rounded bg-[#080D18] border border-slate-800">
                              {ctx.study_design.replace(/_/g, " ")}
                            </span>
                          )}
                          {ctx.weather_condition && (
                            <span className="px-1.5 py-0.5 rounded bg-[#080D18] border border-slate-800">
                              Wx: {ctx.weather_condition}
                            </span>
                          )}
                          {ctx.enforcement_present && (
                            <span className="px-1.5 py-0.5 rounded bg-[#080D18] border border-slate-800">
                              Enf: {ctx.enforcement_present}
                            </span>
                          )}
                        </div>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge value={src} />
                    </td>
                    <td className="px-4 py-3 font-mono">
                      <div>
                        Mean: {c.before?.avg_speed_kmh ?? "N/A"} → {c.after?.avg_speed_kmh ?? "N/A"} km/h
                      </div>
                      <div className="text-[11px] text-[#94A3B8]">
                        Med: {c.before?.median_speed_kmh ?? "N/A"} → {c.after?.median_speed_kmh ?? "N/A"} km/h
                      </div>
                      {c.deltas?.avg_speed_delta_kmh != null && (
                        <span className="block text-[11px] text-[#35C98A]">
                          Δ {c.deltas.avg_speed_delta_kmh} km/h
                          {c.deltas?.control_adjusted_did_avg_kmh != null &&
                            ` (DiD vs control: ${c.deltas.control_adjusted_did_avg_kmh} km/h)`}
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3 font-mono">
                      {c.before?.p85_speed_kmh ?? "N/A"} → {c.after?.p85_speed_kmh ?? "N/A"} km/h
                      {c.deltas?.p85_speed_delta_kmh != null && (
                        <span className="block text-[11px] text-[#35D6C5]">
                          Δ {c.deltas.p85_speed_delta_kmh} km/h
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3 font-mono">
                      <div>
                        {c.before?.violation_rate_pct != null ? `${c.before.violation_rate_pct}%` : "N/A"} →{" "}
                        {c.after?.violation_rate_pct != null ? `${c.after.violation_rate_pct}%` : "N/A"}
                      </div>
                      <div className="text-[10px] text-[#94A3B8]">
                        n = {c.before?.vehicle_count ?? c.before?.sample_size ?? "N/A"} →{" "}
                        {c.after?.vehicle_count ?? c.after?.sample_size ?? "N/A"}
                      </div>
                    </td>
                    <td className="px-4 py-3 font-mono">
                      {c.before ? `${c.before.accident_count ?? "N/A"} / ${c.before.near_miss_count ?? "N/A"}` : "N/A"} →{" "}
                      {c.after ? `${c.after.accident_count ?? "N/A"} / ${c.after.near_miss_count ?? "N/A"}` : "N/A"}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        )}
      </div>

      {/* 7. Data Quality & Provenance Summary */}
      {pilotQuality && (
        <Panel className="p-5 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-semibold">7. Data Quality &amp; Provenance Audit</h2>
              <p className="text-[11px] text-[#94A3B8]">
                Provenance: Live DB Telemetry &amp; Automated Evidence Checks
              </p>
            </div>
            <DemoTag isDemo={pilotQuality.contains_demo_data} />
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
            {pilotQuality.data_quality_indicators.map((dq) => (
              <div key={dq.metric} className="bg-[#0B1220] border border-slate-800 rounded-lg p-3 space-y-1.5">
                <div className="text-[#94A3B8] text-[11px]">{dq.metric}</div>
                <div className="font-display text-lg font-bold tabular-nums text-[#35D6C5]">
                  {dq.pct}%{" "}
                  <span className="text-[11px] font-mono text-[#94A3B8] font-normal">
                    ({dq.value}/{dq.total})
                  </span>
                </div>
              </div>
            ))}
          </div>
        </Panel>
      )}

      {/* Methodological Confounders & Limitations */}
      <div className="bg-[#151F30] border border-slate-800 rounded-xl p-5 space-y-2 text-xs">
        <h3 className="font-semibold text-[#F5B942]">
          Speed &amp; Road Safety Outcome Evaluation Limitations
        </h3>
        <ul className="list-disc pl-5 space-y-1 text-[#94A3B8] leading-relaxed">
          <li>
            <strong>External Confounders:</strong> Observed vehicle speeds vary with hourly traffic volume, heavy-truck mix, monsoon surface wetness, festival travel surges, and police enforcement presence.
          </li>
          <li>
            <strong>Regression-to-Mean Bias:</strong> Sites chosen after a short-term crash spike may show natural variance even without physical engineering changes; multi-year Empirical Bayes analysis is required before claiming crash reduction percentages.
          </li>
          <li>
            <strong>Provenance Separation:</strong> Only records tagged <code className="text-[#35C98A]">MEASURED</code> represent field radar/pneumatic counts; <code className="text-[#4D8DFF]">DEMO DATA</code> records are synthetic hackathon fixtures.
          </li>
        </ul>
      </div>
    </div>
  );
};
