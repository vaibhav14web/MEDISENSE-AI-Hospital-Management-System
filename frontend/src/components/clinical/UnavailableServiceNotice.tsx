import React from "react";
import { AlertCircle, RefreshCw } from "lucide-react";
import { cn } from "@/lib/utils";

interface UnavailableServiceNoticeProps {
  serviceName?: string;
  errorDetail?: string;
  onRetry?: () => void;
  className?: string;
}

export function UnavailableServiceNotice({
  serviceName = "AI Clinical Advisory Service",
  errorDetail,
  onRetry,
  className,
}: UnavailableServiceNoticeProps) {
  return (
    <div
      role="alert"
      className={cn(
        "rounded-xl border border-slate-300 bg-slate-50 p-5 text-slate-800 shadow-sm",
        className
      )}
    >
      <div className="flex items-start gap-3.5">
        <div className="mt-0.5 flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-lg bg-slate-200 text-slate-700">
          <AlertCircle className="h-5 w-5" />
        </div>
        <div className="flex-1">
          <div className="flex items-center gap-2">
            <h4 className="font-semibold text-slate-900">
              {serviceName} Currently Unavailable
            </h4>
            <span className="rounded bg-slate-200 px-2 py-0.5 text-[10px] font-bold text-slate-700 uppercase">
              Temporarily Offline
            </span>
          </div>
          <p className="mt-1 text-sm text-slate-600 leading-relaxed">
            {errorDetail ||
              "This automated clinical assistant is temporarily offline. For your safety, no automated estimate is displayed while the service is unavailable."}
          </p>
          <div className="mt-3 flex items-center gap-3">
            {onRetry && (
              <button
                onClick={onRetry}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100 transition shadow-xs"
              >
                <RefreshCw className="h-3.5 w-3.5" />
                Retry Connection
              </button>
            )}
            <span className="text-xs text-slate-500">
              Please proceed using verified human clinical judgment.
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
