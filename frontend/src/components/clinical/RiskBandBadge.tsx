import React from "react";
import { cn } from "@/lib/utils";

export type RiskBand = "LOW" | "LOW_MEDIUM" | "MEDIUM" | "HIGH" | "EMERGENCY";

interface RiskBandBadgeProps {
  band: RiskBand;
  score?: number;
  className?: string;
  showScore?: boolean;
}

export function RiskBandBadge({ band, score, className, showScore = true }: RiskBandBadgeProps) {
  const normalizedBand = band.toUpperCase() as RiskBand;

  const bandConfigs = {
    LOW: {
      bg: "bg-emerald-50 border-emerald-200 text-emerald-800",
      label: "LOW RISK",
      dot: "bg-emerald-500",
    },
    LOW_MEDIUM: {
      bg: "bg-amber-50 border-amber-200 text-amber-900",
      label: "LOW-MEDIUM (Score 3)",
      dot: "bg-amber-500",
    },
    MEDIUM: {
      bg: "bg-amber-100 border-amber-300 text-amber-950 font-semibold",
      label: "MEDIUM RISK",
      dot: "bg-amber-600",
    },
    HIGH: {
      bg: "bg-rose-50 border-rose-300 text-rose-900 font-bold",
      label: "HIGH / EMERGENCY",
      dot: "bg-rose-600 animate-pulse",
    },
    EMERGENCY: {
      bg: "bg-rose-100 border-rose-400 text-rose-950 font-extrabold",
      label: "ACUTE EMERGENCY",
      dot: "bg-rose-600 animate-ping",
    },
  };

  const config = bandConfigs[normalizedBand] || bandConfigs.LOW;

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs",
        config.bg,
        className
      )}
    >
      <span className={cn("h-2 w-2 rounded-full", config.dot)} />
      <span>{config.label}</span>
      {showScore && score !== undefined && (
        <span className="ml-1 rounded bg-black/10 px-1.5 py-0.2 font-mono text-[10px] font-bold">
          NEWS2: {score}
        </span>
      )}
    </span>
  );
}
