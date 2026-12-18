import React, { useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Bell,
  Bot,
  ChevronDown,
  ClipboardCheck,
  FileText,
  Layers,
  LogIn,
  LogOut,
  MapPin,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  Radar,
  ScanEye,
  Settings,
  ShieldCheck,
  X,
} from "lucide-react";
import { api } from "../services/api";
import { useAuth } from "../contexts/AuthContext";
import { StatusBadge } from "../components/StatusBadge";

const NAV_ITEMS = [
  { to: "/app/dashboard", label: "Mission Overview", icon: Activity },
  { to: "/app/interventions", label: "Interventions", icon: Layers },
  { to: "/app/verification", label: "AI Verification", icon: ScanEye },
  { to: "/app/map", label: "Geospatial Map", icon: MapPin },
  { to: "/app/inspections", label: "Inspections", icon: ClipboardCheck },
  { to: "/app/analytics", label: "Analytics", icon: BarChart3 },
  { to: "/app/pilot", label: "Pilot Monitor", icon: Radar },
  { to: "/app/copilot", label: "AI Copilot", icon: Bot },
  { to: "/app/alerts", label: "Maintenance Alerts", icon: AlertTriangle },
  { to: "/app/reports", label: "Reports", icon: FileText },
  { to: "/app/admin", label: "Administration", icon: Settings },
];

export const DashboardLayout: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [profileMenuOpen, setProfileMenuOpen] = useState(false);

  const { data: health } = useQuery({
    queryKey: ["system-health-shell"],
    queryFn: async () =>
      (await api.get<{ status: string; demo_mode?: boolean }>("/api/health")).data,
    staleTime: 60_000,
  });

  const { data: openAlerts = [] } = useQuery({
    queryKey: ["shell-open-alerts"],
    queryFn: async () => (await api.get<{ id: number }[]>("/api/alerts?status=open")).data,
    staleTime: 30_000,
  });

  return (
    <div className="min-h-screen bg-[#070C17] text-[#F4F7FC] flex flex-col command-grid-bg">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:px-4 focus:py-2 focus:rounded-lg focus:bg-[#35D6C5] focus:text-[#070C17] focus:font-semibold focus:text-xs"
      >
        Skip to main content
      </a>

      {/* Top Mission Control Header */}
      <header className="sticky top-0 z-40 h-14 bg-[#0D1524]/95 backdrop-blur-md border-b border-slate-800/90 px-4 flex items-center justify-between gap-3">
        <div className="flex items-center gap-3 min-w-0">
          <button
            type="button"
            onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
            className="hidden lg:inline-flex p-1.5 rounded-lg bg-[#131D2E] border border-slate-700/80 text-slate-300 hover:text-[#35D6C5] hover:border-[#35D6C5]/50 transition-colors"
            title={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
            aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {sidebarCollapsed ? <PanelLeftOpen className="w-4 h-4" /> : <PanelLeftClose className="w-4 h-4" />}
          </button>

          <button
            type="button"
            onClick={() => setMobileOpen(!mobileOpen)}
            className="lg:hidden p-1.5 rounded-lg bg-[#131D2E] border border-slate-700/80 text-slate-200"
            aria-label="Toggle navigation menu"
            aria-expanded={mobileOpen}
          >
            {mobileOpen ? <X className="w-4 h-4" /> : <Menu className="w-4 h-4" />}
          </button>

          <Link to="/" className="flex items-center gap-2.5 shrink-0">
            <div className="w-8 h-8 rounded-lg bg-[#35D6C5]/15 border border-[#35D6C5]/40 flex items-center justify-center text-[#35D6C5]">
              <ShieldCheck className="w-4 h-4" />
            </div>
            <div className="leading-tight">
              <span className="font-display font-bold tracking-tight text-sm sm:text-base text-[#F4F7FC]">
                FIXTRACE
              </span>
              <span className="hidden sm:block text-[9px] tracking-[0.18em] uppercase text-[#35D6C5]">
                Road Safety Command
              </span>
            </div>
          </Link>
        </div>

        <div className="flex items-center gap-2.5 sm:gap-3">
          {/* Operational Status Badge (No persistent Demo badge in Production Mode) */}
          {health?.demo_mode ? (
            <span className="hidden md:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-[#4D8DFF]/15 border border-[#4D8DFF]/35 text-[11px] font-medium text-[#7AA9FF]">
              <span className="w-1.5 h-1.5 rounded-full bg-[#4D8DFF]" /> Evaluation Demo Mode
            </span>
          ) : (
            <span className="hidden md:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-[#35C98A]/10 border border-[#35C98A]/30 text-[11px] font-medium text-[#35C98A]">
              <span className="w-1.5 h-1.5 rounded-full bg-[#35C98A]" /> Operational Ready
            </span>
          )}

          {/* Open Alert Notification Indicator */}
          <Link
            to="/app/alerts"
            className="relative p-2 rounded-lg bg-[#131D2E] border border-slate-700/80 text-slate-300 hover:text-[#35D6C5] hover:border-[#35D6C5]/50 transition-colors"
            title="View open maintenance alerts"
            aria-label={`Open maintenance alerts: ${openAlerts.length}`}
          >
            <Bell className="w-4 h-4" />
            {openAlerts.length > 0 && (
              <span className="absolute -top-1 -right-1 min-w-[16px] h-4 px-1 rounded-full bg-[#FF5C68] text-[10px] font-bold text-white flex items-center justify-center tabular-nums">
                {openAlerts.length}
              </span>
            )}
          </Link>

          {/* Profile Menu or Sign In */}
          {user ? (
            <div className="relative">
              <button
                type="button"
                onClick={() => setProfileMenuOpen(!profileMenuOpen)}
                className="flex items-center gap-2 px-2.5 py-1.5 rounded-lg bg-[#131D2E] border border-slate-700/80 hover:border-[#35D6C5]/50 transition-colors"
                aria-expanded={profileMenuOpen}
                aria-label="User profile menu"
              >
                <div className="hidden sm:block text-right leading-tight">
                  <div className="text-xs font-semibold text-[#F4F7FC] max-w-[140px] truncate">
                    {user.full_name}
                  </div>
                  <div className="text-[10px] text-[#35D6C5] uppercase tracking-wider">{user.role}</div>
                </div>
                <StatusBadge value={user.role} className="sm:hidden" />
                <ChevronDown className="w-3.5 h-3.5 text-[#94A3B8]" />
              </button>

              {profileMenuOpen && (
                <div className="absolute right-0 mt-2 w-56 bg-[#111A2B] border border-slate-700/90 rounded-xl shadow-2xl p-2 text-xs z-50 space-y-1">
                  <div className="px-2.5 py-2 border-b border-slate-800">
                    <div className="font-semibold text-[#F4F7FC] truncate">{user.full_name}</div>
                    <div className="text-[11px] font-mono text-[#94A3B8] truncate">{user.email}</div>
                  </div>
                  <Link
                    to="/app/admin"
                    onClick={() => setProfileMenuOpen(false)}
                    className="flex items-center gap-2 px-2.5 py-2 rounded-lg text-slate-200 hover:bg-[#19263C]"
                  >
                    <Settings className="w-3.5 h-3.5 text-[#35D6C5]" /> Administration &amp; Audit
                  </Link>
                  <button
                    type="button"
                    onClick={() => {
                      setProfileMenuOpen(false);
                      logout();
                      navigate("/login");
                    }}
                    className="w-full flex items-center gap-2 px-2.5 py-2 rounded-lg text-[#FF7A84] hover:bg-[#FF5C68]/10 text-left"
                  >
                    <LogOut className="w-3.5 h-3.5" /> Sign Out
                  </button>
                </div>
              )}
            </div>
          ) : (
            <Link
              to="/login"
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#35D6C5] text-[#070C17] font-semibold text-xs hover:bg-[#2cc4b4] transition-colors"
            >
              <LogIn className="w-3.5 h-3.5" /> Sign In
            </Link>
          )}
        </div>
      </header>

      {/* Mobile Navigation Drawer */}
      {mobileOpen && (
        <nav
          aria-label="Mobile navigation"
          className="lg:hidden border-b border-slate-800 bg-[#0D1524] px-4 py-3 grid grid-cols-2 sm:grid-cols-3 gap-2"
        >
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `inline-flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-medium ${
                  isActive
                    ? "bg-[#35D6C5]/15 text-[#35D6C5] border border-[#35D6C5]/35"
                    : "text-[#94A3B8] bg-[#131D2E]/80 hover:text-white"
                }`
              }
            >
              <Icon className="w-3.5 h-3.5 shrink-0" />
              <span className="truncate">{label}</span>
            </NavLink>
          ))}
        </nav>
      )}

      {/* Body Grid: Collapsible Command Sidebar + Main Workspace */}
      <div className="flex-1 flex min-w-0">
        <aside
          aria-label="Primary navigation"
          className={`hidden lg:flex flex-col shrink-0 bg-[#0B1220] border-r border-slate-800/90 transition-all duration-200 ${
            sidebarCollapsed ? "w-[68px]" : "w-56"
          }`}
        >
          <div className="p-2.5 space-y-1 sticky top-14">
            {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                title={sidebarCollapsed ? label : undefined}
                className={({ isActive }) =>
                  `flex items-center gap-2.5 px-3 py-2 rounded-lg text-xs font-medium transition-colors ${
                    sidebarCollapsed ? "justify-center" : ""
                  } ${
                    isActive
                      ? "bg-[#35D6C5]/12 text-[#35D6C5] border border-[#35D6C5]/35"
                      : "text-[#94A3B8] border border-transparent hover:text-[#F4F7FC] hover:bg-[#131D2E]"
                  }`
                }
              >
                <Icon className="w-4 h-4 shrink-0" />
                {!sidebarCollapsed && <span className="truncate">{label}</span>}
              </NavLink>
            ))}
          </div>
        </aside>

        <main id="main-content" className="flex-1 min-w-0 px-4 sm:px-6 lg:px-8 py-6">
          <div className="max-w-[1480px] mx-auto">
            <motion.div
              key={location.pathname}
              initial={{ opacity: 0.92, y: 2 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.14 }}
            >
              <Outlet />
            </motion.div>
          </div>
        </main>
      </div>

      <footer className="border-t border-slate-800/80 py-3.5 px-4 sm:px-6 text-[11px] text-[#94A3B8] bg-[#0B1220]/70">
        <div className="max-w-[1600px] mx-auto flex flex-wrap items-center justify-between gap-2">
          <span>FIXTRACE — Every Intervention. Verified. Every Road. Accountable.</span>
          <span>
            {health?.demo_mode
              ? "Evaluation Demo Mode Active — Synthetic fixtures clearly labeled DEMO DATA."
              : "Production Governance Mode — Live Database Telemetry Only."}
          </span>
        </div>
      </footer>
    </div>
  );
};
