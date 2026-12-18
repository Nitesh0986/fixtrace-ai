import React, { useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, CheckCircle2, Wrench } from "lucide-react";
import { api, getApiErrorMessage } from "../services/api";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import { DemoTag, StatusBadge } from "../components/StatusBadge";
import { EmptyState } from "../components/ui/EmptyState";
import type { MaintenanceAlert } from "../types";

export const AlertsPage: React.FC = () => {
  const { canEdit } = useAuth();
  const { addToast } = useToast();
  const queryClient = useQueryClient();

  const [statusFilter, setStatusFilter] = useState("");
  const [severityFilter, setSeverityFilter] = useState("");

  const { data: alerts = [], isLoading, isError } = useQuery({
    queryKey: ["alerts", statusFilter, severityFilter],
    queryFn: async () => {
      const params = new URLSearchParams();
      if (statusFilter) params.set("status", statusFilter);
      if (severityFilter) params.set("severity", severityFilter);
      return (await api.get<MaintenanceAlert[]>(`/api/alerts?${params.toString()}`)).data;
    },
  });

  const updateAlertMutation = useMutation({
    mutationFn: async ({ id, status }: { id: number; status: string }) =>
      (await api.patch(`/api/alerts/${id}`, { status })).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["alerts"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-analytics"] });
      addToast("Alert status updated.", "success");
    },
    onError: (err) => addToast(getApiErrorMessage(err), "error"),
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold">Maintenance Alert Center</h1>
          <p className="text-sm text-[#94A3B8]">
            Monitor damaged, missing, obstructed, or overdue road safety assets and dispatch field maintenance.
          </p>
        </div>

        <div className="flex gap-2">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="bg-[#151F30] border border-slate-700 rounded-lg px-3 py-2 text-xs"
          >
            <option value="">All Alert Statuses</option>
            <option value="open">Open</option>
            <option value="acknowledged">Acknowledged</option>
            <option value="assigned">Assigned</option>
            <option value="resolved">Resolved</option>
          </select>

          <select
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="bg-[#151F30] border border-slate-700 rounded-lg px-3 py-2 text-xs"
          >
            <option value="">All Severities</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>
        </div>
      </div>

      {isError ? (
        <div className="bg-[#151F30] border border-[#FF5C68]/40 rounded-xl p-6 text-center text-xs text-[#FF5C68]">
          Unable to load maintenance alerts from backend API.
        </div>
      ) : isLoading ? (
        <div className="text-xs text-[#94A3B8] py-8 text-center">Loading maintenance alerts...</div>
      ) : alerts.length === 0 ? (
        <EmptyState
          icon={<AlertTriangle className="w-5 h-5" />}
          title="No Maintenance Alerts Active"
          description="No damaged, deteriorated, or overdue road safety infrastructure alerts match the current filter criteria."
          actionLabel="Log Field Inspection"
          actionTo="/app/inspections"
        />
      ) : (
        <div className="grid md:grid-cols-2 gap-4">
          {alerts.map((alert) => (
            <div
              key={alert.id}
              className="bg-[#151F30] border border-slate-800 rounded-xl p-5 space-y-3 flex flex-col justify-between"
            >
              <div className="space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <AlertTriangle
                      className={`w-4 h-4 ${
                        alert.severity === "critical" ? "text-[#FF5C68]" : "text-[#F5B942]"
                      }`}
                    />
                    <span className="font-mono text-xs font-bold text-[#35D6C5]">
                      {alert.intervention_code}
                    </span>
                    <DemoTag isDemo={alert.is_demo} />
                  </div>
                  <div className="flex items-center gap-1.5">
                    <StatusBadge value={alert.severity} />
                    <StatusBadge value={alert.status} />
                  </div>
                </div>

                <h3 className="font-display text-base font-semibold">{alert.title}</h3>
                <div className="text-xs text-[#94A3B8]">{alert.location_name}</div>
                <p className="text-xs text-slate-300 leading-relaxed">{alert.description}</p>

                {alert.recommendation && (
                  <div className="bg-[#101827] border border-slate-800 rounded-lg p-3 text-xs">
                    <span className="text-[#35D6C5] font-semibold">Recommendation: </span>
                    <span className="text-slate-200">{alert.recommendation}</span>
                  </div>
                )}
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 pt-3 border-t border-slate-800 text-xs">
                <Link
                  to={`/app/verification?interventionId=${alert.intervention_id}`}
                  className="text-[#35D6C5] hover:underline"
                >
                  Inspect Evidence →
                </Link>

                {canEdit && alert.status !== "resolved" && (
                  <div className="flex flex-wrap gap-1.5">
                    {alert.status === "open" && (
                      <button
                        type="button"
                        onClick={() =>
                          updateAlertMutation.mutate({ id: alert.id, status: "acknowledged" })
                        }
                        className="px-2.5 py-1 rounded bg-[#4D8DFF]/15 border border-[#4D8DFF]/40 text-[#4D8DFF] font-medium"
                      >
                        Acknowledge
                      </button>
                    )}
                    {alert.status !== "assigned" && (
                      <button
                        type="button"
                        onClick={() =>
                          updateAlertMutation.mutate({ id: alert.id, status: "assigned" })
                        }
                        className="px-2.5 py-1 rounded bg-[#35D6C5]/15 border border-[#35D6C5]/40 text-[#35D6C5] font-medium inline-flex items-center gap-1"
                      >
                        <Wrench className="w-3 h-3" /> Assign Crew
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() =>
                        updateAlertMutation.mutate({ id: alert.id, status: "resolved" })
                      }
                      className="px-2.5 py-1 rounded bg-[#35C98A]/15 border border-[#35C98A]/40 text-[#35C98A] font-medium inline-flex items-center gap-1"
                    >
                      <CheckCircle2 className="w-3 h-3" /> Resolve
                    </button>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
