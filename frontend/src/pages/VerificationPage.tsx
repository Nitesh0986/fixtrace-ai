import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  CheckCircle2,
  Cpu,
  History,
  ImagePlus,
  RefreshCw,
  ScanEye,
  ShieldCheck,
  Upload,
} from "lucide-react";
import { api, getApiErrorMessage, resolveImageUrl } from "../services/api";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import { BeforeAfterSlider } from "../components/BeforeAfterSlider";
import { InterventionLifecycle } from "../components/InterventionLifecycle";
import { DemoTag, StatusBadge } from "../components/StatusBadge";
import { EmptyState } from "../components/ui/EmptyState";
import type {
  AIVerification,
  EvidenceFile,
  Inspection,
  Intervention,
  MaintenanceAlert,
} from "../types";

export const VerificationPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const { user, canEdit } = useAuth();
  const { addToast } = useToast();
  const queryClient = useQueryClient();

  const {
    data: interventions = [],
    isLoading: interventionsLoading,
    isError: interventionsError,
    refetch: refetchInterventions,
  } = useQuery({
    queryKey: ["interventions"],
    queryFn: async () => (await api.get<Intervention[]>("/api/interventions")).data,
  });

  const initialId = Number(searchParams.get("interventionId")) || 0;
  const [selectedId, setSelectedId] = useState<number>(initialId);

  useEffect(() => {
    if (!selectedId && interventions.length > 0) {
      setSelectedId(interventions[0].id);
    }
  }, [interventions, selectedId]);

  const currentIntervention = interventions.find((i) => i.id === selectedId) || null;

  const { data: evidenceList = [] } = useQuery({
    queryKey: ["evidence", selectedId],
    enabled: selectedId > 0,
    queryFn: async () =>
      (await api.get<EvidenceFile[]>(`/api/evidence?intervention_id=${selectedId}`)).data,
  });

  const {
    data: verifications = [],
    isError: verifError,
    refetch: refetchVerif,
  } = useQuery({
    queryKey: ["verifications", selectedId],
    enabled: selectedId > 0,
    queryFn: async () =>
      (await api.get<AIVerification[]>(`/api/verification/intervention/${selectedId}`)).data,
  });

  const { data: inspections = [] } = useQuery({
    queryKey: ["verif-inspections", selectedId],
    enabled: selectedId > 0,
    queryFn: async () =>
      (await api.get<Inspection[]>(`/api/inspections?intervention_id=${selectedId}`)).data,
  });

  const { data: alerts = [] } = useQuery({
    queryKey: ["verif-alerts", selectedId],
    enabled: selectedId > 0,
    queryFn: async () =>
      (await api.get<MaintenanceAlert[]>(`/api/alerts?intervention_id=${selectedId}`)).data,
  });

  const latestVerif = verifications[0] || null;
  const beforeFiles = evidenceList.filter((e) => e.file_type === "before");
  const afterFiles = evidenceList.filter(
    (e) => e.file_type === "after" || e.file_type === "inspection"
  );
  const [selectedBeforeId, setSelectedBeforeId] = useState<number>(0);
  const [selectedAfterId, setSelectedAfterId] = useState<number>(0);

  useEffect(() => {
    setSelectedBeforeId(beforeFiles[0]?.id || 0);
    setSelectedAfterId(afterFiles[0]?.id || 0);
  }, [selectedId, evidenceList.length]);

  const beforeFile =
    beforeFiles.find((e) => e.id === selectedBeforeId) || beforeFiles[0] || null;
  const afterFile =
    afterFiles.find((e) => e.id === selectedAfterId) || afterFiles[0] || null;

  const [uploadType, setUploadType] = useState<"before" | "after">("after");
  const [evidenceSource, setEvidenceSource] = useState("field_camera");
  const [uploadProgress, setUploadProgress] = useState<number>(0);
  const [pipelineError, setPipelineError] = useState<string | null>(null);
  const [overrideStatus, setOverrideStatus] = useState("verified_visually");
  const [reviewNotes, setReviewNotes] = useState("");

  const canReviewOverride =
    !!user && ["admin", "authority", "inspector"].includes(user.role);

  const uploadAndAnalyzeMutation = useMutation({
    mutationFn: async (file: File) => {
      setPipelineError(null);
      setUploadProgress(5);
      const form = new FormData();
      form.append("intervention_id", String(selectedId));
      form.append("file_type", uploadType);
      form.append("evidence_source", evidenceSource);
      form.append("file", file);

      const uploaded = (
        await api.post<EvidenceFile>("/api/evidence/upload", form, {
          headers: { "Content-Type": "multipart/form-data" },
          onUploadProgress: (evt) => {
            if (evt.total) {
              setUploadProgress(Math.min(90, Math.round((evt.loaded / evt.total) * 90)));
            }
          },
        })
      ).data;

      if (uploadType === "after") {
        setUploadProgress(95);
        const analysis = (
          await api.post<AIVerification>("/api/verification/analyze", {
            intervention_id: selectedId,
            after_evidence_id: uploaded.id,
            before_evidence_id: beforeFile?.id || null,
            use_gemini: true,
          })
        ).data;
        setUploadProgress(100);
        return { uploaded, analysis };
      }
      setUploadProgress(100);
      return { uploaded, analysis: null };
    },
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ["evidence", selectedId] });
      queryClient.invalidateQueries({ queryKey: ["verifications", selectedId] });
      queryClient.invalidateQueries({ queryKey: ["interventions"] });
      setTimeout(() => setUploadProgress(0), 1200);
      if (res.analysis) {
        addToast(
          `AI verification completed: ${res.analysis.verification_status.replace(/_/g, " ")}`,
          "success"
        );
      } else {
        addToast("Before-intervention photograph uploaded.", "success");
      }
    },
    onError: (err) => {
      setUploadProgress(0);
      const msg = getApiErrorMessage(err);
      setPipelineError(msg);
      addToast(msg, "error");
    },
  });

  const reanalyzeMutation = useMutation({
    mutationFn: async () => {
      if (!afterFile) throw new Error("Upload an after-intervention image first.");
      setPipelineError(null);
      return (
        await api.post<AIVerification>("/api/verification/analyze", {
          intervention_id: selectedId,
          after_evidence_id: afterFile.id,
          before_evidence_id: beforeFile?.id || null,
          use_gemini: true,
        })
      ).data;
    },
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ["verifications", selectedId] });
      queryClient.invalidateQueries({ queryKey: ["interventions"] });
      addToast(`AI pipeline executed (${res.model_name}).`, "success");
    },
    onError: (err) => {
      const msg = getApiErrorMessage(err);
      setPipelineError(msg);
      addToast(msg, "error");
    },
  });

  const reviewMutation = useMutation({
    mutationFn: async () => {
      if (!latestVerif) return;
      return (
        await api.post<AIVerification>(`/api/verification/${latestVerif.id}/review`, {
          override_status: overrideStatus,
          review_notes: reviewNotes,
        })
      ).data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["verifications", selectedId] });
      queryClient.invalidateQueries({ queryKey: ["interventions"] });
      setReviewNotes("");
      addToast("Human verification review saved to audit trail.", "success");
    },
    onError: (err) => addToast(getApiErrorMessage(err), "error"),
  });

  const beforeUrl = resolveImageUrl(beforeFile?.public_url || currentIntervention?.before_image_url);
  const afterUrl = resolveImageUrl(afterFile?.public_url || currentIntervention?.after_image_url);

  const effectiveStatus = latestVerif?.human_override_status || latestVerif?.verification_status;
  const implDetected =
    effectiveStatus === "verified_visually"
      ? "Yes (Visually Localized)"
      : effectiveStatus === "partially_verified" || effectiveStatus === "damaged"
      ? "Partial / Impaired"
      : "Not Established";

  return (
    <div className="space-y-6">
      {/* Top Selector */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold">AI Verification Center</h1>
          <p className="text-sm text-[#94A3B8]">
            Stage 3: Evidence review, bounding-box inspection, uncertainty disclosure, and human-in-the-loop verification.
          </p>
        </div>

        <label className="sr-only" htmlFor="verification-intervention-select">
          Select Road Intervention
        </label>
        <select
          id="verification-intervention-select"
          value={selectedId}
          onChange={(e) => {
            setSelectedId(Number(e.target.value));
            setPipelineError(null);
          }}
          className="bg-[#151F30] border border-slate-700 rounded-lg px-3.5 py-2 text-xs text-[#F4F7FC] w-full sm:w-auto sm:min-w-[280px] max-w-full"
        >
          {interventions.map((i) => (
            <option key={i.id} value={i.id}>
              {i.code} — {i.title}
            </option>
          ))}
        </select>
      </div>

      {interventionsError ? (
        <div
          role="alert"
          className="bg-[#FF5C68]/10 border border-[#FF5C68]/40 rounded-xl p-4 flex items-center justify-between gap-4 text-xs text-[#FF5C68]"
        >
          <span>Unable to load interventions list from the backend API.</span>
          <button
            type="button"
            onClick={() => refetchInterventions()}
            className="px-3 py-1.5 rounded bg-[#101827] border border-slate-700 text-[#F4F7FC] inline-flex items-center gap-1"
          >
            <RefreshCw className="w-3.5 h-3.5" /> Retry
          </button>
        </div>
      ) : !interventionsLoading && interventions.length === 0 ? (
        <EmptyState
          icon={<ScanEye className="w-5 h-5" />}
          title="No Interventions Available for Verification"
          description="Register a hazardous road location and safety intervention first, then upload before and after photographs for AI-assisted verification."
          actionLabel="Register First Intervention"
          actionTo="/app/interventions"
        />
      ) : (
        <>

      {/* 4-Pillar Epistemic Status Strip */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
        <div className="bg-[#151F30] border border-slate-800 rounded-xl p-3">
          <div className="text-[10px] uppercase tracking-wider text-[#94A3B8]">Implementation Detected</div>
          <div className="font-semibold text-[#35D6C5] mt-1">{implDetected}</div>
        </div>
        <div className="bg-[#151F30] border border-slate-800 rounded-xl p-3">
          <div className="text-[10px] uppercase tracking-wider text-[#94A3B8]">Condition Estimated</div>
          <div className="font-semibold text-[#F4F7FC] mt-1 capitalize">
            {latestVerif?.overall_condition?.replace(/_/g, " ") || "Pending analysis"}
          </div>
        </div>
        <div className="bg-[#151F30] border border-[#F5B942]/30 rounded-xl p-3">
          <div className="text-[10px] uppercase tracking-wider text-[#F5B942]">Functionality</div>
          <div className="font-semibold text-amber-200 mt-1">
            Not Established by Photo Alone
          </div>
        </div>
        <div className="bg-[#151F30] border border-[#4D8DFF]/30 rounded-xl p-3">
          <div className="text-[10px] uppercase tracking-wider text-[#4D8DFF]">Safety Effectiveness</div>
          <div className="font-semibold text-slate-200 mt-1">
            Not Established (Requires Speed/Crash Study)
          </div>
        </div>
      </div>

      {/* 3-Column Mission Control Layout */}
      <div className="grid xl:grid-cols-12 gap-5 items-start">
        {/* LEFT PANEL: Intervention Info & Upload */}
        <div className="xl:col-span-3 space-y-4">
          <div className="bg-[#151F30] border border-slate-800 rounded-xl p-4 space-y-3 text-xs">
            <div className="flex items-center justify-between">
              <span className="font-mono font-bold text-[#35D6C5]">{currentIntervention?.code}</span>
              <DemoTag isDemo={currentIntervention?.is_demo} />
            </div>
            <h2 className="font-display text-base font-semibold leading-snug">
              {currentIntervention?.title || "Select an intervention"}
            </h2>
            <div className="space-y-2 text-[#94A3B8] pt-1 border-t border-slate-800">
              <div>
                <span className="block text-[10px] uppercase tracking-wider">Infrastructure Category</span>
                <span className="text-[#F4F7FC] font-medium">
                  {currentIntervention?.intervention_type.replace(/_/g, " ")}
                </span>
              </div>
              <div>
                <span className="block text-[10px] uppercase tracking-wider">Location</span>
                <span className="text-[#F4F7FC]">{currentIntervention?.location.name}</span>
              </div>
              <div>
                <span className="block text-[10px] uppercase tracking-wider">Inspection Date</span>
                <span className="text-[#F4F7FC]">{currentIntervention?.inspection_date || "Not logged"}</span>
              </div>
              <div>
                <span className="block text-[10px] uppercase tracking-wider">Expected Outcome</span>
                <span className="text-[#F4F7FC]">{currentIntervention?.expected_outcome}</span>
              </div>
            </div>
          </div>

          {/* Evidence Upload */}
          {canEdit ? (
            <div className="bg-[#151F30] border border-slate-800 rounded-xl p-4 space-y-3 text-xs">
              <div className="flex items-center gap-2 font-semibold text-[#F4F7FC]">
                <ImagePlus className="w-4 h-4 text-[#35D6C5]" />
                Upload Road Evidence (JPG/PNG)
              </div>

              <div className="grid grid-cols-2 gap-1.5 bg-[#080D18] p-1 rounded-lg border border-slate-800">
                <button
                  type="button"
                  onClick={() => setUploadType("before")}
                  className={`py-1.5 rounded text-[11px] font-semibold ${
                    uploadType === "before" ? "bg-[#151F30] text-[#35D6C5]" : "text-[#94A3B8]"
                  }`}
                >
                  Before Photo
                </button>
                <button
                  type="button"
                  onClick={() => setUploadType("after")}
                  className={`py-1.5 rounded text-[11px] font-semibold ${
                    uploadType === "after" ? "bg-[#151F30] text-[#35D6C5]" : "text-[#94A3B8]"
                  }`}
                >
                  After Photo (Run AI)
                </button>
              </div>

              <div>
                <label htmlFor="verif-evidence-source" className="block text-[10px] uppercase tracking-wider text-[#94A3B8] mb-1">
                  Evidence Source
                </label>
                <select
                  id="verif-evidence-source"
                  value={evidenceSource}
                  onChange={(e) => setEvidenceSource(e.target.value)}
                  className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2.5 py-1.5 text-[11px]"
                >
                  <option value="field_camera">Field Engineer Camera</option>
                  <option value="mobile_app">Mobile Inspector Device</option>
                  <option value="dashcam">Patrol Dashcam Frame</option>
                  <option value="drone_uav">Drone / UAV Inspection</option>
                </select>
              </div>

              <label className="block border border-dashed border-slate-600 hover:border-[#35D6C5] bg-[#080D18]/60 rounded-xl p-4 text-center cursor-pointer transition-colors">
                <Upload className="w-5 h-5 mx-auto text-[#35D6C5] mb-1.5" />
                <span className="block font-medium text-[#F4F7FC]">
                  {uploadAndAnalyzeMutation.isPending
                    ? "Running CV Pipeline..."
                    : `Select ${uploadType.toUpperCase()} JPG / PNG`}
                </span>
                <span className="block text-[11px] text-[#94A3B8] mt-1">
                  EXIF stripped automatically • Max 10 MB
                </span>
                <input
                  type="file"
                  aria-label="Upload evidence photograph"
                  accept=".jpg,.jpeg,.png,image/jpeg,image/png"
                  disabled={uploadAndAnalyzeMutation.isPending}
                  className="hidden"
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    if (f) uploadAndAnalyzeMutation.mutate(f);
                    e.target.value = "";
                  }}
                />
              </label>

              {uploadProgress > 0 && (
                <div className="space-y-1">
                  <div className="flex justify-between text-[10px] text-[#35D6C5]">
                    <span>{uploadProgress < 95 ? "Uploading & stripping EXIF..." : "Running CV verification..."}</span>
                    <span>{uploadProgress}%</span>
                  </div>
                  <div className="h-1.5 bg-[#080D18] rounded-full overflow-hidden">
                    <div
                      className="h-full bg-[#35D6C5] transition-all duration-200"
                      style={{ width: `${uploadProgress}%` }}
                    />
                  </div>
                </div>
              )}

              {afterFile && (
                <button
                  type="button"
                  onClick={() => reanalyzeMutation.mutate()}
                  disabled={reanalyzeMutation.isPending}
                  className="w-full py-2 rounded-lg bg-[#101827] border border-[#35D6C5]/40 text-[#35D6C5] font-semibold hover:bg-[#35D6C5]/10 inline-flex items-center justify-center gap-1.5"
                >
                  <ScanEye className="w-3.5 h-3.5" />
                  {reanalyzeMutation.isPending ? "Analyzing..." : "Re-Run CV Analysis on Selected Frame"}
                </button>
              )}
            </div>
          ) : (
            <div className="bg-[#151F30] border border-slate-800 rounded-xl p-4 text-xs text-[#F5B942]">
              Read-only role ({user?.role || "Guest"}). Sign in as Field Inspector, Authority, or Admin to upload evidence or execute AI checks.
            </div>
          )}
        </div>

        {/* CENTER PANEL: Before/After Slider + Bounding Boxes + Comparison Summary */}
        <div className="xl:col-span-5 space-y-4">
          <div className="bg-[#151F30] border border-slate-800 rounded-xl p-4 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold">Before &amp; After Visual Evidence</h2>
              <span className="text-[11px] text-[#94A3B8]">Historical Evidence Preserved</span>
            </div>

            {(beforeFiles.length > 0 || afterFiles.length > 0) && (
              <div className="grid sm:grid-cols-2 gap-2 text-[11px]">
                <div>
                  <label htmlFor="before-frame-select" className="block text-[#94A3B8] mb-1">
                    Before Frame ({beforeFiles.length})
                  </label>
                  <select
                    id="before-frame-select"
                    value={beforeFile?.id || ""}
                    onChange={(e) => setSelectedBeforeId(Number(e.target.value))}
                    className="w-full bg-[#080D18] border border-slate-700 rounded px-2 py-1.5"
                  >
                    {beforeFiles.map((f) => (
                      <option key={f.id} value={f.id}>
                        #{f.id} — {f.original_filename}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label htmlFor="after-frame-select" className="block text-[#94A3B8] mb-1">
                    After / Inspection Frame ({afterFiles.length})
                  </label>
                  <select
                    id="after-frame-select"
                    value={afterFile?.id || ""}
                    onChange={(e) => setSelectedAfterId(Number(e.target.value))}
                    className="w-full bg-[#080D18] border border-slate-700 rounded px-2 py-1.5"
                  >
                    {afterFiles.map((f) => (
                      <option key={f.id} value={f.id}>
                        #{f.id} ({f.file_type}) — {f.original_filename}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            )}

            <BeforeAfterSlider
              beforeUrl={beforeUrl}
              afterUrl={afterUrl}
              detectedBoxes={latestVerif?.detected_objects || []}
            />

            {latestVerif?.comparison_summary && (
              <div className="bg-[#101827] border border-slate-800 rounded-xl p-3.5 space-y-2 text-xs">
                <div className="font-semibold text-[#35D6C5]">OpenCV Comparison Diagnostics</div>
                <p className="text-slate-200">{latestVerif.comparison_summary.summary}</p>
                <div className="grid grid-cols-3 gap-2 pt-1 text-center">
                  <div className="bg-[#080D18] rounded p-2">
                    <div className="text-[10px] text-[#94A3B8]">Viewpoint Alignment</div>
                    <div className="font-semibold text-[#F4F7FC]">
                      {latestVerif.comparison_summary.viewpoint_aligned
                        ? latestVerif.comparison_summary.alignment_method === "orb_ransac_homography"
                          ? `ORB Homography (${latestVerif.comparison_summary.homography_inliers ?? 0})`
                          : "Aligned"
                        : "Diff Angle (Unaligned)"}
                    </div>
                  </div>
                  <div className="bg-[#080D18] rounded p-2">
                    <div className="text-[10px] text-[#94A3B8]">Structural Sim</div>
                    <div className="font-semibold text-[#F4F7FC]">
                      {latestVerif.comparison_summary.structural_similarity}
                    </div>
                  </div>
                  <div className="bg-[#080D18] rounded p-2">
                    <div className="text-[10px] text-[#94A3B8]">Before → After Det.</div>
                    <div className="font-semibold text-[#35D6C5]">
                      {latestVerif.comparison_summary.before_target_count} →{" "}
                      {latestVerif.comparison_summary.after_target_count}
                    </div>
                  </div>
                </div>
                {latestVerif.comparison_summary.limitations?.length > 0 && (
                  <div className="text-[11px] text-[#F5B942] pt-1">
                    Note: {latestVerif.comparison_summary.limitations[0]}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>

        {/* RIGHT PANEL: AI Detection Results, Transparency, Uncertainty, Human Review & History */}
        <div className="xl:col-span-4 space-y-4">
          {pipelineError && (
            <div role="alert" className="bg-[#FF5C68]/10 border border-[#FF5C68]/40 rounded-xl p-4 text-xs text-[#FF5C68] space-y-1">
              <div className="font-semibold flex items-center gap-1.5">
                <AlertTriangle className="w-4 h-4" /> AI Verification Error / Fallback Triggered
              </div>
              <p>{pipelineError}</p>
            </div>
          )}

          {verifError ? (
            <div role="alert" className="bg-[#151F30] border border-[#FF5C68]/40 rounded-xl p-5 text-xs text-[#FF5C68] flex items-center justify-between gap-2">
              <span>Failed to fetch verification records from backend.</span>
              <button
                type="button"
                onClick={() => refetchVerif()}
                className="px-2.5 py-1 rounded bg-[#101827] border border-slate-700 text-[#F4F7FC]"
              >
                Retry
              </button>
            </div>
          ) : !latestVerif ? (
            <div className="bg-[#151F30] border border-slate-800 rounded-xl p-5 text-xs text-[#94A3B8] space-y-2">
              <div className="font-semibold text-[#F4F7FC]">No AI Analysis Executed Yet</div>
              <p>
                Upload an after-intervention photograph (JPG or PNG) to run the OpenCV + YOLO verification pipeline.
              </p>
            </div>
          ) : (
            <div className="bg-[#151F30] border border-slate-800 rounded-xl p-4 space-y-4 text-xs">
              <div className="space-y-2 border-b border-slate-800 pb-3">
                <div className="flex items-center justify-between gap-2">
                  <div>
                    <div className="text-[10px] uppercase tracking-wider text-[#94A3B8] flex items-center gap-1">
                      <Cpu className="w-3 h-3 text-[#35D6C5]" /> {latestVerif.model_name} v{latestVerif.model_version}
                    </div>
                    <div className="mt-1 flex flex-wrap items-center gap-1.5">
                      <StatusBadge
                        value={latestVerif.human_override_status || latestVerif.verification_status}
                      />
                      {latestVerif.requires_human_review && (
                        <span className="px-2 py-0.5 rounded bg-[#F5B942]/15 text-[#F5B942] border border-[#F5B942]/35 text-[10px] font-semibold">
                          HUMAN REVIEW REQUIRED
                        </span>
                      )}
                    </div>
                  </div>
                  <div className="text-right shrink-0">
                    <div className="text-[10px] text-[#94A3B8]">Feature Score</div>
                    <div className="font-display text-xl font-bold text-[#35D6C5]">
                      {Math.round(latestVerif.confidence_score * 100)}%
                    </div>
                  </div>
                </div>

                <div className="bg-[#101827] border border-slate-800 rounded-lg px-2.5 py-2 text-[11px] space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[#94A3B8]">Model Validation Status:</span>
                    <span
                      className={`font-semibold ${
                        latestVerif.validated_on_real_indian_roads ? "text-[#35C98A]" : "text-[#F5B942]"
                      }`}
                    >
                      {latestVerif.validated_on_real_indian_roads
                        ? "INDIAN FIELD VALIDATED"
                        : "UNVALIDATED ON REAL INDIAN ROADS"}
                    </span>
                  </div>
                  <div className="text-[10px] text-slate-400">
                    Source: {latestVerif.model_source || "opencv_heuristic_fallback"} • Feature match score is NOT detection accuracy.
                  </div>
                </div>

                {/* Evidence Integrity & EXIF Trust Notice */}
                {(latestVerif.evidence_sha256 || latestVerif.evidence_quality_status) && (
                  <div className="bg-[#080D18] border border-slate-800 rounded-lg p-2.5 text-[10px] text-[#94A3B8] space-y-1">
                    <div className="flex justify-between">
                      <span>Evidence Source: <strong className="text-slate-200">{latestVerif.evidence_source || "field_camera"}</strong></span>
                      <span>Quality: <strong className="text-[#35D6C5]">{latestVerif.evidence_quality_status || "unassessed"}</strong></span>
                    </div>
                    {latestVerif.evidence_sha256 && (
                      <div className="font-mono truncate text-slate-400" title={latestVerif.evidence_sha256}>
                        SHA-256: {latestVerif.evidence_sha256.slice(0, 20)}...
                      </div>
                    )}
                    <div className="text-amber-300/90">
                      {latestVerif.exif_gps_latitude != null && latestVerif.exif_gps_longitude != null
                        ? `EXIF GPS: ${latestVerif.exif_gps_latitude}, ${latestVerif.exif_gps_longitude} — `
                        : "EXIF GPS: Unavailable — "}
                      {latestVerif.gps_trust_note || "Device GPS is self-reported and NOT tamper-proof."}
                    </div>
                  </div>
                )}
              </div>

              {/* Detected Objects */}
              <div className="space-y-1.5">
                <div className="font-semibold text-[#F4F7FC]">Localized Infrastructure Candidates</div>
                {latestVerif.detected_objects.length === 0 ? (
                  <div className="bg-[#101827] border border-slate-800 rounded-lg p-3 text-[#94A3B8]">
                    No target infrastructure objects confidently localized.
                  </div>
                ) : (
                  <div className="space-y-1.5">
                    {latestVerif.detected_objects.map((d, idx) => (
                      <div
                        key={idx}
                        className="bg-[#101827] border border-slate-800 rounded-lg p-2.5 flex items-center justify-between"
                      >
                        <div>
                          <div className="font-semibold text-[#F4F7FC]">{d.object.replace(/_/g, " ")}</div>
                          <div className="text-[10px] text-[#94A3B8]">
                            Source: {d.source} • Condition: {d.visible_condition}
                          </div>
                        </div>
                        <span className="font-mono font-bold text-[#35D6C5]">
                          {Math.round(d.confidence * 100)}%
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Explanation & Recommendation */}
              <div className="bg-[#101827] border border-slate-800 rounded-lg p-3 space-y-2">
                <div>
                  <span className="text-[#94A3B8] font-semibold block mb-0.5">AI Observation</span>
                  <p className="text-slate-200 leading-relaxed">{latestVerif.explanation}</p>
                </div>
                <div>
                  <span className="text-[#35D6C5] font-semibold block mb-0.5">Recommended Action</span>
                  <p className="text-slate-200 leading-relaxed">{latestVerif.recommended_action}</p>
                </div>
              </div>

              {/* Uncertainty Flags */}
              {latestVerif.uncertainty_flags.length > 0 && (
                <div className="bg-[#F5B942]/10 border border-[#F5B942]/30 rounded-lg p-3 space-y-1">
                  <div className="font-semibold text-[#F5B942]">Uncertainty &amp; Responsible AI Warnings</div>
                  <ul className="list-disc pl-4 space-y-0.5 text-[11px] text-amber-200/90">
                    {latestVerif.uncertainty_flags.map((f) => (
                      <li key={f}>{f.replace(/_/g, " ")}</li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Human Review Audit / Override */}
              <div className="border-t border-slate-800 pt-3 space-y-2.5">
                <div className="flex items-center justify-between">
                  <span className="font-semibold flex items-center gap-1.5 text-[#F4F7FC]">
                    <ShieldCheck className="w-4 h-4 text-[#35D6C5]" /> Human Authority Review
                  </span>
                  {latestVerif.reviewed_at && (
                    <span className="text-[10px] text-[#35C98A] inline-flex items-center gap-1">
                      <CheckCircle2 className="w-3 h-3" /> {latestVerif.human_reviewed_by_name}
                    </span>
                  )}
                </div>

                {latestVerif.human_review_notes && (
                  <div className="bg-[#101827] border border-[#35C98A]/30 rounded p-2.5 text-[11px] text-slate-200">
                    <strong>Logged Override ({latestVerif.human_override_status}):</strong>{" "}
                    {latestVerif.human_review_notes}
                  </div>
                )}

                {canReviewOverride && (
                  <div className="space-y-2">
                    <label htmlFor="human-override-status" className="sr-only">
                      Override Verification Status
                    </label>
                    <select
                      id="human-override-status"
                      value={overrideStatus}
                      onChange={(e) => setOverrideStatus(e.target.value)}
                      className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2.5 py-1.5"
                    >
                      <option value="verified_visually">Confirm: Verified Visually</option>
                      <option value="partially_verified">Mark: Partially Verified</option>
                      <option value="damaged">Flag: Damaged / Deteriorated</option>
                      <option value="not_detected">Flag: Not Detected</option>
                      <option value="requires_human_inspection">Escalate: Field Inspection</option>
                    </select>
                    <label htmlFor="human-review-notes" className="sr-only">
                      Human Review Notes
                    </label>
                    <input
                      id="human-review-notes"
                      type="text"
                      value={reviewNotes}
                      onChange={(e) => setReviewNotes(e.target.value)}
                      placeholder="Enter inspector sign-off or override rationale..."
                      className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-2.5 py-1.5"
                    />
                    <button
                      type="button"
                      disabled={reviewMutation.isPending || reviewNotes.trim().length < 3}
                      onClick={() => reviewMutation.mutate()}
                      className="w-full py-2 rounded-lg bg-[#35D6C5] text-[#080D18] font-semibold disabled:opacity-40"
                    >
                      {reviewMutation.isPending ? "Saving Review..." : "Save Human Review Decision"}
                    </button>
                  </div>
                )}
              </div>

              {/* Verification History */}
              {verifications.length > 0 && (
                <div className="border-t border-slate-800 pt-3 space-y-2">
                  <div className="font-semibold flex items-center gap-1.5 text-[#F4F7FC]">
                    <History className="w-3.5 h-3.5 text-[#35D6C5]" /> Verification History ({verifications.length})
                  </div>
                  <div className="space-y-1.5 max-h-36 overflow-y-auto pr-1">
                    {verifications.map((v) => (
                      <div
                        key={v.id}
                        className="bg-[#101827] border border-slate-800 rounded px-2.5 py-1.5 flex items-center justify-between gap-2 text-[11px]"
                      >
                        <div className="truncate">
                          <span className="font-mono text-[#35D6C5] mr-1.5">#{v.id}</span>
                          <span className="text-slate-300">{v.created_at.slice(0, 10)}</span>
                        </div>
                        <div className="flex items-center gap-1.5 shrink-0">
                          <span className="font-mono text-slate-300">
                            {Math.round(v.confidence_score * 100)}%
                          </span>
                          <StatusBadge value={v.human_override_status || v.verification_status} />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* 8-Stage Intervention Lifecycle Visualization */}
      {currentIntervention && (
        <InterventionLifecycle
          intervention={currentIntervention}
          evidenceList={evidenceList}
          verifications={verifications}
          inspections={inspections}
          alerts={alerts}
        />
      )}
        </>
      )}
    </div>
  );
};
