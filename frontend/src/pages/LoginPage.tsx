import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { KeyRound, Lock, ShieldCheck, UserPlus } from "lucide-react";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import { api, getApiErrorMessage } from "../services/api";
import { Button } from "../components/ui/Button";

const DEMO_PERSONA_EMAILS = [
  { label: "Road Safety Authority", email: "authority@fixtrace.gov.in", role: "authority" },
  { label: "Field Inspector", email: "inspector@fixtrace.gov.in", role: "inspector" },
  { label: "Maintenance Officer", email: "maintenance@fixtrace.gov.in", role: "maintenance" },
  { label: "System Administrator", email: "admin@fixtrace.gov.in", role: "admin" },
  { label: "Read-Only Evaluator", email: "evaluator@fixtrace.gov.in", role: "evaluator" },
];

export const LoginPage: React.FC = () => {
  const { login, register } = useAuth();
  const { addToast } = useToast();
  const navigate = useNavigate();

  const { data: health } = useQuery({
    queryKey: ["auth-health-mode"],
    queryFn: async () =>
      (await api.get<{ demo_mode?: boolean; needs_bootstrap?: boolean }>("/api/health")).data,
    staleTime: 30_000,
  });

  const isDemoMode = Boolean(health?.demo_mode);
  const needsBootstrap = Boolean(health?.needs_bootstrap);

  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [role, setRole] = useState("inspector");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      if (mode === "login") {
        await login(email, password);
        addToast("Signed in to FIXTRACE Mission Control.", "success");
      } else {
        await register({
          email,
          full_name: fullName,
          password,
          role: needsBootstrap ? role : role === "inspector" || role === "evaluator" ? role : "evaluator",
        });
        addToast("Account registered and signed in.", "success");
      }
      navigate("/app/dashboard");
    } catch (err) {
      addToast(getApiErrorMessage(err), "error");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#070C17] text-[#F4F7FC] flex items-center justify-center p-4 command-grid-bg">
      <div className="w-full max-w-4xl grid md:grid-cols-12 gap-6 bg-[#0D1524] border border-slate-800 rounded-2xl p-6 sm:p-8 shadow-2xl">
        {/* Form Column */}
        <div className="md:col-span-7 space-y-6">
          <Link to="/" className="inline-flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-[#35D6C5]/15 border border-[#35D6C5]/40 flex items-center justify-center text-[#35D6C5]">
              <ShieldCheck className="w-4 h-4" />
            </div>
            <span className="font-display font-bold text-lg">FIXTRACE</span>
          </Link>

          <div>
            <h1 className="font-display text-2xl font-bold">
              {mode === "login" ? "Authority & Inspector Sign In" : "Register Account"}
            </h1>
            <p className="text-sm text-[#94A3B8] mt-1">
              Role-based access control protects evidence uploads, AI reviews, and maintenance dispatch.
            </p>
          </div>

          <div className="flex gap-2 bg-[#070C17] p-1 rounded-lg border border-slate-800">
            <button
              type="button"
              onClick={() => setMode("login")}
              className={`flex-1 py-2 text-xs font-semibold rounded-md transition-colors ${
                mode === "login" ? "bg-[#131D2E] text-[#35D6C5]" : "text-[#94A3B8]"
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => {
                setMode("register");
                if (needsBootstrap) setRole("admin");
              }}
              className={`flex-1 py-2 text-xs font-semibold rounded-md transition-colors ${
                mode === "register" ? "bg-[#131D2E] text-[#35D6C5]" : "text-[#94A3B8]"
              }`}
            >
              Create Account
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === "register" && (
              <div>
                <label htmlFor="auth-fullname" className="block text-xs font-medium text-[#94A3B8] mb-1">
                  Full Name
                </label>
                <input
                  id="auth-fullname"
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Officer or Engineer Name"
                  className="w-full bg-[#070C17] border border-slate-700 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-[#35D6C5]"
                />
              </div>
            )}

            <div>
              <label htmlFor="auth-email" className="block text-xs font-medium text-[#94A3B8] mb-1">
                Email Address
              </label>
              <input
                id="auth-email"
                type="email"
                required
                placeholder="name@authority.gov.in"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full bg-[#070C17] border border-slate-700 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-[#35D6C5]"
              />
            </div>

            <div>
              <label htmlFor="auth-password" className="block text-xs font-medium text-[#94A3B8] mb-1">
                Password
              </label>
              <input
                id="auth-password"
                type="password"
                required
                placeholder="Enter password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full bg-[#070C17] border border-slate-700 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-[#35D6C5]"
              />
            </div>

            {mode === "register" && (
              <div>
                <label htmlFor="auth-role" className="block text-xs font-medium text-[#94A3B8] mb-1">
                  Account Role
                </label>
                <select
                  id="auth-role"
                  value={role}
                  onChange={(e) => setRole(e.target.value)}
                  className="w-full bg-[#070C17] border border-slate-700 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-[#35D6C5]"
                >
                  {needsBootstrap && (
                    <>
                      <option value="admin">Initial System Administrator</option>
                      <option value="authority">Road Safety Authority</option>
                    </>
                  )}
                  <option value="inspector">Field Inspector</option>
                  <option value="evaluator">Read-Only Evaluator</option>
                </select>
                {needsBootstrap && (
                  <p className="text-[11px] text-[#35D6C5] mt-1">
                    Empty installation detected: first registered user may initialize the Administrator or Authority role.
                  </p>
                )}
              </div>
            )}

            <Button
              type="submit"
              size="lg"
              loading={submitting}
              icon={mode === "login" ? <KeyRound className="w-4 h-4" /> : <UserPlus className="w-4 h-4" />}
              className="w-full"
            >
              {submitting ? "Authenticating..." : mode === "login" ? "Sign In to Mission Control" : "Register Account"}
            </Button>
          </form>
        </div>

        {/* Right Side: Strictly Demo-Mode Role Helper OR Production Security Panel */}
        <div className="md:col-span-5 bg-[#111A2B] border border-slate-800 rounded-xl p-5 space-y-4">
          {isDemoMode ? (
            <>
              <div>
                <span className="text-[10px] font-semibold uppercase tracking-wider px-2 py-0.5 rounded bg-[#4D8DFF]/15 text-[#4D8DFF] border border-[#4D8DFF]/30">
                  Demo Mode Enabled
                </span>
                <h2 className="font-display text-base font-semibold mt-2">
                  Evaluation Account Directory
                </h2>
                <p className="text-xs text-[#94A3B8] mt-1">
                  Select a seeded role email below to pre-fill the account address (enter the demo password configured for this evaluation environment).
                </p>
              </div>

              <div className="space-y-2">
                {DEMO_PERSONA_EMAILS.map((acc) => (
                  <button
                    key={acc.email}
                    type="button"
                    onClick={() => {
                      setMode("login");
                      setEmail(acc.email);
                    }}
                    className="w-full text-left p-2.5 rounded-lg bg-[#0B1220] border border-slate-800 hover:border-[#35D6C5] transition-colors"
                  >
                    <div className="text-xs font-semibold text-[#F4F7FC]">{acc.label}</div>
                    <div className="text-[11px] font-mono text-[#94A3B8]">{acc.email}</div>
                  </button>
                ))}
              </div>
            </>
          ) : (
            <div className="h-full flex flex-col justify-between space-y-4">
              <div className="space-y-3">
                <span className="inline-flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-wider px-2 py-0.5 rounded bg-[#35C98A]/15 text-[#35C98A] border border-[#35C98A]/30">
                  <Lock className="w-3 h-3" /> Production Security Mode
                </span>
                <h2 className="font-display text-base font-semibold">
                  RBAC Protected Infrastructure Portal
                </h2>
                <p className="text-xs text-[#94A3B8] leading-relaxed">
                  FIXTRACE runs in Production Mode with zero pre-populated demo accounts or default credentials exposed.
                </p>
                <ul className="space-y-1.5 text-xs text-slate-300 list-disc pl-4">
                  <li>Authority &amp; Admin roles manage corridor oversight and verification sign-off.</li>
                  <li>Inspectors capture field photos and longitudinal condition logs.</li>
                  <li>Evaluators hold strictly read-only audit permissions.</li>
                </ul>
              </div>
              <div className="text-[11px] text-[#94A3B8] bg-[#0B1220] border border-slate-800 rounded-lg p-3">
                {needsBootstrap
                  ? "Fresh database ready: use 'Create Account' to provision the initial Administrator."
                  : "Contact your organization administrator to provision Authority or Maintenance accounts."}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
