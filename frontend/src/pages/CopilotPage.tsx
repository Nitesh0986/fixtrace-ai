import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  Bot,
  CheckCircle2,
  Cpu,
  Download,
  FileText,
  Lock,
  Send,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { api, getApiErrorMessage } from "../services/api";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import { StatusBadge } from "../components/StatusBadge";
import type { Intervention } from "../types";

interface CopilotRecommendation {
  action: string;
  responsible_roles: string[];
  requires_human_approval: boolean;
  rationale: string;
}

interface CopilotRecordRef {
  intervention_id: number;
  code: string;
  title: string;
  location: string;
  status: string;
  verification_status: string;
  priority_tier?: string | null;
  priority_score?: number | null;
  detail: string;
  evidence_refs: string[];
}

interface CopilotResponse {
  query: string;
  intent: string;
  role_scope: string;
  llm_provider: string;
  gemini_used: boolean;
  gemini_fallback_reason?: string | null;
  verified_database_facts: string[];
  ai_interpretation: string;
  missing_information: string[];
  recommendations_requiring_human_approval: CopilotRecommendation[];
  supporting_records: CopilotRecordRef[];
  confidence_or_uncertainty: string;
  responsible_ai_notice: string;
  generated_at: string;
}

interface PriorityItem {
  intervention_id: number;
  code: string;
  title: string;
  location_name: string;
  priority_score: number;
  priority_tier: string;
  reasons?: string[];
  recommended_next_inspection?: string;
  suggested_maintenance_action?: string;
  assigned_to_current_user?: boolean;
  disclaimer: string;
}

interface CopilotDecisionReport {
  generated_at: string;
  role_scope: string;
  is_demo_record: boolean;
  llm_provider: string;
  gemini_used: boolean;
  road_location: Record<string, string | number | null>;
  intervention_details: Record<string, string | number | null>;
  implementation_verification_status: Record<string, unknown>;
  inspection_findings: {
    id: number;
    inspection_date: string;
    condition: string;
    weather_condition: string;
    lighting_condition: string;
    notes?: string;
  }[];
  maintenance_history: {
    id: number;
    title: string;
    severity: string;
    status: string;
    age_days: number;
    assigned_to: string;
  }[];
  outstanding_issues: { id: number; severity: string; status: string; title: string }[];
  evidence_references: {
    id: number;
    file_type: string;
    evidence_source: string;
    image_quality_status: string;
    sha256_hash: string;
  }[];
  missing_information: string[];
  suggested_next_actions: CopilotRecommendation[];
  ai_interpretation: string;
  responsible_ai_notice: string;
}

const COPILOT_PROMPTS = [
  "Which road interventions require immediate human inspection?",
  "Which verified interventions have subsequently deteriorated?",
  "Which maintenance alerts are overdue?",
  "Which road locations have incomplete evidence?",
  "Summarize the inspection history of INT-001.",
  "Which interventions have insufficient verification evidence?",
  "Generate a summary of pending maintenance activities.",
  "What information is missing before evaluating intervention effectiveness?",
];

export const CopilotPage: React.FC = () => {
  const { user } = useAuth();
  const { addToast } = useToast();
  const queryClient = useQueryClient();

  const [question, setQuestion] = useState("");
  const [selectedId, setSelectedId] = useState<number>(0);
  const [response, setResponse] = useState<CopilotResponse | null>(null);
  const [activeTab, setActiveTab] = useState<"priorities" | "brief">("priorities");

  const canEscalate = !!user && ["admin", "authority", "inspector"].includes(user.role);

  const { data: interventions = [] } = useQuery({
    queryKey: ["interventions"],
    queryFn: async () => (await api.get<Intervention[]>("/api/interventions")).data,
  });

  useEffect(() => {
    if (!selectedId && interventions.length > 0) {
      setSelectedId(interventions[0].id);
    }
  }, [interventions, selectedId]);

  const {
    data: priorityData,
    isLoading: prioritiesLoading,
    isError: prioritiesError,
  } = useQuery({
    queryKey: ["copilot-priorities", user?.id],
    enabled: !!user,
    queryFn: async () =>
      (await api.get<{ role: string; role_scope: string; priorities: PriorityItem[] }>("/api/copilot/priorities"))
        .data,
  });

  const { data: decisionBrief, isFetching: briefLoading } = useQuery({
    queryKey: ["copilot-brief", selectedId, user?.id],
    enabled: !!user && selectedId > 0 && activeTab === "brief",
    queryFn: async () =>
      (await api.get<CopilotDecisionReport>(`/api/copilot/report/${selectedId}`)).data,
  });

  const queryMutation = useMutation({
    mutationFn: async (q: string) =>
      (await api.post<CopilotResponse>("/api/copilot/query", { question: q, use_gemini: true })).data,
    onSuccess: (data) => setResponse(data),
    onError: (err) => addToast(getApiErrorMessage(err), "error"),
  });

  const summarizeMutation = useMutation({
    mutationFn: async (id: number) =>
      (await api.post<CopilotResponse>("/api/copilot/summarize", { intervention_id: id, use_gemini: true })).data,
    onSuccess: (data) => {
      setResponse(data);
      addToast("Evidence summary compiled from live records.", "success");
    },
    onError: (err) => addToast(getApiErrorMessage(err), "error"),
  });

  const escalateMutation = useMutation({
    mutationFn: async (id: number) =>
      (
        await api.post(`/api/copilot/actions/escalate`, null, {
          params: {
            intervention_id: id,
            reason: "Authorized human escalation from AI Copilot priority queue.",
          },
        })
      ).data,
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ["alerts"] });
      queryClient.invalidateQueries({ queryKey: ["copilot-priorities"] });
      addToast(`Human-approved escalation logged for ${res.intervention_code}.`, "success");
    },
    onError: (err) => addToast(getApiErrorMessage(err), "error"),
  });

  const downloadCopilotPdf = async () => {
    if (!selectedId) return;
    try {
      const res = await api.get(`/api/copilot/report/${selectedId}/pdf`, { responseType: "blob" });
      const url = window.URL.createObjectURL(new Blob([res.data], { type: "application/pdf" }));
      const a = document.createElement("a");
      a.href = url;
      a.download = `FIXTRACE_Copilot_Brief_${selectedId}.pdf`;
      a.click();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      addToast(getApiErrorMessage(err), "error");
    }
  };

  if (!user) {
    return (
      <div className="bg-[#151F30] border border-slate-800 rounded-2xl p-8 text-center space-y-4">
        <Lock className="w-8 h-8 mx-auto text-[#35D6C5]" />
        <h1 className="font-display text-2xl font-bold">Role-Aware AI Decision Copilot</h1>
        <p className="text-sm text-[#94A3B8] max-w-lg mx-auto">
          The AI Copilot enforces server-side RBAC across authority, inspector, maintenance, and evaluator roles. Sign in to query database-grounded road safety briefs.
        </p>
        <Link
          to="/login"
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-[#35D6C5] text-[#080D18] font-semibold text-xs"
        >
          Sign In to Open Copilot
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header & Role Scope */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="font-display text-2xl font-bold">FIXTRACE AI Decision Copilot</h1>
            <StatusBadge value={user.role} />
          </div>
          <p className="text-sm text-[#94A3B8]">
            {priorityData?.role_scope || "Database-grounded operational intelligence with mandatory human approval safeguards."}
          </p>
        </div>

        <div className="flex items-center gap-2">
          <select
            aria-label="Select intervention for Copilot summary"
            value={selectedId}
            onChange={(e) => setSelectedId(Number(e.target.value))}
            className="bg-[#151F30] border border-slate-700 rounded-lg px-3 py-2 text-xs text-[#F4F7FC]"
          >
            {interventions.map((i) => (
              <option key={i.id} value={i.id}>
                {i.code} — {i.title}
              </option>
            ))}
          </select>

          <button
            type="button"
            disabled={!selectedId || summarizeMutation.isPending}
            onClick={() => summarizeMutation.mutate(selectedId)}
            className="px-3.5 py-2 rounded-lg bg-[#151F30] border border-[#35D6C5]/40 text-[#35D6C5] text-xs font-semibold hover:bg-[#35D6C5]/10"
          >
            {summarizeMutation.isPending ? "Summarizing..." : "Summarize Site Evidence"}
          </button>

          <button
            type="button"
            disabled={!selectedId}
            onClick={downloadCopilotPdf}
            className="px-3.5 py-2 rounded-lg bg-[#35D6C5] text-[#080D18] text-xs font-semibold hover:bg-[#2bc0b0] inline-flex items-center gap-1.5"
          >
            <Download className="w-3.5 h-3.5" /> Copilot Brief PDF
          </button>
        </div>
      </div>

      {/* Responsible AI Banner */}
      <div className="bg-[#4D8DFF]/10 border border-[#4D8DFF]/30 rounded-xl p-3.5 flex items-start gap-3 text-xs text-slate-200">
        <ShieldAlert className="w-4 h-4 text-[#4D8DFF] shrink-0 mt-0.5" />
        <div>
          <strong className="text-[#4D8DFF]">Responsible Decision-Support Guardrail:</strong> AI outputs separate verified SQL records from AI synthesis, flag missing evidence, and require human authority approval before any verification sign-off, alert escalation, or safety claim.
        </div>
      </div>

      <div className="grid xl:grid-cols-12 gap-6 items-start">
        {/* LEFT: Natural Language Query & Epistemic Breakdown */}
        <div className="xl:col-span-7 space-y-5">
          <div className="bg-[#151F30] border border-slate-800 rounded-xl p-5 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Bot className="w-4 h-4 text-[#35D6C5]" />
                <h2 className="text-sm font-semibold">Ask FIXTRACE Operations Copilot</h2>
              </div>
              <span className="text-[11px] text-[#35D6C5] inline-flex items-center gap-1">
                <Sparkles className="w-3 h-3" /> SQL + Optional Gemini
              </span>
            </div>

            <div className="flex flex-wrap gap-1.5">
              {COPILOT_PROMPTS.map((p) => (
                <button
                  key={p}
                  type="button"
                  onClick={() => {
                    setQuestion(p);
                    queryMutation.mutate(p);
                  }}
                  className="text-[11px] px-2.5 py-1 rounded-md bg-[#101827] border border-slate-700/80 text-slate-300 hover:border-[#35D6C5] hover:text-[#35D6C5] transition-colors text-left"
                >
                  {p}
                </button>
              ))}
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (question.trim().length >= 2) queryMutation.mutate(question);
              }}
              className="flex flex-col sm:flex-row gap-2"
            >
              <input
                type="text"
                aria-label="Ask FIXTRACE AI Copilot"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="Ask about urgent inspections, deteriorated assets, overdue alerts, or INT-001 history..."
                className="flex-1 bg-[#080D18] border border-slate-700 rounded-lg px-3.5 py-2.5 text-xs text-[#F4F7FC] placeholder:text-slate-500 focus:outline-none focus:border-[#35D6C5]"
              />
              <button
                type="submit"
                disabled={queryMutation.isPending || question.trim().length < 2}
                className="px-4 py-2.5 rounded-lg bg-[#35D6C5] text-[#080D18] font-semibold text-xs hover:bg-[#2bc0b0] disabled:opacity-50 inline-flex items-center justify-center gap-1.5"
              >
                <Send className="w-3.5 h-3.5" />
                {queryMutation.isPending ? "Analyzing..." : "Query Copilot"}
              </button>
            </form>
          </div>

          {response && (
            <div className="space-y-4">
              {/* AI Interpretation + Provider Meta */}
              <div className="bg-[#151F30] border border-slate-800 rounded-xl p-5 space-y-3 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Cpu className="w-4 h-4 text-[#35D6C5]" />
                    <span className="font-semibold text-[#F4F7FC]">AI Interpretation</span>
                    <span className="px-2 py-0.5 rounded bg-[#101827] border border-slate-700 font-mono text-[10px] text-[#35D6C5]">
                      {response.llm_provider}
                    </span>
                  </div>
                  <span className="text-[10px] text-[#94A3B8] uppercase">Intent: {response.intent.replace(/_/g, " ")}</span>
                </div>
                <p className="text-sm text-[#F4F7FC] leading-relaxed">{response.ai_interpretation}</p>
                {response.gemini_fallback_reason && (
                  <div className="text-[11px] text-[#94A3B8] bg-[#101827] border border-slate-800 rounded px-2.5 py-1.5">
                    Fallback Mode: {response.gemini_fallback_reason}
                  </div>
                )}
                <div className="text-[11px] text-amber-200/90 bg-[#F5B942]/10 border border-[#F5B942]/25 rounded px-2.5 py-1.5">
                  {response.confidence_or_uncertainty}
                </div>
              </div>

              {/* Facts vs Missing Info */}
              <div className="grid md:grid-cols-2 gap-4 text-xs">
                <div className="bg-[#151F30] border border-[#35C98A]/30 rounded-xl p-4 space-y-2">
                  <div className="font-semibold text-[#35C98A] flex items-center gap-1.5">
                    <CheckCircle2 className="w-4 h-4" /> Verified Database Facts
                  </div>
                  <ul className="list-disc pl-4 space-y-1 text-slate-200">
                    {response.verified_database_facts.map((f, idx) => (
                      <li key={idx}>{f}</li>
                    ))}
                  </ul>
                </div>

                <div className="bg-[#151F30] border border-[#F5B942]/30 rounded-xl p-4 space-y-2">
                  <div className="font-semibold text-[#F5B942] flex items-center gap-1.5">
                    <AlertTriangle className="w-4 h-4" /> Missing Information &amp; Gaps
                  </div>
                  <ul className="list-disc pl-4 space-y-1 text-amber-100/90">
                    {response.missing_information.map((m, idx) => (
                      <li key={idx}>{m}</li>
                    ))}
                  </ul>
                </div>
              </div>

              {/* Recommendations Requiring Human Approval */}
              <div className="bg-[#151F30] border border-slate-800 rounded-xl p-4 space-y-2.5 text-xs">
                <div className="font-semibold text-[#F4F7FC] flex items-center gap-1.5">
                  <ShieldCheck className="w-4 h-4 text-[#35D6C5]" /> Recommendations Requiring Human Approval
                </div>
                {response.recommendations_requiring_human_approval.map((rec, idx) => (
                  <div key={idx} className="bg-[#101827] border border-slate-800 rounded-lg p-3 space-y-1">
                    <div className="font-medium text-[#F4F7FC]">{rec.action}</div>
                    <div className="text-[11px] text-[#94A3B8]">
                      Rationale: {rec.rationale} • Authorized Roles: {rec.responsible_roles.join(", ")}
                    </div>
                  </div>
                ))}
              </div>

              {/* Supporting Database Records */}
              {response.supporting_records.length > 0 && (
                <div className="bg-[#151F30] border border-slate-800 rounded-xl p-4 space-y-2.5 text-xs">
                  <div className="font-semibold text-[#F4F7FC]">Retrieved Supporting Records</div>
                  <div className="divide-y divide-slate-800">
                    {response.supporting_records.map((r) => (
                      <div key={r.code} className="py-2.5 flex flex-wrap items-center justify-between gap-2">
                        <div>
                          <span className="font-mono font-bold text-[#35D6C5] mr-2">{r.code}</span>
                          <span className="font-medium text-[#F4F7FC]">{r.title}</span>
                          <div className="text-[11px] text-[#94A3B8]">
                            {r.location} • {r.detail}
                          </div>
                        </div>
                        <div className="flex items-center gap-2">
                          {r.priority_score != null && (
                            <span className="px-2 py-0.5 rounded bg-[#080D18] border border-slate-700 font-mono text-[10px]">
                              Priority {r.priority_score}/100
                            </span>
                          )}
                          <Link
                            to={`/app/verification?interventionId=${r.intervention_id}`}
                            className="text-[11px] text-[#35D6C5] hover:underline"
                          >
                            Review Evidence
                          </Link>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        {/* RIGHT: Explainable Priority Queue & 9-Section Decision Brief */}
        <div className="xl:col-span-5 space-y-4">
          <div className="grid grid-cols-2 gap-1.5 bg-[#151F30] p-1 rounded-xl border border-slate-800 text-xs">
            <button
              type="button"
              onClick={() => setActiveTab("priorities")}
              className={`py-2 rounded-lg font-semibold ${
                activeTab === "priorities" ? "bg-[#35D6C5] text-[#080D18]" : "text-[#94A3B8]"
              }`}
            >
              Priority Decision Queue
            </button>
            <button
              type="button"
              onClick={() => setActiveTab("brief")}
              className={`py-2 rounded-lg font-semibold inline-flex items-center justify-center gap-1.5 ${
                activeTab === "brief" ? "bg-[#35D6C5] text-[#080D18]" : "text-[#94A3B8]"
              }`}
            >
              <FileText className="w-3.5 h-3.5" /> 9-Section Brief
            </button>
          </div>

          {activeTab === "priorities" ? (
            <div className="bg-[#151F30] border border-slate-800 rounded-xl p-4 space-y-3 text-xs">
              <div>
                <h2 className="text-sm font-semibold">Explainable Maintenance &amp; Inspection Queue</h2>
                <p className="text-[11px] text-[#94A3B8]">
                  Heuristic rule index (0–100) — NOT a validated crash probability prediction.
                </p>
              </div>

              {prioritiesLoading ? (
                <div className="py-8 text-center text-[#94A3B8]">Calculating rule-based priorities...</div>
              ) : prioritiesError ? (
                <div className="py-6 text-center text-[#FF5C68]">Failed to load priority queue.</div>
              ) : (
                <div className="space-y-3 max-h-[650px] overflow-y-auto pr-1">
                  {(priorityData?.priorities || []).slice(0, 8).map((item) => (
                    <div key={item.code} className="bg-[#101827] border border-slate-800 rounded-lg p-3 space-y-2">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <div className="flex items-center gap-2">
                            <span className="font-mono font-bold text-[#35D6C5]">{item.code}</span>
                            {item.assigned_to_current_user && (
                              <span className="px-1.5 py-0.5 rounded bg-[#4D8DFF]/20 text-[#4D8DFF] text-[10px]">
                                Assigned to You
                              </span>
                            )}
                          </div>
                          <div className="font-semibold text-[#F4F7FC]">{item.title}</div>
                          <div className="text-[11px] text-[#94A3B8]">{item.location_name}</div>
                        </div>
                        <div className="text-right shrink-0">
                          <div className="font-display text-lg font-bold text-[#F5B942]">{item.priority_score}</div>
                          <div className="text-[10px] text-[#94A3B8]">{item.priority_tier}</div>
                        </div>
                      </div>

                      {item.reasons && item.reasons.length > 0 && (
                        <ul className="list-disc pl-4 text-[11px] text-slate-300 space-y-0.5">
                          {item.reasons.map((rs, idx) => (
                            <li key={idx}>{rs}</li>
                          ))}
                        </ul>
                      )}

                      <div className="text-[11px] text-[#35D6C5]">
                        Next Check: {item.recommended_next_inspection}
                      </div>
                      <div className="text-[11px] text-[#94A3B8]">
                        Suggested Action: {item.suggested_maintenance_action}
                      </div>

                      {canEscalate && (
                        <button
                          type="button"
                          disabled={escalateMutation.isPending}
                          onClick={() => escalateMutation.mutate(item.intervention_id)}
                          className="mt-1 px-2.5 py-1 rounded bg-[#151F30] border border-slate-700 hover:border-[#F5B942] text-[11px] text-slate-200"
                        >
                          Human-Approve Escalation Alert
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : (
            <div className="bg-[#151F30] border border-slate-800 rounded-xl p-4 space-y-3 text-xs">
              {selectedId === 0 ? (
                <div className="py-8 text-center text-[#94A3B8]">
                  Register an intervention first to generate a 9-section decision brief.
                </div>
              ) : briefLoading || !decisionBrief ? (
                <div className="py-8 text-center text-[#94A3B8]">Compiling 9-section decision brief...</div>
              ) : (
                <div className="space-y-3">
                  <div className="flex items-center justify-between border-b border-slate-800 pb-2">
                    <div>
                      <span className="font-mono font-bold text-[#35D6C5]">
                        {String(decisionBrief.intervention_details.code)}
                      </span>
                      <div className="font-semibold text-[#F4F7FC]">
                        {String(decisionBrief.intervention_details.title)}
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={downloadCopilotPdf}
                      className="px-2.5 py-1 rounded bg-[#35D6C5] text-[#080D18] font-semibold text-[11px]"
                    >
                      PDF
                    </button>
                  </div>

                  <div className="space-y-2">
                    <div>
                      <strong className="text-[#35D6C5]">1-2. Location &amp; Details:</strong>{" "}
                      {String(decisionBrief.road_location.name)} ({String(decisionBrief.road_location.road_category)}) —{" "}
                      {String(decisionBrief.intervention_details.status)}
                    </div>
                    <div>
                      <strong className="text-[#35D6C5]">3. Verification:</strong>{" "}
                      {String(decisionBrief.implementation_verification_status.verification_status)} (
                      {String(decisionBrief.implementation_verification_status.latest_model)})
                    </div>
                    <div>
                      <strong className="text-[#35D6C5]">4. Inspection Findings:</strong>{" "}
                      {decisionBrief.inspection_findings.length} recorded
                    </div>
                    <div>
                      <strong className="text-[#35D6C5]">5-6. Maintenance &amp; Issues:</strong>{" "}
                      {decisionBrief.maintenance_history.length} total alerts / {decisionBrief.outstanding_issues.length} open
                    </div>
                    <div>
                      <strong className="text-[#35D6C5]">7. Evidence Files:</strong>{" "}
                      {decisionBrief.evidence_references.length} file(s) with SHA-256 hashes
                    </div>
                    <div>
                      <strong className="text-[#F5B942]">8. Missing Information:</strong>
                      <ul className="list-disc pl-4 text-amber-200/90 mt-1">
                        {decisionBrief.missing_information.map((m, i) => (
                          <li key={i}>{m}</li>
                        ))}
                      </ul>
                    </div>
                    <div>
                      <strong className="text-[#35C98A]">9. Suggested Next Actions (Approval Required):</strong>
                      <ul className="list-disc pl-4 text-slate-200 mt-1">
                        {decisionBrief.suggested_next_actions.map((a, i) => (
                          <li key={i}>{a.action}</li>
                        ))}
                      </ul>
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
