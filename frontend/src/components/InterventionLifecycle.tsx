import React from "react";
import {
  AlertTriangle,
  BarChart3,
  Camera,
  CheckCircle2,
  ClipboardCheck,
  Clock,
  Layers,
  MapPin,
  ScanEye,
  ShieldCheck,
} from "lucide-react";
import type {
  AIVerification,
  EffectivenessComparison,
  EvidenceFile,
  Inspection,
  Intervention,
  MaintenanceAlert,
} from "../types";

interface InterventionLifecycleProps {
  intervention: Intervention;
  evidenceList?: EvidenceFile[];
  verifications?: AIVerification[];
  inspections?: Inspection[];
  alerts?: MaintenanceAlert[];
  effectiveness?: EffectivenessComparison | null;
}

export const InterventionLifecycle: React.FC<InterventionLifecycleProps> = ({
  intervention,
  evidenceList = [],
  verifications = [],
  inspections = [],
  alerts = [],
  effectiveness = null,
}) => {
  const latestVerif = verifications[0] || null;
  const latestInsp = inspections[0] || null;
  const latestAlert = alerts[0] || null;
  const afterEvidence = evidenceList.find((e) => e.file_type === "after");

  const stages = [
    {
      num: "01",
      title: "Hazard Identified",
      done: true,
      icon: MapPin,
      actor: intervention.location.name,
      timestamp: intervention.created_at?.slice(0, 10) || "Logged",
      detail: `${intervention.identified_hazard} (${intervention.severity.toUpperCase()})`,
    },
    {
      num: "02",
      title: "Intervention Registered",
      done: true,
      icon: Layers,
      actor: intervention.authority_name || "Road Safety Authority",
      timestamp: intervention.target_completion_date || intervention.created_at?.slice(0, 10) || "Scheduled",
      detail: `${intervention.intervention_type.replace(/_/g, " ")} — ${intervention.status.replace(/_/g, " ")}`,
    },
    {
      num: "03",
      title: "Evidence Uploaded",
      done: evidenceList.length > 0 || Boolean(intervention.after_image_url),
      icon: Camera,
      actor: afterEvidence?.uploaded_by_name || evidenceList[0]?.uploaded_by_name || "Pending Inspector",
      timestamp: (afterEvidence?.created_at || evidenceList[0]?.created_at || "").slice(0, 10) || "Awaiting photo",
      detail: `${evidenceList.length} evidence file(s) archived`,
    },
    {
      num: "04",
      title: "AI-Assisted Verification",
      done: Boolean(latestVerif),
      icon: ScanEye,
      actor: latestVerif ? `${latestVerif.model_name} v${latestVerif.model_version}` : "Pending AI Run",
      timestamp: latestVerif?.created_at?.slice(0, 10) || "Not analyzed",
      detail: latestVerif
        ? `${latestVerif.verification_status.replace(/_/g, " ")} (${Math.round(latestVerif.confidence_score * 100)}% score)`
        : "Run verification on after photo",
    },
    {
      num: "05",
      title: "Human Review",
      done: Boolean(latestVerif?.reviewed_at || latestVerif?.human_override_status),
      icon: ShieldCheck,
      actor: latestVerif?.human_reviewed_by_name || "Awaiting Authority Sign-Off",
      timestamp: latestVerif?.reviewed_at?.slice(0, 10) || "Pending",
      detail: latestVerif?.human_override_status
        ? `Override: ${latestVerif.human_override_status.replace(/_/g, " ")}`
        : latestVerif?.requires_human_review
        ? "Human review required before sign-off"
        : "Pending review",
    },
    {
      num: "06",
      title: "Condition Monitoring",
      done: inspections.length > 0 || intervention.inspections_count > 0,
      icon: ClipboardCheck,
      actor: latestInsp?.inspector_name || "Field Inspector",
      timestamp: latestInsp?.inspection_date || intervention.inspection_date || "No follow-up",
      detail: latestInsp
        ? `Latest: ${latestInsp.condition.toUpperCase()} (${inspections.length} logged)`
        : `${intervention.inspections_count} inspection(s) recorded`,
    },
    {
      num: "07",
      title: "Maintenance Action",
      done: Boolean(latestAlert && latestAlert.status !== "open") || (alerts.length === 0 && intervention.open_alerts_count === 0),
      icon: AlertTriangle,
      actor: latestAlert?.assigned_to_name || "Maintenance Division",
      timestamp: latestAlert?.updated_at?.slice(0, 10) || "No active fault",
      detail: latestAlert
        ? `${latestAlert.status.toUpperCase()}: ${latestAlert.title}`
        : "No open maintenance alerts",
    },
    {
      num: "08",
      title: "Effectiveness Evaluation",
      done: Boolean(effectiveness?.before && effectiveness?.after && effectiveness.after.data_source_type !== "unavailable"),
      icon: BarChart3,
      actor: effectiveness?.after?.data_source_type?.toUpperCase() || "UNAVAILABLE",
      timestamp: effectiveness?.after?.measurement_window || "Pending speed survey",
      detail:
        effectiveness?.deltas?.avg_speed_delta_kmh != null
          ? `Avg speed Δ ${effectiveness.deltas.avg_speed_delta_kmh} km/h`
          : "Speed outcome not yet established",
    },
  ];

  return (
    <section
      aria-label="8-Stage Intervention Accountability Lifecycle"
      className="bg-[#151F30] border border-slate-800 rounded-xl p-5 space-y-4"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-sm font-semibold text-[#F4F7FC]">
            8-Stage Intervention Accountability Lifecycle —{" "}
            <span className="font-mono text-[#35D6C5]">{intervention.code}</span>
          </h2>
          <p className="text-xs text-[#94A3B8]">
            End-to-end chain of custody from initial hazard registration through human verification, maintenance, and speed evaluation.
          </p>
        </div>
      </div>

      <ol className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        {stages.map((st) => {
          const Icon = st.icon;
          return (
            <li
              key={st.num}
              className={`rounded-xl border p-3.5 space-y-2 transition-colors ${
                st.done
                  ? "bg-[#101827] border-[#35D6C5]/35"
                  : "bg-[#080D18]/70 border-slate-800"
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-mono text-[10px] font-bold px-2 py-0.5 rounded bg-[#151F30] text-[#35D6C5] border border-slate-700">
                  STAGE {st.num}
                </span>
                {st.done ? (
                  <CheckCircle2 className="w-4 h-4 text-[#35C98A]" aria-label="Completed" />
                ) : (
                  <Clock className="w-4 h-4 text-[#F5B942]" aria-label="Pending" />
                )}
              </div>
              <div className="flex items-center gap-2 text-xs font-semibold text-[#F4F7FC]">
                <Icon className="w-3.5 h-3.5 text-[#35D6C5] shrink-0" />
                <span>{st.title}</span>
              </div>
              <p className="text-[11px] text-slate-300 leading-snug line-clamp-2">{st.detail}</p>
              <div className="pt-1 border-t border-slate-800/90 text-[10px] text-[#94A3B8] flex items-center justify-between gap-2">
                <span className="truncate">{st.actor}</span>
                <span className="font-mono shrink-0">{st.timestamp}</span>
              </div>
            </li>
          );
        })}
      </ol>
    </section>
  );
};
