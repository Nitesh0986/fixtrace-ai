import React from "react";

const STATUS_STYLES: Record<string, string> = {
  verified_visually: "bg-[#35C98A]/15 text-[#35C98A] border-[#35C98A]/40",
  good: "bg-[#35C98A]/15 text-[#35C98A] border-[#35C98A]/40",
  implemented: "bg-[#35C98A]/15 text-[#35C98A] border-[#35C98A]/40",
  resolved: "bg-[#35C98A]/15 text-[#35C98A] border-[#35C98A]/40",
  measured: "bg-[#35C98A]/15 text-[#35C98A] border-[#35C98A]/40",

  partially_verified: "bg-[#F5B942]/15 text-[#F5B942] border-[#F5B942]/40",
  pending_verification: "bg-[#F5B942]/15 text-[#F5B942] border-[#F5B942]/40",
  under_inspection: "bg-[#4D8DFF]/15 text-[#4D8DFF] border-[#4D8DFF]/40",
  in_progress: "bg-[#4D8DFF]/15 text-[#4D8DFF] border-[#4D8DFF]/40",
  planned: "bg-slate-700/40 text-slate-300 border-slate-600/60",
  fair: "bg-[#4D8DFF]/15 text-[#4D8DFF] border-[#4D8DFF]/40",
  acknowledged: "bg-[#4D8DFF]/15 text-[#4D8DFF] border-[#4D8DFF]/40",
  assigned: "bg-[#35D6C5]/15 text-[#35D6C5] border-[#35D6C5]/40",
  demo: "bg-[#4D8DFF]/15 text-[#4D8DFF] border-[#4D8DFF]/40",
  estimated: "bg-[#F5B942]/15 text-[#F5B942] border-[#F5B942]/40",

  requires_human_inspection: "bg-[#F5B942]/15 text-[#F5B942] border-[#F5B942]/40",
  deteriorated: "bg-[#F5B942]/15 text-[#F5B942] border-[#F5B942]/40",
  obstructed: "bg-[#F5B942]/15 text-[#F5B942] border-[#F5B942]/40",
  medium: "bg-[#F5B942]/15 text-[#F5B942] border-[#F5B942]/40",
  high: "bg-[#FF5C68]/15 text-[#FF5C68] border-[#FF5C68]/40",

  damaged: "bg-[#FF5C68]/15 text-[#FF5C68] border-[#FF5C68]/40",
  not_detected: "bg-[#FF5C68]/15 text-[#FF5C68] border-[#FF5C68]/40",
  missing: "bg-[#FF5C68]/15 text-[#FF5C68] border-[#FF5C68]/40",
  critical: "bg-[#FF5C68]/20 text-[#FF5C68] border-[#FF5C68]/50",
  maintenance_required: "bg-[#FF5C68]/15 text-[#FF5C68] border-[#FF5C68]/40",
  open: "bg-[#FF5C68]/15 text-[#FF5C68] border-[#FF5C68]/40",
  unavailable: "bg-slate-700/50 text-slate-300 border-slate-600",
};

export const StatusBadge: React.FC<{ value: string; className?: string }> = ({
  value,
  className = "",
}) => {
  const norm = value.toLowerCase();
  const style = STATUS_STYLES[norm] || "bg-slate-700/40 text-slate-300 border-slate-600";
  const label = value.replace(/_/g, " ").toUpperCase();
  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded text-[11px] font-semibold tracking-wider border ${style} ${className}`}
    >
      {label}
    </span>
  );
};

export const DemoTag: React.FC<{ isDemo?: boolean }> = ({ isDemo = true }) => {
  if (!isDemo) return null;
  return (
    <span className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-semibold tracking-wider bg-[#4D8DFF]/15 text-[#4D8DFF] border border-[#4D8DFF]/30">
      DEMO DATA
    </span>
  );
};
