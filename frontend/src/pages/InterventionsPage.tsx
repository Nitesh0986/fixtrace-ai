import React, { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Edit3, Eye, Layers, Plus, RefreshCw, Search, Trash2, X } from "lucide-react";
import { api, getApiErrorMessage } from "../services/api";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import { InterventionLifecycle } from "../components/InterventionLifecycle";
import { DemoTag, StatusBadge } from "../components/StatusBadge";
import { Button } from "../components/ui/Button";
import { ConfirmDialog } from "../components/ui/ConfirmDialog";
import { EmptyState } from "../components/ui/EmptyState";
import type { Authority, Intervention } from "../types";

const interventionSchema = z.object({
  title: z.string().min(3, "Title must be at least 3 characters"),
  identified_hazard: z.string().min(3, "Describe the road hazard"),
  severity: z.enum(["low", "medium", "high", "critical"]),
  intervention_type: z.string().min(2),
  expected_outcome: z.string().min(3, "Specify expected outcome"),
  expected_safety_improvement: z.string().optional(),
  responsible_authority_id: z.coerce.number().optional(),
  status: z.enum(["planned", "in_progress", "implemented", "under_inspection", "maintenance_required", "closed"]),
  target_completion_date: z.string().optional(),
  description: z.string().optional(),
  location_name: z.string().min(2, "Location name is required"),
  road_category: z.string().min(2),
  road_type: z.string().min(2),
  highway_code: z.string().optional(),
  district: z.string().optional(),
  state: z.string().optional(),
  latitude: z.coerce.number().min(-90).max(90),
  longitude: z.coerce.number().min(-180).max(180),
});

type InterventionFormValues = z.infer<typeof interventionSchema>;

const INFRA_TYPES = [
  "speed_limit_sign",
  "warning_sign",
  "chevron_sign",
  "road_markings",
  "pedestrian_crossing",
  "crash_barrier",
  "rumble_strips",
  "streetlight",
];

export const InterventionsPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const { user, canEdit } = useAuth();
  const { addToast } = useToast();
  const queryClient = useQueryClient();
  const canCreate = !!user && ["admin", "authority", "inspector"].includes(user.role);
  const canDelete = !!user && ["admin", "authority"].includes(user.role);

  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState(searchParams.get("status") || "");
  const [verifFilter, setVerifFilter] = useState(searchParams.get("verification_status") || "");
  const [typeFilter, setTypeFilter] = useState("");
  const [sortOrder, setSortOrder] = useState<"desc" | "asc">("desc");
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<Intervention | null>(null);
  const [viewing, setViewing] = useState<Intervention | null>(null);
  const [deleting, setDeleting] = useState<Intervention | null>(null);

  useEffect(() => {
    const t = setTimeout(() => setDebouncedSearch(search), 250);
    return () => clearTimeout(t);
  }, [search]);

  const { data: interventions = [], isLoading, isError, refetch } = useQuery({
    queryKey: ["interventions", debouncedSearch, statusFilter, verifFilter, typeFilter, sortOrder],
    queryFn: async () => {
      const params = new URLSearchParams();
      if (debouncedSearch) params.set("search", debouncedSearch);
      if (statusFilter) params.set("status", statusFilter);
      if (verifFilter) params.set("verification_status", verifFilter);
      if (typeFilter) params.set("intervention_type", typeFilter);
      params.set("sort_by", "created_at");
      params.set("sort_order", sortOrder);
      return (await api.get<Intervention[]>(`/api/interventions?${params.toString()}`)).data;
    },
  });

  const { data: authorities = [] } = useQuery({
    queryKey: ["authorities"],
    queryFn: async () => (await api.get<Authority[]>("/api/authorities")).data,
  });

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<InterventionFormValues>({
    resolver: zodResolver(interventionSchema),
    defaultValues: {
      severity: "high",
      intervention_type: "speed_limit_sign",
      status: "planned",
      road_category: "National Highway",
      road_type: "4-Lane Divided",
      state: "Tamil Nadu",
      latitude: 12.8231,
      longitude: 80.0442,
    },
  });

  const saveMutation = useMutation({
    mutationFn: async (values: InterventionFormValues) => {
      const payload = {
        title: values.title,
        identified_hazard: values.identified_hazard,
        severity: values.severity,
        intervention_type: values.intervention_type,
        expected_outcome: values.expected_outcome,
        expected_safety_improvement: values.expected_safety_improvement || undefined,
        responsible_authority_id: values.responsible_authority_id || undefined,
        status: values.status,
        target_completion_date: values.target_completion_date || undefined,
        description: values.description || undefined,
        location: {
          name: values.location_name,
          road_category: values.road_category,
          road_type: values.road_type,
          highway_code: values.highway_code || undefined,
          district: values.district || undefined,
          state: values.state || undefined,
          latitude: values.latitude,
          longitude: values.longitude,
        },
      };
      if (editing) {
        return (await api.put(`/api/interventions/${editing.id}`, payload)).data;
      }
      return (await api.post("/api/interventions", payload)).data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["interventions"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-analytics"] });
      addToast(editing ? "Intervention updated." : "New road safety intervention registered.", "success");
      setModalOpen(false);
      setEditing(null);
      reset();
    },
    onError: (err) => addToast(getApiErrorMessage(err), "error"),
  });

  const deleteMutation = useMutation({
    mutationFn: async (id: number) => (await api.delete(`/api/interventions/${id}`)).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["interventions"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-analytics"] });
      addToast("Intervention deleted.", "success");
      setDeleting(null);
    },
    onError: (err) => addToast(getApiErrorMessage(err), "error"),
  });

  const openCreate = () => {
    setEditing(null);
    reset({
      title: "",
      identified_hazard: "",
      severity: "high",
      intervention_type: "speed_limit_sign",
      expected_outcome: "",
      status: "planned",
      location_name: "",
      road_category: "National Highway",
      road_type: "2-Lane Undivided",
      state: "Tamil Nadu",
      latitude: 12.8231,
      longitude: 80.0442,
    });
    setModalOpen(true);
  };

  const openEdit = (item: Intervention) => {
    setEditing(item);
    reset({
      title: item.title,
      identified_hazard: item.identified_hazard,
      severity: item.severity,
      intervention_type: item.intervention_type,
      expected_outcome: item.expected_outcome,
      expected_safety_improvement: item.expected_safety_improvement || "",
      responsible_authority_id: item.responsible_authority_id || undefined,
      status: item.status as InterventionFormValues["status"],
      target_completion_date: item.target_completion_date || "",
      description: item.description || "",
      location_name: item.location.name,
      road_category: item.location.road_category,
      road_type: item.location.road_type,
      highway_code: item.location.highway_code || "",
      district: item.location.district || "",
      state: item.location.state || "",
      latitude: item.location.latitude,
      longitude: item.location.longitude,
    });
    setModalOpen(true);
  };

  const countText = useMemo(() => `${interventions.length} intervention record(s)`, [interventions.length]);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold">Intervention Registry</h1>
          <p className="text-sm text-[#94A3B8]">
            Stage 1 & 2: Register hazardous road locations, corrective countermeasures, GPS coordinates, and authorities.
          </p>
        </div>

        {canCreate && (
          <Button variant="primary" onClick={openCreate} icon={<Plus className="w-4 h-4" />}>
            Register Intervention
          </Button>
        )}
      </div>

      {/* Filter Bar */}
      <div className="bg-[#151F30] border border-slate-800 rounded-xl p-4 grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="relative">
          <Search className="w-4 h-4 text-[#94A3B8] absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by code, hazard, or road..."
            className="w-full bg-[#080D18] border border-slate-700 rounded-lg pl-9 pr-3 py-2 text-xs text-[#F4F7FC] focus:outline-none focus:border-[#35D6C5]"
          />
        </div>

        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="bg-[#080D18] border border-slate-700 rounded-lg px-3 py-2 text-xs"
        >
          <option value="">All Lifecycle Statuses</option>
          <option value="planned">Planned</option>
          <option value="in_progress">In Progress</option>
          <option value="implemented">Implemented</option>
          <option value="under_inspection">Under Inspection</option>
          <option value="maintenance_required">Maintenance Required</option>
          <option value="closed">Closed</option>
        </select>

        <select
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          className="bg-[#080D18] border border-slate-700 rounded-lg px-3 py-2 text-xs"
        >
          <option value="">All Categories</option>
          {INFRA_TYPES.map((t) => (
            <option key={t} value={t}>
              {t.replace(/_/g, " ")}
            </option>
          ))}
        </select>

        <select
          value={sortOrder}
          onChange={(e) => setSortOrder(e.target.value as "asc" | "desc")}
          className="bg-[#080D18] border border-slate-700 rounded-lg px-3 py-2 text-xs"
        >
          <option value="desc">Newest First</option>
          <option value="asc">Oldest First</option>
        </select>
      </div>

      {/* Table */}
      <div className="bg-[#151F30] border border-slate-800 rounded-xl overflow-hidden">
        <div className="px-4 py-2.5 border-b border-slate-800 text-xs text-[#94A3B8] flex justify-between">
          <span>{countText}</span>
          {!canEdit && <span className="text-[#F5B942]">Read-only mode — sign in to create or edit records</span>}
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#101827] text-[#94A3B8] uppercase tracking-wider text-[11px]">
              <tr>
                <th className="px-4 py-3">Code</th>
                <th className="px-4 py-3">Intervention & Location</th>
                <th className="px-4 py-3">Category</th>
                <th className="px-4 py-3">Severity</th>
                <th className="px-4 py-3">Lifecycle Status</th>
                <th className="px-4 py-3">AI Verification</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/80">
              {isError ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-[#FF5C68]">
                    <div className="inline-flex items-center gap-3">
                      <span>Failed to load interventions from the backend API.</span>
                      <button
                        type="button"
                        onClick={() => refetch()}
                        className="px-3 py-1 rounded bg-[#101827] border border-slate-700 text-[#F4F7FC] inline-flex items-center gap-1"
                      >
                        <RefreshCw className="w-3 h-3" /> Retry
                      </button>
                    </div>
                  </td>
                </tr>
              ) : isLoading ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-[#94A3B8]">
                    Loading interventions...
                  </td>
                </tr>
              ) : interventions.length === 0 ? (
                <tr>
                  <td colSpan={7} className="p-6">
                    <EmptyState
                      icon={<Layers className="w-5 h-5" />}
                      title={
                        debouncedSearch || statusFilter || verifFilter || typeFilter
                          ? "No Matching Interventions"
                          : "No Road Interventions Registered Yet"
                      }
                      description={
                        debouncedSearch || statusFilter || verifFilter || typeFilter
                          ? "Adjust or clear active filters to inspect other road corridors."
                          : "Start by registering a hazardous road corridor, GPS coordinates, and corrective safety intervention."
                      }
                      actionLabel={canCreate ? "Register First Intervention" : undefined}
                      onAction={canCreate ? openCreate : undefined}
                    />
                  </td>
                </tr>
              ) : (
                interventions.map((item) => (
                  <tr key={item.id} className="hover:bg-[#101827]/60">
                    <td className="px-4 py-3 font-mono font-bold text-[#35D6C5] whitespace-nowrap">
                      <div>{item.code}</div>
                      <DemoTag isDemo={item.is_demo} />
                    </td>
                    <td className="px-4 py-3 max-w-xs">
                      <div className="font-semibold text-[#F4F7FC]">{item.title}</div>
                      <div className="text-[#94A3B8] truncate">{item.location.name}</div>
                    </td>
                    <td className="px-4 py-3 text-slate-300 whitespace-nowrap">
                      {item.intervention_type.replace(/_/g, " ")}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge value={item.severity} />
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge value={item.status} />
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge value={item.verification_status} />
                    </td>
                    <td className="px-4 py-3 text-right whitespace-nowrap">
                      <div className="inline-flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => setViewing(item)}
                          className="p-1.5 rounded bg-[#101827] border border-slate-700 hover:border-[#35D6C5] text-slate-300"
                          aria-label={`View details for ${item.code}`}
                          title="View details"
                        >
                          <Eye className="w-3.5 h-3.5" />
                        </button>
                        {canEdit && (
                          <button
                            type="button"
                            onClick={() => openEdit(item)}
                            className="p-1.5 rounded bg-[#101827] border border-slate-700 hover:border-[#4D8DFF] text-slate-300"
                            aria-label={`Edit ${item.code}`}
                            title="Edit"
                          >
                            <Edit3 className="w-3.5 h-3.5" />
                          </button>
                        )}
                        {canDelete && (
                          <button
                            type="button"
                            onClick={() => setDeleting(item)}
                            className="p-1.5 rounded bg-[#101827] border border-slate-700 hover:border-[#FF5C68] text-slate-300 hover:text-[#FF5C68]"
                            aria-label={`Delete ${item.code}`}
                            title="Delete"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Create / Edit Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-[#101827] border border-slate-800 rounded-2xl w-full max-w-2xl max-h-[90vh] overflow-y-auto p-6 space-y-5">
            <div className="flex items-center justify-between">
              <h2 className="font-display text-xl font-bold">
                {editing ? `Edit ${editing.code}` : "Register Hazardous Location & Intervention"}
              </h2>
              <button
                type="button"
                onClick={() => setModalOpen(false)}
                className="p-1.5 rounded bg-[#151F30] text-slate-400 hover:text-white"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleSubmit((v) => saveMutation.mutate(v))} className="space-y-4 text-xs">
              <div className="grid sm:grid-cols-2 gap-3">
                <div className="sm:col-span-2">
                  <label className="block text-[#94A3B8] mb-1">Intervention Title *</label>
                  <input
                    {...register("title")}
                    className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-3 py-2 text-[#F4F7FC]"
                  />
                  {errors.title && <p className="text-[#FF5C68] mt-1">{errors.title.message}</p>}
                </div>

                <div>
                  <label className="block text-[#94A3B8] mb-1">Intervention Type *</label>
                  <select {...register("intervention_type")} className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-3 py-2">
                    {INFRA_TYPES.map((t) => (
                      <option key={t} value={t}>
                        {t.replace(/_/g, " ")}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-[#94A3B8] mb-1">Severity *</label>
                  <select {...register("severity")} className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-3 py-2">
                    <option value="low">Low</option>
                    <option value="medium">Medium</option>
                    <option value="high">High</option>
                    <option value="critical">Critical</option>
                  </select>
                </div>

                <div className="sm:col-span-2">
                  <label className="block text-[#94A3B8] mb-1">Identified Hazard *</label>
                  <input
                    {...register("identified_hazard")}
                    className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-3 py-2"
                  />
                  {errors.identified_hazard && <p className="text-[#FF5C68] mt-1">{errors.identified_hazard.message}</p>}
                </div>

                <div className="sm:col-span-2">
                  <label className="block text-[#94A3B8] mb-1">Expected Outcome *</label>
                  <input
                    {...register("expected_outcome")}
                    className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-3 py-2"
                  />
                  {errors.expected_outcome && <p className="text-[#FF5C68] mt-1">{errors.expected_outcome.message}</p>}
                </div>

                <div>
                  <label className="block text-[#94A3B8] mb-1">Responsible Authority</label>
                  <select {...register("responsible_authority_id")} className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-3 py-2">
                    <option value="">Select Authority</option>
                    {authorities.map((a) => (
                      <option key={a.id} value={a.id}>
                        {a.name}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-[#94A3B8] mb-1">Lifecycle Status</label>
                  <select {...register("status")} className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-3 py-2">
                    <option value="planned">Planned</option>
                    <option value="in_progress">In Progress</option>
                    <option value="implemented">Implemented</option>
                    <option value="under_inspection">Under Inspection</option>
                    <option value="maintenance_required">Maintenance Required</option>
                    <option value="closed">Closed</option>
                  </select>
                </div>

                <div className="sm:col-span-2 border-t border-slate-800 pt-3 font-semibold text-[#35D6C5]">
                  Road Location & GPS Coordinates
                </div>

                <div className="sm:col-span-2">
                  <label className="block text-[#94A3B8] mb-1">Location Name *</label>
                  <input
                    {...register("location_name")}
                    className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-3 py-2"
                  />
                  {errors.location_name && <p className="text-[#FF5C68] mt-1">{errors.location_name.message}</p>}
                </div>

                <div>
                  <label className="block text-[#94A3B8] mb-1">Road Category</label>
                  <select {...register("road_category")} className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-3 py-2">
                    <option value="National Highway">National Highway</option>
                    <option value="State Highway">State Highway</option>
                    <option value="Rural Road">Rural Road</option>
                    <option value="Urban Arterial">Urban Arterial</option>
                  </select>
                </div>

                <div>
                  <label className="block text-[#94A3B8] mb-1">Road Type</label>
                  <input
                    {...register("road_type")}
                    className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-3 py-2"
                  />
                </div>

                <div>
                  <label className="block text-[#94A3B8] mb-1">Latitude *</label>
                  <input
                    type="number"
                    step="0.00001"
                    {...register("latitude")}
                    className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-3 py-2"
                  />
                </div>

                <div>
                  <label className="block text-[#94A3B8] mb-1">Longitude *</label>
                  <input
                    type="number"
                    step="0.00001"
                    {...register("longitude")}
                    className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-3 py-2"
                  />
                </div>

                <div className="sm:col-span-2">
                  <label className="block text-[#94A3B8] mb-1">Description</label>
                  <textarea
                    rows={2}
                    {...register("description")}
                    className="w-full bg-[#080D18] border border-slate-700 rounded-lg px-3 py-2"
                  />
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="px-4 py-2 rounded-lg bg-[#151F30] border border-slate-700 text-slate-300"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saveMutation.isPending}
                  className="px-5 py-2 rounded-lg bg-[#35D6C5] text-[#080D18] font-semibold hover:bg-[#2bc0b0]"
                >
                  {saveMutation.isPending ? "Saving..." : editing ? "Update Intervention" : "Create Intervention"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Detail Modal */}
      {viewing && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-[#101827] border border-slate-800 rounded-2xl w-full max-w-4xl max-h-[90vh] overflow-y-auto p-6 space-y-4 text-xs">
            <div className="flex items-start justify-between">
              <div>
                <span className="font-mono font-bold text-[#35D6C5]">{viewing.code}</span>
                <h2 className="font-display text-lg font-bold mt-1">{viewing.title}</h2>
              </div>
              <button
                type="button"
                aria-label="Close intervention detail dialog"
                onClick={() => setViewing(null)}
                className="p-1.5 rounded bg-[#151F30]"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="flex flex-wrap gap-2">
              <StatusBadge value={viewing.severity} />
              <StatusBadge value={viewing.status} />
              <StatusBadge value={viewing.verification_status} />
              <DemoTag isDemo={viewing.is_demo} />
            </div>
            <div className="space-y-2 bg-[#151F30] border border-slate-800 rounded-xl p-4">
              <div><strong className="text-[#94A3B8]">Location:</strong> {viewing.location.name} ({viewing.location.latitude.toFixed(4)}, {viewing.location.longitude.toFixed(4)})</div>
              <div><strong className="text-[#94A3B8]">Hazard:</strong> {viewing.identified_hazard}</div>
              <div><strong className="text-[#94A3B8]">Expected Outcome:</strong> {viewing.expected_outcome}</div>
              <div><strong className="text-[#94A3B8]">Authority:</strong> {viewing.authority_name || "Unassigned"}</div>
              <div><strong className="text-[#94A3B8]">Inspections Logged:</strong> {viewing.inspections_count} | <strong className="text-[#94A3B8]">Open Alerts:</strong> {viewing.open_alerts_count}</div>
            </div>
            <InterventionLifecycle intervention={viewing} />
            <div className="flex justify-end gap-2">
              <Link
                to={`/app/verification?interventionId=${viewing.id}`}
                className="px-4 py-2 rounded-lg bg-[#35D6C5] text-[#080D18] font-semibold"
              >
                Open AI Verification
              </Link>
              <Link
                to={`/app/reports?interventionId=${viewing.id}`}
                className="px-4 py-2 rounded-lg bg-[#151F30] border border-slate-700 font-semibold"
              >
                View Report
              </Link>
            </div>
          </div>
        </div>
      )}

      {/* Delete Confirmation */}
      <ConfirmDialog
        open={deleting !== null}
        title={`Delete ${deleting?.code || "Intervention"}?`}
        description={
          deleting
            ? `Delete ${deleting.code} (${deleting.title})? All associated photographic evidence, inspections, and maintenance alerts will be permanently removed.`
            : ""
        }
        confirmLabel="Confirm Delete"
        loading={deleteMutation.isPending}
        onCancel={() => setDeleting(null)}
        onConfirm={() => {
          if (deleting) deleteMutation.mutate(deleting.id);
        }}
      />
    </div>
  );
};
