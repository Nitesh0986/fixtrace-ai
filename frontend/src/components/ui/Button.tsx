import React from "react";
import { Loader2 } from "lucide-react";

export type ButtonVariant = "primary" | "secondary" | "destructive" | "ghost" | "icon";
export type ButtonSize = "sm" | "md" | "lg";

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
  icon?: React.ReactNode;
}

const VARIANT_CLASSES: Record<ButtonVariant, string> = {
  primary:
    "bg-[#35D6C5] text-[#070C17] border border-[#35D6C5] hover:bg-[#2cc4b4] shadow-sm shadow-[#35D6C5]/10 font-semibold",
  secondary:
    "bg-[#131D2E] text-[#F4F7FC] border border-slate-700/80 hover:border-[#35D6C5]/60 hover:bg-[#19263C] font-medium",
  destructive:
    "bg-[#FF5C68]/15 text-[#FF7A84] border border-[#FF5C68]/40 hover:bg-[#FF5C68] hover:text-white font-semibold",
  ghost:
    "bg-transparent text-[#94A3B8] border border-transparent hover:text-[#F4F7FC] hover:bg-[#131D2E] font-medium",
  icon:
    "bg-[#131D2E] text-slate-300 border border-slate-700/80 hover:border-[#35D6C5]/60 hover:text-[#35D6C5] p-2",
};

const SIZE_CLASSES: Record<ButtonSize, string> = {
  sm: "px-3 py-1.5 text-xs rounded-lg gap-1.5",
  md: "px-4 py-2 text-xs rounded-lg gap-2",
  lg: "px-5 py-2.5 text-sm rounded-xl gap-2",
};

export const Button: React.FC<ButtonProps> = ({
  variant = "primary",
  size = "md",
  loading = false,
  disabled,
  icon,
  children,
  className = "",
  type = "button",
  ...rest
}) => {
  const isDisabled = disabled || loading;
  const sizeCls = variant === "icon" ? "rounded-lg p-2" : SIZE_CLASSES[size];

  return (
    <button
      type={type}
      disabled={isDisabled}
      className={`inline-flex items-center justify-center whitespace-nowrap transition-all duration-150 active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#35D6C5] focus-visible:ring-offset-1 focus-visible:ring-offset-[#070C17] disabled:opacity-45 disabled:pointer-events-none ${VARIANT_CLASSES[variant]} ${sizeCls} ${className}`}
      {...rest}
    >
      {loading ? <Loader2 className="w-3.5 h-3.5 animate-spin shrink-0" /> : icon}
      {children}
    </button>
  );
};
