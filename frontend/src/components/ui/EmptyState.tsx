import React from "react";
import { Link } from "react-router-dom";

interface EmptyStateProps {
  icon: React.ReactNode;
  title: string;
  description: string;
  actionLabel?: string;
  actionTo?: string;
  onAction?: () => void;
  className?: string;
}

export const EmptyState: React.FC<EmptyStateProps> = ({
  icon,
  title,
  description,
  actionLabel,
  actionTo,
  onAction,
  className = "",
}) => (
  <div
    className={`bg-[#111A2B]/80 border border-dashed border-slate-700/80 rounded-xl p-8 text-center flex flex-col items-center justify-center gap-3 ${className}`}
  >
    <div className="w-10 h-10 rounded-xl bg-[#162238] border border-slate-700 flex items-center justify-center text-[#35D6C5]">
      {icon}
    </div>
    <div className="space-y-1 max-w-md">
      <h3 className="text-sm font-semibold text-[#F4F7FC]">{title}</h3>
      <p className="text-xs text-[#94A3B8] leading-relaxed">{description}</p>
    </div>
    {actionLabel && actionTo && (
      <Link
        to={actionTo}
        className="mt-1 inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#35D6C5] text-[#070C17] text-xs font-semibold hover:bg-[#2cc4b4] transition-colors"
      >
        {actionLabel}
      </Link>
    )}
    {actionLabel && onAction && !actionTo && (
      <button
        type="button"
        onClick={onAction}
        className="mt-1 inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#35D6C5] text-[#070C17] text-xs font-semibold hover:bg-[#2cc4b4] transition-colors"
      >
        {actionLabel}
      </button>
    )}
  </div>
);
