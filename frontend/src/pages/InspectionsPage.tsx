import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Calendar, ClipboardCheck, MapPin, Plus } from "lucide-react";
import { api, getApiErrorMessage, resolveImageUrl } from "../services/api";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import { DemoTag, StatusBadge } from "../components/StatusBadge";
import { EmptyState } from "../components/ui/EmptyState";
import type { Inspection, Intervention } from "../types";

export const InspectionsPage: React.FC = () => {
  const { canEdit } = useAuth();
  const { addToast } = useToast();
  const queryClient = useQueryClient();

  const [filterInterventionId, setFilterInterventionId] = useState<string>("");
  const [interventionId, setInterventionId] = useState<string>("");
  const [inspectionDate, setInspectionDate] = useState<string>(
    new Date().toISOString().slice(0, 10)
  );
  const [condition, setCondition] = useState("good");
  const [notes, setNotes] = useState("");
  const [findings, setFindings] = useState("");
  const [requiresMaintenance, setRequiresMaintenance] = useState(false);
  const [photo, setPhoto] = useState<File | null>(null);
  const [weatherCondition, setWeatherCondition] = useState("clear");
  const [lightingCondition, setLightingCondition] = useState("daylight");
  const [roadCondition, setRoadCondition] = useState("good_dry");
  const [imageQuality, setImageQuality] = useState("clear_usable");
  const [evidenceProvenance, setEvidenceProvenance] = useState("field_inspector_capture");
  const [pedestrianActivity, setPedestrianActivity] = useState("unavailable");
  const [trafficVolumeVpd, setTrafficVolumeVpd] = useState("");
  const [latOverride, setLatOverride] = useState("");
  const [lonOverride, setLonOverride] = useState("");

  const { data: interventions = [] } = useQuery({
    queryKey: ["interventions"],
    queryFn: async () => (await api.get<Intervention[]>("/api/interventions")).data,
  });

  const { data: inspections = [], isLoading, isError } = useQuery({
    queryKey: ["inspections", filterInterventionId],
    queryFn: async () => {
      const q = filterInterventionId ? `?intervention_id=${filterInterventionId}` : "";
      return (await api.get<Inspection[]>(`/api/inspections${q}`)).data;
    },
  });

  const createMutation = useMutation({
    mutationFn: async () => {
      const targetId = Number(interventionId || interventions[0]?.id);
      if (!targetId) throw new Error("Select an intervention first.");

      let evidenceFileId: number | null = null;
      if (photo) {
        const fd = new FormData();
        fd.append("intervention_id", String(targetId));
        fd.append("file_type", "inspection");
        fd.append("evidence_source", evidenceProvenance);
        fd.append("weather_condition", weatherCondition);
        fd.append("lighting_condition", lightingCondition);
        fd.append("file", photo);
        const ev = (
          await api.post<{ id: number }>("/api/evidence/upload", fd, {
            headers: { "Content-Type": "multipart/form-data" },
          })
        ).data;
        evidenceFileId = ev.id;
      }

      return (
        await api.post<Inspection>("/api/inspections", {
          intervention_id: targetId,
          inspection_date: inspectionDate,
          latitude: latOverride ? Number(latOverride) : null,
          longitude: lonOverride ? Number(lonOverride) : null,
          condition,
          notes,
          findings,
          weather_condition: weatherCondition,
          lighting_condition: lightingCondition,
          road_condition: roadCondition,
          image_quality: photo ? imageQuality : "no_photo",
          evidence_provenance: evidenceProvenance,
          pedestrian_activity: pedestrianActivity,
          traffic_volume_vpd: trafficVolumeVpd ? Number(trafficVolumeVpd) : null,
          requires_maintenance:
            requiresMaintenance || ["damaged", "missing", "deteriorated", "obstructed"].includes(condition),
          evidence_file_id: evidenceFileId,
        })
      ).data;
    },
    onSuccess: (created) => {
      queryClient.invalidateQueries({ queryKey: ["inspections"] });
      queryClient.invalidateQueries({ queryKey: ["alerts"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-analytics"] });
      setNotes("");
      setFindings("");
      setPhoto(null);
      addToast(
        created.requires_maintenance
          ? "Inspection logged & maintenance alert generated automatically."
          : "Field inspection recorded in timeline.",
        created.requires_maintenance ? "warning" : "success"
      );
    },
    onError: (err) => addToast(getApiErrorMessage(err), "error"),
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold">Inspection Management & History</h1>
          <p className="text-sm text-[#94A3B8]">
            Stage 4: Log longitudinal condition inspections without overwriting historical evidence.
          </p>
        </div>

        <select
          value={filterInterventionId}
          onChange={(e) => setFilterInterventionId(e.target.value)}
          className="bg-[#151F30] border border-slate-700 rounded-lg px-3 py-2 text-xs"
        >
          <option value="">All Interventions Timeline</option>
          {interventions.map((i) => (
            <option key={i.id} value={i.id}>
              {i.code} — {i.title}
            </option>
          ))}
        </select>
      </div>

      <div className="grid lg:grid-cols-12 gap-6 items-start">
        {/* Create Inspection Form */}
        <div className="lg:col-span-4 bg-[#151F30] border border-slate-800 rounded-xl p-5 space-y-4 text-xs">
          <div className="flex items-center gap-2 font-semibold text-sm text-[#F4F7FC]">
            <Plus className="w-4 h-4 text-[#35D6C5]" /> Log Field Inspection
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              createMutation.mutate();
            }}
            className="space-y-3"
          >
            <div>
              <label className="block text-[#94A3B8] mb-1">Intervention</label>
              <select
                value={interventionId || interventions[0]?.id || ""}
                onChange={(e) => setInterventionId(e.target.value)}
                className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-3 py-2"
              >
                {interventions.map((i) => (
                  <option key={i.id} value={i.id}>
                    {i.code} — {i.title}
                  </option>
                ))}
              </select>
            </div>

            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-[#94A3B8] mb-1">Inspection Date</label>
                <input
                  type="date"
                  value={inspectionDate}
                  onChange={(e) => setInspectionDate(e.target.value)}
                  className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2.5 py-2"
                />
              </div>
              <div>
                <label className="block text-[#94A3B8] mb-1">Observed Condition</label>
                <select
                  value={condition}
                  onChange={(e) => setCondition(e.target.value)}
                  className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2.5 py-2"
                >
                  <option value="good">Good</option>
                  <option value="fair">Fair</option>
                  <option value="deteriorated">Deteriorated</option>
                  <option value="damaged">Damaged</option>
                  <option value="missing">Missing</option>
                  <option value="obstructed">Obstructed</option>
                </select>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-[#94A3B8] mb-1">Weather</label>
                <select
                  value={weatherCondition}
                  onChange={(e) => setWeatherCondition(e.target.value)}
                  className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2 py-1.5"
                >
                  <option value="clear">Clear</option>
                  <option value="overcast">Overcast</option>
                  <option value="rain">Rain / Wet</option>
                  <option value="fog">Fog / Haze</option>
                  <option value="unavailable">Unavailable</option>
                </select>
              </div>
              <div>
                <label className="block text-[#94A3B8] mb-1">Lighting</label>
                <select
                  value={lightingCondition}
                  onChange={(e) => setLightingCondition(e.target.value)}
                  className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2 py-1.5"
                >
                  <option value="daylight">Daylight</option>
                  <option value="dusk">Dusk / Dawn</option>
                  <option value="night">Night</option>
                  <option value="artificial_streetlight">Streetlight Lit</option>
                  <option value="unavailable">Unavailable</option>
                </select>
              </div>
              <div>
                <label className="block text-[#94A3B8] mb-1">Road Condition</label>
                <select
                  value={roadCondition}
                  onChange={(e) => setRoadCondition(e.target.value)}
                  className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2 py-1.5"
                >
                  <option value="good_dry">Good / Dry</option>
                  <option value="wet_slippery">Wet / Slippery</option>
                  <option value="potholed_rutted">Potholed / Rutted</option>
                  <option value="under_repair">Under Repair</option>
                  <option value="unavailable">Unavailable</option>
                </select>
              </div>
              <div>
                <label className="block text-[#94A3B8] mb-1">Pedestrian Activity</label>
                <select
                  value={pedestrianActivity}
                  onChange={(e) => setPedestrianActivity(e.target.value)}
                  className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2 py-1.5"
                >
                  <option value="unavailable">Unavailable</option>
                  <option value="low">Low</option>
                  <option value="moderate">Moderate</option>
                  <option value="high">High (School/Market)</option>
                </select>
              </div>
              <div>
                <label className="block text-[#94A3B8] mb-1">Evidence Provenance</label>
                <select
                  value={evidenceProvenance}
                  onChange={(e) => setEvidenceProvenance(e.target.value)}
                  className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2 py-1.5"
                >
                  <option value="field_inspector_capture">Field Inspector</option>
                  <option value="authority_audit">Authority Audit</option>
                  <option value="mobile_citizen_verified">Citizen Verified</option>
                </select>
              </div>
              <div>
                <label className="block text-[#94A3B8] mb-1">Traffic Vol (VPD, opt.)</label>
                <input
                  type="number"
                  min={0}
                  placeholder="Unavailable"
                  value={trafficVolumeVpd}
                  onChange={(e) => setTrafficVolumeVpd(e.target.value)}
                  className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2 py-1.5"
                />
              </div>
              <div>
                <label className="block text-[#94A3B8] mb-1">GPS Lat (opt.)</label>
                <input
                  type="number"
                  step="0.0001"
                  placeholder="Site default"
                  value={latOverride}
                  onChange={(e) => setLatOverride(e.target.value)}
                  className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2 py-1.5"
                />
              </div>
              <div>
                <label className="block text-[#94A3B8] mb-1">GPS Lon (opt.)</label>
                <input
                  type="number"
                  step="0.0001"
                  placeholder="Site default"
                  value={lonOverride}
                  onChange={(e) => setLonOverride(e.target.value)}
                  className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2 py-1.5"
                />
              </div>
            </div>

            {photo && (
              <div>
                <label className="block text-[#94A3B8] mb-1">Reported Image Quality</label>
                <select
                  value={imageQuality}
                  onChange={(e) => setImageQuality(e.target.value)}
                  className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2.5 py-1.5"
                >
                  <option value="clear_usable">Clear &amp; Usable</option>
                  <option value="low_light">Low Light</option>
                  <option value="blurry">Blurry / Motion</option>
                  <option value="partially_obstructed">Partially Obstructed</option>
                </select>
              </div>
            )}

            <div>
              <label className="block text-[#94A3B8] mb-1">Inspector Notes</label>
              <textarea
                rows={3}
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Describe sign legibility, structural stability, or wear..."
                className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-3 py-2"
              />
            </div>

            <div>
              <label className="block text-[#94A3B8] mb-1">Upload Inspection Photo (Optional)</label>
              <input
                type="file"
                accept=".jpg,.jpeg,.png"
                onChange={(e) => setPhoto(e.target.files?.[0] || null)}
                className="w-full text-[11px] text-slate-300 file:mr-2 file:py-1.5 file:px-3 file:rounded file:border-0 file:bg-[#101827] file:text-[#35D6C5]"
              />
            </div>

            <label className="flex items-center gap-2 text-slate-300">
              <input
                type="checkbox"
                checked={requiresMaintenance}
                onChange={(e) => setRequiresMaintenance(e.target.checked)}
                className="accent-[#35D6C5]"
              />
              Trigger Maintenance Alert Immediately
            </label>

            <button
              type="submit"
              disabled={!canEdit || createMutation.isPending}
              className="w-full py-2.5 rounded-lg bg-[#35D6C5] text-[#080D18] font-semibold hover:bg-[#2bc0b0] disabled:opacity-40"
            >
              {createMutation.isPending ? "Recording..." : "Save Inspection Record"}
            </button>
          </form>
        </div>

        {/* Chronological Timeline */}
        <div className="lg:col-span-8 bg-[#151F30] border border-slate-800 rounded-xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold flex items-center gap-2">
              <ClipboardCheck className="w-4 h-4 text-[#35D6C5]" /> Chronological Inspection Timeline
            </h2>
            <span className="text-xs text-[#94A3B8]">{inspections.length} inspection(s)</span>
          </div>

          {isError ? (
            <div className="text-xs text-[#FF5C68] py-8 text-center">
              Failed to load inspection history from the backend API.
            </div>
          ) : isLoading ? (
            <div className="text-xs text-[#94A3B8] py-8 text-center">Loading inspection timeline...</div>
          ) : inspections.length === 0 ? (
            <EmptyState
              icon={<ClipboardCheck className="w-5 h-5" />}
              title="No Field Inspections Recorded"
              description="Register an intervention first, then capture longitudinal inspection observations including weather, lighting, road condition, and photographs."
              actionLabel="Register Intervention"
              actionTo="/app/interventions"
            />
          ) : (
            <div className="space-y-4 border-l-2 border-slate-700 ml-3 pl-5">
              {inspections.map((ins) => (
                <div key={ins.id} className="relative bg-[#101827] border border-slate-800 rounded-xl p-4 space-y-2">
                  <span className="absolute -left-[27px] top-5 w-3 h-3 rounded-full bg-[#35D6C5] border-2 border-[#080D18]" />
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-bold text-[#35D6C5]">
                        {ins.intervention_code}
                      </span>
                      <span className="text-xs font-semibold text-[#F4F7FC]">
                        {ins.intervention_title}
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      <StatusBadge value={ins.condition} />
                      <DemoTag isDemo={ins.is_demo} />
                    </div>
                  </div>

                  <p className="text-xs text-slate-300">{ins.notes || "No notes added."}</p>

                  {ins.evidence_url && (
                    <img
                      src={resolveImageUrl(ins.evidence_url) || ""}
                      alt="Inspection evidence"
                      className="h-32 rounded-lg border border-slate-800 object-cover"
                    />
                  )}

                  <div className="flex flex-wrap gap-1.5 text-[10px] text-slate-300">
                    <span className="px-2 py-0.5 rounded bg-[#151F30] border border-slate-700">
                      Weather: {ins.weather_condition || "unavailable"}
                    </span>
                    <span className="px-2 py-0.5 rounded bg-[#151F30] border border-slate-700">
                      Light: {ins.lighting_condition || "unavailable"}
                    </span>
                    <span className="px-2 py-0.5 rounded bg-[#151F30] border border-slate-700">
                      Road: {ins.road_condition || "unavailable"}
                    </span>
                    <span className="px-2 py-0.5 rounded bg-[#151F30] border border-slate-700">
                      Pedestrians: {ins.pedestrian_activity || "unavailable"}
                    </span>
                    <span className="px-2 py-0.5 rounded bg-[#151F30] border border-slate-700">
                      VPD: {ins.traffic_volume_vpd != null ? ins.traffic_volume_vpd : "Unavailable"}
                    </span>
                  </div>

                  <div className="flex flex-wrap items-center gap-4 text-[11px] text-[#94A3B8] pt-1">
                    <span className="inline-flex items-center gap-1">
                      <Calendar className="w-3 h-3" /> {ins.inspection_date}
                    </span>
                    <span>Inspector: {ins.inspector_name}</span>
                    {ins.latitude && ins.longitude && (
                      <span className="inline-flex items-center gap-1 font-mono">
                        <MapPin className="w-3 h-3" /> {ins.latitude.toFixed(4)}, {ins.longitude.toFixed(4)}
                      </span>
                    )}
                    {ins.requires_maintenance && (
                      <span className="text-[#FF5C68] font-semibold">Maintenance Escalated</span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
