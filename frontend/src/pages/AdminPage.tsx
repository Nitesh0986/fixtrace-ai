import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Building2, Database, KeyRound, ScrollText, Settings, Shield, Users } from "lucide-react";
import { api, getApiErrorMessage } from "../services/api";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import { StatusBadge } from "../components/StatusBadge";
import { Button } from "../components/ui/Button";
import { ConfirmDialog } from "../components/ui/ConfirmDialog";
import { Panel } from "../components/ui/Card";
import type { Authority, User } from "../types";

interface ActivityLogItem {
  id: number;
  user_name?: string;
  action: string;
  entity_type: string;
  entity_id?: string;
  details?: Record<string, unknown>;
  created_at: string;
}

export const AdminPage: React.FC = () => {
  const { user, isAdmin } = useAuth();
  const { addToast } = useToast();
  const queryClient = useQueryClient();

  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("inspector");
  const [confirmDemoAction, setConfirmDemoAction] = useState<"reset" | "clear" | null>(null);

  const { data: health } = useQuery({
    queryKey: ["system-health"],
    queryFn: async () => (await api.get("/api/health")).data,
  });

  const { data: authorities = [] } = useQuery({
    queryKey: ["authorities"],
    queryFn: async () => (await api.get<Authority[]>("/api/authorities")).data,
  });

  const { data: users = [] } = useQuery({
    queryKey: ["admin-users"],
    enabled: !!user && (user.role === "admin" || user.role === "authority"),
    queryFn: async () => (await api.get<User[]>("/api/users")).data,
  });

  const { data: logs = [] } = useQuery({
    queryKey: ["activity-logs"],
    enabled: !!user,
    queryFn: async () => (await api.get<ActivityLogItem[]>("/api/activity-logs?limit=30")).data,
  });

  const createUserMutation = useMutation({
    mutationFn: async () =>
      (
        await api.post("/api/users", {
          email,
          full_name: fullName,
          password,
          role,
        })
      ).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin-users"] });
      queryClient.invalidateQueries({ queryKey: ["activity-logs"] });
      setEmail("");
      setFullName("");
      addToast("User account created.", "success");
    },
    onError: (err) => addToast(getApiErrorMessage(err), "error"),
  });

  const updateRoleMutation = useMutation({
    mutationFn: async ({ id, newRole }: { id: number; newRole: string }) =>
      (await api.patch(`/api/users/${id}`, { role: newRole })).data,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin-users"] });
      addToast("User role updated.", "success");
    },
    onError: (err) => addToast(getApiErrorMessage(err), "error"),
  });

  const demoMutation = useMutation({
    mutationFn: async (action: "reset" | "clear") =>
      (await api.post(`/api/admin/demo/${action}`)).data,
    onSuccess: (res) => {
      queryClient.invalidateQueries();
      setConfirmDemoAction(null);
      addToast(res.message || "Demo dataset updated.", "success");
    },
    onError: (err) => {
      setConfirmDemoAction(null);
      addToast(getApiErrorMessage(err), "error");
    },
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold">Administration & Settings</h1>
        <p className="text-sm text-[#94A3B8]">
          Manage authorities, RBAC user permissions, AI engine settings, and audit activity logs.
        </p>
      </div>

      {/* System Status Cards */}
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4 text-xs">
        <div className="bg-[#151F30] border border-slate-800 rounded-xl p-4 space-y-1">
          <div className="text-[#94A3B8] flex items-center gap-1.5">
            <Settings className="w-3.5 h-3.5 text-[#35D6C5]" /> API Status
          </div>
          <div className="font-semibold text-[#35C98A] text-sm">
            {health?.status?.toUpperCase() || "CONNECTING..."} (v{health?.version || "1.0.0"})
          </div>
        </div>
        <div className="bg-[#151F30] border border-slate-800 rounded-xl p-4 space-y-1">
          <div className="text-[#94A3B8] flex items-center gap-1.5">
            <KeyRound className="w-3.5 h-3.5 text-[#35D6C5]" /> Gemini Vision Integration
          </div>
          <div className="font-semibold text-sm">
            {health?.gemini_configured ? "Configured & Active" : "Local CV Fallback Active"}
          </div>
        </div>
        <div className="bg-[#151F30] border border-slate-800 rounded-xl p-4 space-y-1">
          <div className="text-[#94A3B8] flex items-center gap-1.5">
            <Shield className="w-3.5 h-3.5 text-[#35D6C5]" /> Active Session Role
          </div>
          <div className="font-semibold text-sm uppercase">
            {user ? `${user.role} (${user.email})` : "Unauthenticated Preview"}
          </div>
        </div>
        <div className="bg-[#151F30] border border-slate-800 rounded-xl p-4 space-y-1">
          <div className="text-[#94A3B8] flex items-center gap-1.5">
            <Building2 className="w-3.5 h-3.5 text-[#35D6C5]" /> Storage &amp; Mode
          </div>
          <div className="font-semibold text-sm uppercase">
            {health?.storage_backend || "LOCAL"} • {health?.demo_mode ? "DEMO" : "PRODUCTION"}
          </div>
        </div>
      </div>

      {isAdmin && (
        <Panel className="p-5 flex flex-wrap items-center justify-between gap-4 text-xs">
          <div className="space-y-1">
            <div className="font-semibold text-sm flex items-center gap-2">
              <Database className="w-4 h-4 text-[#35D6C5]" /> Administrator Environment &amp; Demo Data Controls
            </div>
            <p className="text-[#94A3B8]">
              {health?.demo_mode
                ? "DEMO_MODE=true is active. Admins can safely reset sample hackathon records or clear them to run purely on field records."
                : "Production Mode (DEMO_MODE=false) active. Automatic demo seeding is disabled."}
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {health?.demo_mode && (
              <Button variant="secondary" onClick={() => setConfirmDemoAction("reset")}>
                Reset Demo Dataset
              </Button>
            )}
            <Button variant="destructive" onClick={() => setConfirmDemoAction("clear")}>
              Clear Synthetic Demo Records
            </Button>
          </div>
        </Panel>
      )}

      <div className="grid lg:grid-cols-12 gap-6">
        {/* Authorities */}
        <div className="lg:col-span-5 bg-[#151F30] border border-slate-800 rounded-xl p-5 space-y-3 text-xs">
          <h2 className="text-sm font-semibold flex items-center gap-2">
            <Building2 className="w-4 h-4 text-[#35D6C5]" /> Registered Road Authorities
          </h2>
          <div className="space-y-2.5">
            {authorities.map((a) => (
              <div key={a.id} className="bg-[#101827] border border-slate-800 rounded-lg p-3 space-y-1">
                <div className="flex justify-between">
                  <span className="font-semibold text-[#F4F7FC]">{a.name}</span>
                  <span className="font-mono text-[#35D6C5]">{a.code}</span>
                </div>
                <div className="text-[#94A3B8]">
                  {a.jurisdiction} • {a.region}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* User Management */}
        <div className="lg:col-span-7 bg-[#151F30] border border-slate-800 rounded-xl p-5 space-y-4 text-xs">
          <h2 className="text-sm font-semibold flex items-center gap-2">
            <Users className="w-4 h-4 text-[#35D6C5]" /> User & Role Management (RBAC)
          </h2>

          {!user || !["admin", "authority"].includes(user.role) ? (
            <p className="text-[#94A3B8]">
              Sign in with an Administrator or Road Safety Authority account to view and manage organization users.
            </p>
          ) : (
            <>
              {isAdmin && (
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    createUserMutation.mutate();
                  }}
                  className="grid sm:grid-cols-5 gap-2 bg-[#101827] p-3 rounded-lg border border-slate-800"
                >
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Full Name"
                    className="bg-[#080D18] border border-slate-700 rounded px-2.5 py-1.5"
                  />
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="Email"
                    className="bg-[#080D18] border border-slate-700 rounded px-2.5 py-1.5"
                  />
                  <input
                    type="password"
                    required
                    minLength={6}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Initial Password"
                    className="bg-[#080D18] border border-slate-700 rounded px-2.5 py-1.5"
                  />
                  <select
                    value={role}
                    onChange={(e) => setRole(e.target.value)}
                    className="bg-[#080D18] border border-slate-700 rounded px-2.5 py-1.5"
                  >
                    <option value="inspector">Field Inspector</option>
                    <option value="authority">Road Safety Authority</option>
                    <option value="maintenance">Maintenance Officer</option>
                    <option value="evaluator">Read-Only Evaluator</option>
                    <option value="admin">Administrator</option>
                  </select>
                  <Button type="submit" loading={createUserMutation.isPending}>
                    Add User
                  </Button>
                </form>
              )}

              <div className="divide-y divide-slate-800">
                {users.map((u) => (
                  <div key={u.id} className="py-2.5 flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <div className="font-semibold text-[#F4F7FC]">{u.full_name}</div>
                      <div className="font-mono text-[11px] text-[#94A3B8]">{u.email}</div>
                    </div>
                    <div className="flex items-center gap-2">
                      {isAdmin ? (
                        <select
                          value={u.role}
                          onChange={(e) =>
                            updateRoleMutation.mutate({ id: u.id, newRole: e.target.value })
                          }
                          className="bg-[#080D18] border border-slate-700 rounded px-2 py-1 text-[11px]"
                        >
                          <option value="admin">admin</option>
                          <option value="authority">authority</option>
                          <option value="inspector">inspector</option>
                          <option value="maintenance">maintenance</option>
                          <option value="evaluator">evaluator</option>
                        </select>
                      ) : (
                        <StatusBadge value={u.role} />
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      </div>

      {/* Audit Activity Logs */}
      <div className="bg-[#151F30] border border-slate-800 rounded-xl p-5 space-y-3 text-xs">
        <h2 className="text-sm font-semibold flex items-center gap-2">
          <ScrollText className="w-4 h-4 text-[#35D6C5]" /> Evidence & Accountability Audit Log
        </h2>
        {!user ? (
          <p className="text-[#94A3B8]">Sign in to view the immutable activity audit trail.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left">
              <thead className="bg-[#101827] text-[#94A3B8] uppercase text-[10px]">
                <tr>
                  <th className="px-3 py-2">Timestamp</th>
                  <th className="px-3 py-2">Actor</th>
                  <th className="px-3 py-2">Action</th>
                  <th className="px-3 py-2">Entity</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {logs.map((l) => (
                  <tr key={l.id}>
                    <td className="px-3 py-2 font-mono text-slate-400">
                      {new Date(l.created_at).toLocaleString()}
                    </td>
                    <td className="px-3 py-2">{l.user_name || "System"}</td>
                    <td className="px-3 py-2 font-mono text-[#35D6C5]">{l.action}</td>
                    <td className="px-3 py-2">
                      {l.entity_type} {l.entity_id ? `(${l.entity_id})` : ""}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <ConfirmDialog
        open={confirmDemoAction !== null}
        title={confirmDemoAction === "reset" ? "Reset Demo Dataset?" : "Clear Synthetic Demo Records?"}
        description={
          confirmDemoAction === "reset"
            ? "This replaces synthetic demo locations and interventions with fresh evaluation fixtures."
            : "This permanently removes records marked as synthetic DEMO DATA while keeping real field records untouched."
        }
        confirmLabel={confirmDemoAction === "reset" ? "Reset Demo Data" : "Clear Demo Data"}
        loading={demoMutation.isPending}
        onCancel={() => setConfirmDemoAction(null)}
        onConfirm={() => {
          if (confirmDemoAction) demoMutation.mutate(confirmDemoAction);
        }}
      />
    </div>
  );
};
