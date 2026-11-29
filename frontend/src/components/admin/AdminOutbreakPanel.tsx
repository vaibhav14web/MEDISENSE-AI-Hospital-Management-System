"use client";

import React, { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { UnavailableServiceNotice } from "@/components/clinical/UnavailableServiceNotice";
import { useOutbreakForecast } from "@/hooks/useAdmin";
import { classifySurgeTier } from "@/lib/phase4-helpers";
import { ApiError } from "@/types/auth";
import { AlertOctagon, TrendingUp } from "lucide-react";

interface AdminOutbreakPanelProps {
  states: string[];
  diseases: string[];
}

export function AdminOutbreakPanel({ states, diseases }: AdminOutbreakPanelProps) {
  const [selectedState, setSelectedState] = useState(states[0] || "Maharashtra");
  const [selectedDisease, setSelectedDisease] = useState(diseases[0] || "Dengue");

  const forecastMutation = useOutbreakForecast();
  const result = forecastMutation.data;
  const surgeBadge = result ? classifySurgeTier(result.composite_surge_tier || result.surge_tier) : null;

  const maxRate = result
    ? Math.max(
        1,
        ...result.series.map((s) => Math.max(s.actual_rate_per_100k ?? 0, s.xgb_median_rate, s.quantile_95_rate))
      )
    : 1;

  return (
    <div className="space-y-4">
      <Card>
        <CardHeader>
          <CardTitle className="text-base flex items-center gap-2">
            <AlertOctagon className="h-5 w-5 text-rose-600" />
            <span>ML-3 India State Outbreak Quantile Forecaster (5th–95th)</span>
          </CardTitle>
          <CardDescription>
            Benchmarks XGBoost quantile incidence rate forecasting (per 100k population) against the Naive Persistence Baseline using IDSP surveillance records.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-5">
          <div className="flex flex-wrap items-end gap-4">
            <div className="min-w-[200px]">
              <label className="block text-xs font-medium text-slate-700 mb-1">Indian State / UT</label>
              <select
                value={selectedState}
                onChange={(e) => setSelectedState(e.target.value)}
                className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                {states.map((st) => (
                  <option key={st} value={st}>
                    {st}
                  </option>
                ))}
              </select>
            </div>
            <div className="min-w-[200px]">
              <label className="block text-xs font-medium text-slate-700 mb-1">Surveillance Disease</label>
              <select
                value={selectedDisease}
                onChange={(e) => setSelectedDisease(e.target.value)}
                className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                {diseases.map((d) => (
                  <option key={d} value={d}>
                    {d}
                  </option>
                ))}
              </select>
            </div>
            <Button
              type="button"
              disabled={forecastMutation.isPending}
              onClick={() =>
                forecastMutation.mutate({ state: selectedState, disease: selectedDisease })
              }
            >
              <TrendingUp className="h-4 w-4 mr-1.5" />
              {forecastMutation.isPending ? "Running ML-3 Quantile Model..." : "Generate Outbreak Forecast"}
            </Button>
          </div>

          {forecastMutation.isError && (
            forecastMutation.error instanceof ApiError && forecastMutation.error.status === 503 ? (
              <UnavailableServiceNotice
                serviceName="ML-3 India Outbreak Forecaster"
                errorDetail={forecastMutation.error.message}
              />
            ) : (
              <div className="rounded-md border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800">
                {forecastMutation.error.message}
              </div>
            )
          )}

          {result && (
            <div className="space-y-5">
              {/* Summary Metrics */}
              <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <p className="text-xs text-slate-500">Composite Surge Tier</p>
                  {surgeBadge && (
                    <span
                      className={`mt-1.5 inline-block rounded-full border px-2.5 py-0.5 text-xs font-semibold ${surgeBadge.classes}`}
                    >
                      {surgeBadge.label}
                    </span>
                  )}
                </div>
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <p className="text-xs text-slate-500">Forecast ({result.target_year}) Median / 100k</p>
                  <p className="mt-1 text-xl font-bold font-mono text-slate-900">
                    {result.next_year_xgb_median_rate.toFixed(2)}
                  </p>
                  <p className="text-[11px] font-mono text-slate-500">
                    P05–P95: [{result.next_year_quantile_05.toFixed(1)}, {result.next_year_quantile_95.toFixed(1)}]
                  </p>
                </div>
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <p className="text-xs text-slate-500">Estimated Cases / YoY Change</p>
                  <p className="mt-1 text-xl font-bold font-mono text-slate-900">
                    {result.next_year_estimated_cases.toLocaleString()}
                  </p>
                  <p className="text-[11px] font-mono text-slate-600">
                    YoY: {result.yoy_rate_change_pct >= 0 ? "+" : ""}
                    {result.yoy_rate_change_pct.toFixed(1)}%
                  </p>
                </div>
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <p className="text-xs text-slate-500">Holdout MAE (XGB vs Naive)</p>
                  <p className="mt-1 text-sm font-bold font-mono text-teal-800">
                    XGB: {result.holdout_xgb_mae.toFixed(2)} vs Naive: {result.holdout_naive_mae.toFixed(2)}
                  </p>
                  <p className="text-[11px] font-mono text-slate-500">
                    MAPE: {result.holdout_xgb_mape_pct.toFixed(1)}% vs {result.holdout_naive_mape_pct.toFixed(1)}%
                  </p>
                </div>
              </div>

              {/* Historical + Forecast Series Bars */}
              <div className="space-y-2">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Annual Incidence Rate per 100k ({result.state} — {result.disease})
                </h3>
                <div className="space-y-2">
                  {result.series.map((pt) => {
                    const displayRate = pt.is_forecast ? pt.xgb_median_rate : (pt.actual_rate_per_100k ?? pt.xgb_median_rate);
                    const pctWidth = Math.max(4, Math.min(100, (displayRate / maxRate) * 100));
                    return (
                      <div key={pt.year} className="grid grid-cols-12 items-center gap-2 text-xs">
                        <div className="col-span-2 font-mono text-slate-700">
                          {pt.year} {pt.is_forecast ? "(Forecast)" : ""}
                        </div>
                        <div className="col-span-7 bg-slate-100 rounded-full h-3 overflow-hidden">
                          <div
                            className={`h-full rounded-full ${pt.is_forecast ? "bg-rose-500" : "bg-teal-600"}`}
                            style={{ width: `${pctWidth}%` }}
                          />
                        </div>
                        <div className="col-span-3 text-right font-mono text-slate-700">
                          {displayRate.toFixed(2)} /100k ({pt.cases.toLocaleString()})
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
