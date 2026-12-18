import React from "react";
import { Link } from "react-router-dom";

interface PanelProps {
  children: React.ReactNode;
  className?: string;
}

export const Panel: React.FC<PanelProps> = ({ children, className = "" }) => (
  <div
    className={`bg-[#111A2B] border border-slate-800/90 rounded-xl shadow-[0_8px_24px_rgba(2,6,18,0.35)] ${className}`}
  >
    {children}
  </div>
);

interface KpiCardProps {
  label: string;
  value: number | string;
  subtitle?: string;
  icon: React.ReactNode;
  accentClass?: string;
  to?: string;
}

export const KpiCard: React.FC<KpiCardProps> = ({
  label,
  value,
  subtitle,
  icon,
  accentClass = "text-[#F4F7FC]",
  to,
}) => {
  const inner = (
    <div className="bg-[#111A2B] border border-slate-800/90 hover:border-[#35D6C5]/40 rounded-xl p-4 h-full flex flex-col justify-between transition-colors shadow-[0_6px_20px_rgba(2,6,18,0.3)]">
      <div className="flex items-start justify-between gap-2">
        <span className="text-[11px] font-medium uppercase tracking-wider text-[#94A3B8]">
          {label}
        </span>
        <span className={`shrink-0 ${accentClass}`}>{icon}</span>
      </div>
      <div className="mt-3 flex items-baseline justify-between gap-2">
        <span className={`font-display text-2xl sm:text-3xl font-bold tabular-nums ${accentClass}`}>
          {value}
        </span>
        {subtitle && <span className="text-[10px] text-[#94A3B8] truncate">{subtitle}</span>}
      </div>
    </div>
  );

  if (to) {
    return (
      <Link
        to={to}
        className="block rounded-xl focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#35D6C5]"
      >
        {inner}
      </Link>
    );
  }
  return inner;
};
