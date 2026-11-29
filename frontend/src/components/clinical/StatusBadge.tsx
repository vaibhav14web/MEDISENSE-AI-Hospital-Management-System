import React from "react";
import { CheckCircle2, Sparkles, Shield, Clock, XCircle, AlertCircle } from "lucide-react";
import { cn } from "@/lib/utils";

export type StatusBadgeVariant =
  | "clinical-record"
  | "ai-advisory"
  | "ood-guard"
  | "confirmed"
  | "scheduled"
  | "completed"
  | "cancelled"
  | "pending"
  | "in-progress"
  | "fulfilled";

interface StatusBadgeProps {
  variant: StatusBadgeVariant;
  label?: string;
  className?: string;
}

export function StatusBadge({ variant, label, className }: StatusBadgeProps) {
  switch (variant) {
    case "clinical-record":
      return (
        <span
          className={cn(
            "inline-flex items-center gap-1.5 rounded-full border border-sky-200 bg-sky-50 px-2.5 py-0.5 text-xs font-semibold text-sky-700",
            className
          )}
        >
          <CheckCircle2 className="h-3.5 w-3.5 text-sky-600" />
          <span>{label || "Verified Clinical"}</span>
        </span>
      );

    case "ai-advisory":
      return (
        <span
          className={cn(
            "inline-flex items-center gap-1.5 rounded-full border border-violet-200 bg-violet-50 px-2.5 py-0.5 text-xs font-semibold text-violet-700",
            className
          )}
        >
          <Sparkles className="h-3.5 w-3.5 text-violet-600" />
          <span>{label || "AI Advisory"}</span>
        </span>
      );

    case "ood-guard":
      return (
        <span
          className={cn(
            "inline-flex items-center gap-1.5 rounded-full border border-slate-300 bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-700",
            className
          )}
        >
          <Shield className="h-3.5 w-3.5 text-slate-600" />
          <span>{label || "OOD Guard"}</span>
        </span>
      );

    case "confirmed":
    case "completed":
    case "fulfilled":
      return (
        <span
          className={cn(
            "inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-700",
            className
          )}
        >
          <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
          <span>{label || variant.toUpperCase()}</span>
        </span>
      );

    case "scheduled":
    case "pending":
    case "in-progress":
      return (
        <span
          className={cn(
            "inline-flex items-center gap-1.5 rounded-full border border-amber-200 bg-amber-50 px-2.5 py-0.5 text-xs font-medium text-amber-700",
            className
          )}
        >
          <Clock className="h-3.5 w-3.5 text-amber-600" />
          <span>{label || variant.toUpperCase()}</span>
        </span>
      );

    case "cancelled":
      return (
        <span
          className={cn(
            "inline-flex items-center gap-1.5 rounded-full border border-rose-200 bg-rose-50 px-2.5 py-0.5 text-xs font-medium text-rose-700",
            className
          )}
        >
          <XCircle className="h-3.5 w-3.5 text-rose-600" />
          <span>{label || "CANCELLED"}</span>
        </span>
      );

    default:
      return (
        <span
          className={cn(
            "inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-slate-50 px-2.5 py-0.5 text-xs font-medium text-slate-700",
            className
          )}
        >
          <AlertCircle className="h-3.5 w-3.5 text-slate-500" />
          <span>{label || "UNKNOWN"}</span>
        </span>
      );
  }
}
