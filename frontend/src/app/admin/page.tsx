"use client";

import React, { useState } from "react";
import { RoleGuard } from "@/components/auth/RoleGuard";
import { useAuth } from "@/hooks/useAuth";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { UnavailableServiceNotice } from "@/components/clinical/UnavailableServiceNotice";
import { AdminOutbreakPanel } from "@/components/admin/AdminOutbreakPanel";
import {
  useAdminOverview,
  useAdminReadiness,
  useAuditLogs,
  useFefoQueue,
} from "@/hooks/useAdmin";
import { classifyFefoStatus } from "@/lib/phase4-helpers";
import { ApiError } from "@/types/auth";
import {
  AlertOctagon,
  BarChart3,
  FileCheck2,
  Pill,
  RefreshCw,
  Shield,
} from "lucide-react";

export default function AdminDashboardPage() {
  const { user } = useAuth();
  const [activeTab, setActiveTab] = useState<"overview" | "fefo" | "outbreak" | "audit">("overview");
  const [fefoDaysThreshold, setFefoDaysThreshold] = useState<number>(90);
  const [auditOffset, setAuditOffset] = useState<number>(0);
  const [auditCategoryFilter, setAuditCategoryFilter] = useState<string>("");

  const overviewQuery = useAdminOverview();
  const fefoQuery = useFefoQueue(fefoDaysThreshold);
  const auditQuery = useAuditLogs(25, auditOffset, auditCategoryFilter);
  const readinessMutation = useAdminReadiness();

  const overview = overviewQuery.data;
  const opdCounts = overview?.opd_diagnosis_counts ?? [];

  return (
    <RoleGuard allowedRoles={["ADMIN"]}>
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8 space-y-6">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-slate-200 pb-5">
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">
              Hospital Administration
            </h1>
            <p className="mt-1 text-sm text-slate-500">
              {user?.first_name} {user?.last_name || ""} — OPD surveillance, pharmacy stock, outbreak forecast, and audit logs.
            </p>
          </div>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => {
              overviewQuery.refetch();
              fefoQuery.refetch();
              auditQuery.refetch();
            }}
          >
            <RefreshCw className="h-4 w-4 mr-1.5" />
            Refresh Governance Data
          </Button>
        </div>

        {/* KPI Strip */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <Card>
            <CardContent className="pt-4">
              <p className="text-xs text-slate-500">Active OPD Diagnoses Tracked</p>
              <p className="mt-1 text-2xl font-bold font-mono text-slate-900">
                {opdCounts.reduce((acc, row) => acc + row.active_cases, 0)}
              </p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="pt-4">
              <p className="text-xs text-amber-700 font-medium">
                FEFO Warning Batches (&le;{fefoDaysThreshold}d)
              </p>
              <p className="mt-1 text-2xl font-bold font-mono text-amber-700">
                {fefoQuery.data?.warning_batches_count ?? 0}
              </p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="pt-4">
              <p className="text-xs text-slate-500">IDSP States / Diseases</p>
              <p className="mt-1 text-2xl font-bold font-mono text-slate-900">
                {overview?.states.length ?? 0} / {overview?.diseases.length ?? 0}
              </p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="pt-4">
              <p className="text-xs text-slate-500">Security Audit Records</p>
              <p className="mt-1 text-2xl font-bold font-mono text-slate-900">
                {auditQuery.data?.total ?? overview?.security_audit_logs.length ?? 0}
              </p>
            </CardContent>
          </Card>
        </div>

        {/* Tab Bar */}
        <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-3">
          <Button
            type="button"
            variant={activeTab === "overview" ? "primary" : "outline"}
            onClick={() => setActiveTab("overview")}
          >
            <BarChart3 className="h-4 w-4 mr-1.5" />
            OPD Surveillance &amp; Readiness
          </Button>
          <Button
            type="button"
            variant={activeTab === "fefo" ? "primary" : "outline"}
            onClick={() => setActiveTab("fefo")}
          >
            <Pill className="h-4 w-4 mr-1.5" />
            FEFO Pharmacy Queue
          </Button>
          <Button
            type="button"
            variant={activeTab === "outbreak" ? "primary" : "outline"}
            onClick={() => setActiveTab("outbreak")}
          >
            <AlertOctagon className="h-4 w-4 mr-1.5" />
            ML-3 Outbreak Forecast
          </Button>
          <Button
            type="button"
            variant={activeTab === "audit" ? "primary" : "outline"}
            onClick={() => setActiveTab("audit")}
          >
            <Shield className="h-4 w-4 mr-1.5" />
            Immutable Audit Logs
          </Button>
        </div>

        {/* Tab 1: Overview & Readiness */}
        {activeTab === "overview" && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Active Hospital OPD Cases</CardTitle>
                <CardDescription>
                  Live count of currently active outpatient diagnoses across departments.
                </CardDescription>
              </CardHeader>
              <CardContent>
                {overviewQuery.isLoading ? (
                  <p className="text-sm text-slate-500">Loading OPD surveillance...</p>
                ) : overviewQuery.isError ? (
                  overviewQuery.error instanceof ApiError && overviewQuery.error.status === 503 ? (
                    <UnavailableServiceNotice serviceName="Admin Overview" errorDetail={overviewQuery.error.message} />
                  ) : (
                    <p className="text-sm text-rose-700">{overviewQuery.error.message}</p>
                  )
                ) : opdCounts.length === 0 ? (
                  <p className="text-sm text-slate-500">No active OPD diagnoses recorded.</p>
                ) : (
                  <div className="space-y-2.5">
                    {opdCounts.map((row) => (
                      <div
                        key={`${row.diagnosis_code}-${row.diagnosis_name}`}
                        className="flex items-center justify-between rounded border border-slate-100 bg-slate-50 px-3 py-2 text-sm"
                      >
                        <div>
                          <span className="font-mono text-xs text-teal-700 mr-2">{row.diagnosis_code}</span>
                          <span className="font-medium text-slate-900">{row.diagnosis_name}</span>
                        </div>
                        <span className="font-mono font-bold text-slate-900">{row.active_cases}</span>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base flex items-center gap-2">
                  <FileCheck2 className="h-4 w-4 text-teal-700" />
                  <span>Hospital Operational Readiness Brief</span>
                </CardTitle>
                <CardDescription>
                  Generates an executive readiness summary combining current OPD case volume and expiring pharmacy stock.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <Button
                  type="button"
                  disabled={readinessMutation.isPending}
                  onClick={() => readinessMutation.mutate()}
                >
                  {readinessMutation.isPending ? "Generating Readiness Brief..." : "Generate Readiness Brief"}
                </Button>

                {readinessMutation.isError && (
                  readinessMutation.error instanceof ApiError && readinessMutation.error.status === 503 ? (
                    <UnavailableServiceNotice
                      serviceName="Hospital Readiness Brief"
                      errorDetail={readinessMutation.error.message}
                    />
                  ) : (
                    <p className="text-xs text-rose-700">{readinessMutation.error.message}</p>
                  )
                )}

                {readinessMutation.data && (
                  <div className="space-y-2.5 max-h-96 overflow-y-auto">
                    {Object.entries(readinessMutation.data).map(([key, val]) => (
                      <div key={key} className="rounded-md border border-slate-200 bg-slate-50 p-3">
                        <p className="text-[11px] font-semibold uppercase tracking-wider text-teal-700 mb-1">
                          {key.replace(/_/g, " ")}
                        </p>
                        {Array.isArray(val) ? (
                          <ul className="list-disc list-inside space-y-1 text-xs text-slate-700">
                            {val.map((item, idx) => (
                              <li key={idx}>
                                {typeof item === "string" ? item : JSON.stringify(item)}
                              </li>
                            ))}
                          </ul>
                        ) : typeof val === "object" && val !== null ? (
                          <div className="space-y-1 text-xs text-slate-700">
                            {Object.entries(val as Record<string, unknown>).map(([sk, sv]) => (
                              <div key={sk}>
                                <span className="font-medium text-slate-900">{sk.replace(/_/g, " ")}:</span>{" "}
                                <span>{String(sv)}</span>
                              </div>
                            ))}
                          </div>
                        ) : (
                          <p className="text-xs text-slate-800 leading-relaxed">{String(val)}</p>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        )}

        {/* Tab 2: FEFO Pharmacy Queue */}
        {activeTab === "fefo" && (
          <Card>
            <CardHeader>
              <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
                <div>
                  <CardTitle className="text-base">First-Expired First-Out (FEFO) Pharmacy Queue</CardTitle>
                  <CardDescription>
                    Batches ordered strictly by earliest expiry date to minimize essential medicine wastage.
                  </CardDescription>
                </div>
                <div className="flex items-center gap-2 text-xs">
                  <span className="text-slate-600">Warning Horizon:</span>
                  {[30, 60, 90, 180].map((d) => (
                    <Button
                      key={d}
                      type="button"
                      size="sm"
                      variant={fefoDaysThreshold === d ? "primary" : "outline"}
                      onClick={() => setFefoDaysThreshold(d)}
                    >
                      {d}d
                    </Button>
                  ))}
                </div>
              </div>
            </CardHeader>
            <CardContent>
              {fefoQuery.isLoading ? (
                <p className="text-sm text-slate-500">Loading FEFO inventory...</p>
              ) : fefoQuery.isError ? (
                <p className="text-sm text-rose-700">{fefoQuery.error.message}</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="min-w-full divide-y divide-slate-200 text-xs">
                    <thead className="bg-slate-50 text-left font-semibold text-slate-600">
                      <tr>
                        <th className="px-3 py-2">Batch #</th>
                        <th className="px-3 py-2">Medication</th>
                        <th className="px-3 py-2">Stock / Threshold</th>
                        <th className="px-3 py-2">Expiry Date</th>
                        <th className="px-3 py-2">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {(fefoQuery.data?.batches ?? []).map((b) => {
                        const badge = classifyFefoStatus(b);
                        return (
                          <tr key={b.id} className="hover:bg-slate-50">
                            <td className="px-3 py-2.5 font-mono text-slate-700">{b.batch_number}</td>
                            <td className="px-3 py-2.5">
                              <div className="font-medium text-slate-900">{b.medication_name}</div>
                              <div className="text-slate-500">
                                {b.generic_name} • {b.strength}
                              </div>
                            </td>
                            <td className="px-3 py-2.5 font-mono">
                              {b.quantity} {b.unit} (min {b.reorder_threshold})
                            </td>
                            <td className="px-3 py-2.5 font-mono">
                              {b.expiry_date || "—"} ({b.days_to_expiry}d)
                            </td>
                            <td className="px-3 py-2.5">
                              <span
                                className={`inline-block rounded-full border px-2 py-0.5 text-[11px] font-semibold ${badge.classes}`}
                              >
                                {badge.label}
                              </span>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              )}
            </CardContent>
          </Card>
        )}

        {/* Tab 3: ML-3 India Outbreak Forecast */}
        {activeTab === "outbreak" && (
          <AdminOutbreakPanel
            states={overview?.states ?? ["Maharashtra", "Karnataka", "Kerala", "Tamil Nadu", "Delhi"]}
            diseases={overview?.diseases ?? ["Dengue", "Malaria", "Tuberculosis", "Typhoid"]}
          />
        )}

        {/* Tab 4: Immutable Security Audit Logs */}
        {activeTab === "audit" && (
          <Card>
            <CardHeader>
              <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
                <div>
                  <CardTitle className="text-base">Append-Only Clinical Security Audit Stream</CardTitle>
                  <CardDescription>
                    Tamper-evident record of clinical access events, imaging views, and prescription commits.
                  </CardDescription>
                </div>
                <div className="flex items-center gap-2">
                  <select
                    value={auditCategoryFilter}
                    onChange={(e) => {
                      setAuditCategoryFilter(e.target.value);
                      setAuditOffset(0);
                    }}
                    className="rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                  >
                    <option value="">All Categories</option>
                    <option value="XRAY_OVERLAY_READ">XRAY_OVERLAY_READ</option>
                    <option value="BREAK_GLASS_ACCESS">BREAK_GLASS_ACCESS</option>
                    <option value="PRESCRIPTION_COMMIT">PRESCRIPTION_COMMIT</option>
                  </select>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              {auditQuery.isLoading ? (
                <p className="text-sm text-slate-500">Loading audit logs...</p>
              ) : auditQuery.isError ? (
                <p className="text-sm text-rose-700">{auditQuery.error.message}</p>
              ) : (
                <>
                  <div className="overflow-x-auto">
                    <table className="min-w-full divide-y divide-slate-200 text-xs">
                      <thead className="bg-slate-50 text-left font-semibold text-slate-600">
                        <tr>
                          <th className="px-3 py-2">Timestamp</th>
                          <th className="px-3 py-2">Actor</th>
                          <th className="px-3 py-2">Category</th>
                          <th className="px-3 py-2">Resource</th>
                          <th className="px-3 py-2">Justification</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {(auditQuery.data?.logs ?? []).map((log) => (
                          <tr key={log.id} className="hover:bg-slate-50">
                            <td className="px-3 py-2 font-mono text-slate-500 whitespace-nowrap">
                              {log.created_at ? new Date(log.created_at).toLocaleString() : "—"}
                            </td>
                            <td className="px-3 py-2">
                              <span className="font-medium text-slate-900">{log.actor_name}</span>
                              <span className="ml-1.5 rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-mono text-slate-600">
                                {log.actor_role}
                              </span>
                            </td>
                            <td className="px-3 py-2 font-mono text-teal-800">{log.action_category}</td>
                            <td className="px-3 py-2 font-mono text-slate-600">{log.resource_table}</td>
                            <td className="px-3 py-2 text-slate-600 max-w-xs truncate">
                              {log.justification || "—"}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  <div className="flex items-center justify-between text-xs text-slate-600">
                    <span>
                      Showing {auditOffset + 1}–
                      {Math.min(auditOffset + 25, auditQuery.data?.total ?? 0)} of{" "}
                      {auditQuery.data?.total ?? 0}
                    </span>
                    <div className="flex gap-2">
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        disabled={auditOffset === 0}
                        onClick={() => setAuditOffset(Math.max(0, auditOffset - 25))}
                      >
                        Previous
                      </Button>
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        disabled={auditOffset + 25 >= (auditQuery.data?.total ?? 0)}
                        onClick={() => setAuditOffset(auditOffset + 25)}
                      >
                        Next
                      </Button>
                    </div>
                  </div>
                </>
              )}
            </CardContent>
          </Card>
        )}
      </div>
    </RoleGuard>
  );
}
