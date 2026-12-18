import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Download, FileText } from "lucide-react";
import { api, resolveImageUrl } from "../services/api";
import { DemoTag, StatusBadge } from "../components/StatusBadge";
import { EmptyState } from "../components/ui/EmptyState";
import type { Intervention } from "../types";

export const ReportsPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const initialId = Number(searchParams.get("interventionId")) || 0;
  const [selectedId, setSelectedId] = useState<number>(initialId);

  const { data: interventions = [], isLoading: interventionsLoading } = useQuery({
    queryKey: ["interventions"],
    queryFn: async () => (await api.get<Intervention[]>("/api/interventions")).data,
  });

  useEffect(() => {
    if (!selectedId && interventions.length > 0) {
      setSelectedId(interventions[0].id);
    }
  }, [interventions, selectedId]);

  const { data: report, isLoading, isError } = useQuery({
    queryKey: ["intervention-report", selectedId],
    enabled: selectedId > 0,
    queryFn: async () => (await api.get(`/api/reports/intervention/${selectedId}`)).data,
  });

  const downloadPdf = () => {
    if (!selectedId) return;
    const base = import.meta.env.VITE_API_URL || "";
    window.open(`${base}/api/reports/export/${selectedId}`, "_blank");
  };

  const downloadSummaryPdf = () => {
    const base = import.meta.env.VITE_API_URL || "";
    window.open(`${base}/api/reports/export-summary`, "_blank");
  };

  const { data: authoritySummary } = useQuery({
    queryKey: ["authority-summary-report"],
    queryFn: async () => (await api.get("/api/reports/authority-summary")).data,
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold">Accountability Report Center</h1>
          <p className="text-sm text-[#94A3B8]">
            Stage 6: Generate audit-ready PDF dossiers covering problem, evidence, AI review, inspections, and speed outcomes.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <select
            value={selectedId}
            onChange={(e) => setSelectedId(Number(e.target.value))}
            className="bg-[#151F30] border border-slate-700 rounded-lg px-3 py-2 text-xs w-full sm:w-auto sm:min-w-[280px] max-w-full"
          >
            {interventions.map((i) => (
              <option key={i.id} value={i.id}>
                {i.code} — {i.title}
              </option>
            ))}
          </select>

          <button
            type="button"
            onClick={downloadPdf}
            disabled={!selectedId}
            className="px-4 py-2 rounded-lg bg-[#35D6C5] text-[#080D18] font-semibold text-xs hover:bg-[#2bc0b0] inline-flex items-center gap-1.5"
          >
            <Download className="w-4 h-4" /> Export Site PDF
          </button>

          <button
            type="button"
            onClick={downloadSummaryPdf}
            className="px-4 py-2 rounded-lg bg-[#151F30] border border-[#35D6C5]/40 text-[#35D6C5] font-semibold text-xs hover:bg-[#35D6C5]/10 inline-flex items-center gap-1.5"
          >
            <Download className="w-4 h-4" /> Authority Portfolio PDF
          </button>
        </div>
      </div>

      {authoritySummary && (
        <div className="bg-[#151F30] border border-slate-800 rounded-xl p-4 grid grid-cols-2 sm:grid-cols-5 gap-3 text-xs">
          <div>
            <div className="text-[10px] uppercase tracking-wider text-[#94A3B8]">Portfolio Scope</div>
            <div className="font-semibold text-[#F4F7FC]">{authoritySummary.summary.total_interventions} Sites</div>
          </div>
          <div>
            <div className="text-[10px] uppercase tracking-wider text-[#94A3B8]">Verified</div>
            <div className="font-semibold text-[#35C98A]">{authoritySummary.summary.verified_implementations}</div>
          </div>
          <div>
            <div className="text-[10px] uppercase tracking-wider text-[#94A3B8]">Pending Verification</div>
            <div className="font-semibold text-[#F5B942]">{authoritySummary.summary.pending_verification}</div>
          </div>
          <div>
            <div className="text-[10px] uppercase tracking-wider text-[#94A3B8]">Deteriorated / Alerted</div>
            <div className="font-semibold text-[#FF5C68]">
              {authoritySummary.summary.deteriorated_infrastructure} / {authoritySummary.summary.maintenance_backlog_count} backlog
            </div>
          </div>
          <div>
            <div className="text-[10px] uppercase tracking-wider text-[#94A3B8]">Inspection Compliance</div>
            <div className="font-semibold text-[#35D6C5]">{authoritySummary.summary.inspection_compliance_pct}%</div>
          </div>
        </div>
      )}

      {isError ? (
        <div className="bg-[#151F30] border border-[#FF5C68]/40 rounded-xl p-8 text-center text-xs text-[#FF5C68]">
          Failed to generate intervention report preview from backend API.
        </div>
      ) : !interventionsLoading && interventions.length === 0 ? (
        <EmptyState
          icon={<FileText className="w-5 h-5" />}
          title="No Interventions Registered for Reporting"
          description="Create at least one road safety intervention before generating site-level or portfolio accountability PDF reports."
          actionLabel="Register First Intervention"
          actionTo="/app/interventions"
        />
      ) : isLoading || !report ? (
        <div className="bg-[#151F30] border border-slate-800 rounded-xl p-8 text-center text-xs text-[#94A3B8]">
          Generating structured intervention dossier...
        </div>
      ) : (
        <div className="bg-[#151F30] border border-slate-800 rounded-2xl p-6 sm:p-8 space-y-6 text-xs">
          {/* Header */}
          <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-800 pb-4">
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <FileText className="w-4 h-4 text-[#35D6C5]" />
                <span className="font-mono font-bold text-[#35D6C5]">
                  {report.executive_summary.code}
                </span>
                <DemoTag isDemo={report.is_demo_record} />
              </div>
              <h2 className="font-display text-xl font-bold">{report.executive_summary.title}</h2>
              <p className="text-[#94A3B8]">
                Authority: {report.executive_summary.authority} • Generated: {report.generated_at}
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <StatusBadge value={report.executive_summary.severity} />
              <StatusBadge value={report.executive_summary.status} />
              <StatusBadge value={report.executive_summary.verification_status} />
            </div>
          </div>

          {/* Location & Problem */}
          <div className="grid md:grid-cols-2 gap-4">
            <div className="bg-[#101827] border border-slate-800 rounded-xl p-4 space-y-2">
              <div className="font-semibold text-[#35D6C5] uppercase tracking-wider text-[11px]">
                Location & Road Profile
              </div>
              <div>{report.location.name}</div>
              <div className="text-[#94A3B8]">
                {report.location.road_category} • {report.location.road_type}
              </div>
              <div className="font-mono text-slate-400">
                GPS: {report.location.latitude.toFixed(5)}, {report.location.longitude.toFixed(5)}
              </div>
            </div>

            <div className="bg-[#101827] border border-slate-800 rounded-xl p-4 space-y-2">
              <div className="font-semibold text-[#35D6C5] uppercase tracking-wider text-[11px]">
                Original Hazard & Proposed Countermeasure
              </div>
              <div>
                <strong>Hazard:</strong> {report.original_problem.identified_hazard}
              </div>
              <div>
                <strong>Intervention:</strong>{" "}
                {report.intervention_details.intervention_type.replace(/_/g, " ")} —{" "}
                {report.intervention_details.expected_outcome}
              </div>
            </div>
          </div>

          {/* Evidence Preview */}
          <div className="grid md:grid-cols-2 gap-4">
            <div className="bg-[#101827] border border-slate-800 rounded-xl p-4 space-y-2">
              <div className="font-semibold text-[#94A3B8]">Before Evidence</div>
              {report.before_after_evidence.before_image_url ? (
                <img
                  src={resolveImageUrl(report.before_after_evidence.before_image_url) || ""}
                  alt="Before evidence"
                  className="h-44 w-full object-contain rounded bg-[#080D18]"
                />
              ) : (
                <div className="h-44 flex items-center justify-center bg-[#080D18] rounded text-[#94A3B8]">
                  No before image attached
                </div>
              )}
            </div>
            <div className="bg-[#101827] border border-slate-800 rounded-xl p-4 space-y-2">
              <div className="font-semibold text-[#35D6C5]">After Evidence</div>
              {report.before_after_evidence.after_image_url ? (
                <img
                  src={resolveImageUrl(report.before_after_evidence.after_image_url) || ""}
                  alt="After evidence"
                  className="h-44 w-full object-contain rounded bg-[#080D18]"
                />
              ) : (
                <div className="h-44 flex items-center justify-center bg-[#080D18] rounded text-[#94A3B8]">
                  No after image attached
                </div>
              )}
            </div>
          </div>

          {/* AI Verification & Recommendation */}
          <div className="bg-[#101827] border border-slate-800 rounded-xl p-4 space-y-2">
            <div className="font-semibold text-[#35D6C5] uppercase tracking-wider text-[11px]">
              AI Verification & Recommended Next Action
            </div>
            <div>
              <strong>Model:</strong> {report.ai_verification.model_name} (v{report.ai_verification.model_version}) •{" "}
              <strong>Confidence:</strong>{" "}
              {report.ai_verification.confidence_score != null
                ? `${Math.round(report.ai_verification.confidence_score * 100)}%`
                : "N/A"}
            </div>
            <p className="text-slate-300 leading-relaxed">{report.ai_verification.explanation}</p>
            <div className="pt-2 border-t border-slate-800 text-[#F5B942]">
              <strong>Recommended Next Action:</strong> {report.recommended_action}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
