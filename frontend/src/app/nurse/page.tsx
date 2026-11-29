"use client";

import React, { useMemo, useState } from "react";
import { RoleGuard } from "@/components/auth/RoleGuard";
import { useAuth } from "@/hooks/useAuth";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { RiskBandBadge } from "@/components/clinical/RiskBandBadge";
import { UnavailableServiceNotice } from "@/components/clinical/UnavailableServiceNotice";
import { formatPatientEmergencyReason } from "@/components/clinical/EmergencyCircuitBreaker";
import { NurseIntakeStudio } from "@/components/nurse/NurseIntakeStudio";
import {
  useAcknowledgeEscalation,
  useFulfillNurseOrder,
  useNurseOrders,
  useNurseQueue,
  useStartNurseOrder,
} from "@/hooks/useNurse";
import { sortNurseOrdersByUrgency } from "@/lib/phase4-helpers";
import { ApiError } from "@/types/auth";
import {
  AlertTriangle,
  CheckCircle2,
  ClipboardList,
  HeartPulse,
  Play,
  RefreshCw,
  Users,
} from "lucide-react";

export default function NurseDashboardPage() {
  const { user } = useAuth();
  const [activeTab, setActiveTab] = useState<"queue" | "intake" | "orders">("queue");
  const [selectedPatientId, setSelectedPatientId] = useState<string>("");
  const [fulfillNotes, setFulfillNotes] = useState<Record<string, string>>({});

  const queueQuery = useNurseQueue();
  const ordersQuery = useNurseOrders();
  const ackEscalation = useAcknowledgeEscalation();
  const startOrder = useStartNurseOrder();
  const fulfillOrder = useFulfillNurseOrder();

  const patients = queueQuery.data?.patients ?? [];
  const escalations = queueQuery.data?.unacknowledged_escalations ?? [];
  const summary = queueQuery.data?.summary;

  const sortedOrders = useMemo(
    () => sortNurseOrdersByUrgency(ordersQuery.data?.orders ?? []),
    [ordersQuery.data?.orders]
  );

  const openPatientIntake = (patientId: string) => {
    setSelectedPatientId(patientId);
    setActiveTab("intake");
  };

  return (
    <RoleGuard allowedRoles={["NURSE"]}>
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8 space-y-6">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-slate-200 pb-5">
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">
              Nurse Station
            </h1>
            <p className="mt-1 text-sm text-slate-500">
              Nurse {user?.first_name} {user?.last_name || ""} — Ward queue, vitals, and physician orders.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => {
                queueQuery.refetch();
                ordersQuery.refetch();
              }}
            >
              <RefreshCw className="h-4 w-4 mr-1.5" />
              Refresh Shift Data
            </Button>
          </div>
        </div>

        {/* Unacknowledged Emergency Escalations Banner */}
        {escalations.length > 0 && (
          <div className="rounded-lg border-2 border-rose-500 bg-rose-50 p-4 space-y-3">
            <div className="flex items-center gap-2 text-rose-900 font-semibold text-sm">
              <AlertTriangle className="h-5 w-5 text-rose-600 shrink-0" />
              <span>
                {escalations.length} Unacknowledged Emergency Triage Escalation(s) Requiring Immediate Action
              </span>
            </div>
            <div className="space-y-2">
              {escalations.map((esc) => (
                <div
                  key={esc.id}
                  className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 rounded-md bg-white border border-rose-200 px-3 py-2"
                >
                  <div className="text-xs">
                    <span className="font-semibold text-slate-900">{esc.patient_name}</span>
                    <span className="mx-2 text-slate-400">•</span>
                    <span className="text-rose-700">{formatPatientEmergencyReason(esc.triggered_by_rule)}</span>
                  </div>
                  <Button
                    type="button"
                    size="sm"
                    variant="danger"
                    disabled={ackEscalation.isPending}
                    onClick={() => ackEscalation.mutate(esc.id)}
                  >
                    Acknowledge Escalation
                  </Button>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* KPI Strip */}
        <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
          <Card>
            <CardContent className="pt-4">
              <p className="text-xs text-slate-500">Assigned Patients</p>
              <p className="mt-1 text-2xl font-bold font-mono text-slate-900">
                {summary?.total_assigned ?? 0}
              </p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="pt-4">
              <p className="text-xs text-rose-600 font-medium">Critical / High NEWS2</p>
              <p className="mt-1 text-2xl font-bold font-mono text-rose-700">
                {summary?.critical_acuity_count ?? 0}
              </p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="pt-4">
              <p className="text-xs text-amber-600 font-medium">Moderate Acuity</p>
              <p className="mt-1 text-2xl font-bold font-mono text-amber-700">
                {summary?.moderate_acuity_count ?? 0}
              </p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="pt-4">
              <p className="text-xs text-slate-500">Active Orders (STAT)</p>
              <p className="mt-1 text-2xl font-bold font-mono text-slate-900">
                {ordersQuery.data?.total ?? 0}{" "}
                <span className="text-xs text-rose-600">({ordersQuery.data?.stat_count ?? 0} STAT)</span>
              </p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="pt-4">
              <p className="text-xs text-slate-500">Unmonitored</p>
              <p className="mt-1 text-2xl font-bold font-mono text-slate-700">
                {summary?.unmonitored_count ?? 0}
              </p>
            </CardContent>
          </Card>
        </div>

        {/* Navigation Tabs */}
        <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-3">
          <Button
            type="button"
            variant={activeTab === "queue" ? "primary" : "outline"}
            onClick={() => setActiveTab("queue")}
          >
            <Users className="h-4 w-4 mr-1.5" />
            Ward Queue ({patients.length})
          </Button>
          <Button
            type="button"
            variant={activeTab === "intake" ? "primary" : "outline"}
            onClick={() => setActiveTab("intake")}
          >
            <HeartPulse className="h-4 w-4 mr-1.5" />
            Vitals, Labs, X-Ray &amp; SBAR
          </Button>
          <Button
            type="button"
            variant={activeTab === "orders" ? "primary" : "outline"}
            onClick={() => setActiveTab("orders")}
          >
            <ClipboardList className="h-4 w-4 mr-1.5" />
            Physician Orders ({ordersQuery.data?.total ?? 0})
          </Button>
        </div>

        {/* Tab 1: Ward Queue */}
        {activeTab === "queue" && (
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Assigned Shift Patient Queue</CardTitle>
              <CardDescription>
                Patients currently assigned to your active shift.
              </CardDescription>
            </CardHeader>
            <CardContent>
              {queueQuery.isLoading ? (
                <p className="text-sm text-slate-500 py-6">Loading shift queue...</p>
              ) : queueQuery.isError ? (
                queueQuery.error instanceof ApiError && queueQuery.error.status === 503 ? (
                  <UnavailableServiceNotice serviceName="Nurse Ward Queue" errorDetail={queueQuery.error.message} />
                ) : (
                  <p className="text-sm text-rose-700">{queueQuery.error.message}</p>
                )
              ) : patients.length === 0 ? (
                <p className="text-sm text-slate-500 py-6">
                  No patients are currently assigned to your active shift window.
                </p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="min-w-full divide-y divide-slate-200 text-sm">
                    <thead className="bg-slate-50 text-left text-xs font-semibold text-slate-600">
                      <tr>
                        <th className="px-3 py-2.5">Patient</th>
                        <th className="px-3 py-2.5">Latest NEWS2</th>
                        <th className="px-3 py-2.5">Vitals Snapshot</th>
                        <th className="px-3 py-2.5">Allergies</th>
                        <th className="px-3 py-2.5 text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {patients.map((p) => {
                        const v = p.latest_vitals;
                        const band = v?.news2?.risk_band;
                        return (
                          <tr key={p.patient_id} className="hover:bg-slate-50">
                            <td className="px-3 py-3">
                              <div className="font-medium text-slate-900">{p.full_name}</div>
                              <div className="text-xs text-slate-500">
                                {p.gender || "—"} • {p.blood_group || "Blood group N/A"}
                              </div>
                            </td>
                            <td className="px-3 py-3">
                              {v ? (
                                <RiskBandBadge
                                  band={band === "HIGH" ? "EMERGENCY" : band || "LOW"}
                                  score={v.news2.total_score}
                                />
                              ) : (
                                <span className="text-xs text-slate-400">No vitals yet</span>
                              )}
                            </td>
                            <td className="px-3 py-3 font-mono text-xs text-slate-700">
                              {v
                                ? `RR ${v.respiratory_rate} | SpO2 ${v.oxygen_saturation}% | BP ${v.systolic_bp}/${v.diastolic_bp ?? "—"} | HR ${v.heart_rate} | ${v.temperature}°C`
                                : "Awaiting intake"}
                            </td>
                            <td className="px-3 py-3 text-xs text-slate-600">
                              {p.active_allergies && p.active_allergies.length > 0
                                ? p.active_allergies.map((a) => a.allergen).join(", ")
                                : "None documented"}
                            </td>
                            <td className="px-3 py-3 text-right">
                              <Button
                                type="button"
                                size="sm"
                                variant="outline"
                                onClick={() => openPatientIntake(p.patient_id)}
                              >
                                Intake / SBAR
                              </Button>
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

        {/* Tab 2: Intake & SBAR Studio */}
        {activeTab === "intake" && (
          <NurseIntakeStudio
            patients={patients}
            selectedPatientId={selectedPatientId || patients[0]?.patient_id || ""}
            onSelectPatient={setSelectedPatientId}
          />
        )}

        {/* Tab 3: Physician Orders Worklist */}
        {activeTab === "orders" && (
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Prioritized Physician Orders Worklist</CardTitle>
              <CardDescription>
                Ordered STAT → URGENT → ROUTINE. Start pending orders and fulfill nursing care tasks with audited notes.
              </CardDescription>
            </CardHeader>
            <CardContent>
              {ordersQuery.isLoading ? (
                <p className="text-sm text-slate-500 py-6">Loading physician orders...</p>
              ) : ordersQuery.isError ? (
                <p className="text-sm text-rose-700">{ordersQuery.error.message}</p>
              ) : sortedOrders.length === 0 ? (
                <p className="text-sm text-slate-500 py-6">No active physician orders in your care scope.</p>
              ) : (
                <div className="space-y-3">
                  {sortedOrders.map((order) => (
                    <div
                      key={order.id}
                      className="rounded-lg border border-slate-200 bg-white p-4 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-3"
                    >
                      <div className="space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span
                            className={`rounded px-2 py-0.5 text-xs font-mono font-semibold border ${
                              order.urgency === "STAT"
                                ? "bg-rose-50 text-rose-800 border-rose-300"
                                : order.urgency === "URGENT"
                                ? "bg-amber-50 text-amber-800 border-amber-300"
                                : "bg-slate-100 text-slate-700 border-slate-300"
                            }`}
                          >
                            {order.urgency}
                          </span>
                          <span className="font-semibold text-sm text-slate-900">{order.order_title}</span>
                          <span className="font-mono text-xs text-slate-500">[{order.order_code}]</span>
                          <span className="text-xs rounded bg-slate-100 px-2 py-0.5 text-slate-700">
                            {order.status}
                          </span>
                        </div>
                        <p className="text-xs text-slate-600">
                          Patient: <span className="font-medium">{order.patient_name || order.patient_id}</span>
                          {order.doctor_name ? ` • Ordered by ${order.doctor_name}` : ""}
                        </p>
                        {order.clinical_instructions && (
                          <p className="text-xs text-slate-500">{order.clinical_instructions}</p>
                        )}
                      </div>

                      <div className="flex flex-wrap items-center gap-2">
                        {order.status === "PENDING" && (
                          <Button
                            type="button"
                            size="sm"
                            variant="outline"
                            disabled={startOrder.isPending}
                            onClick={() => startOrder.mutate(order.id)}
                          >
                            <Play className="h-3.5 w-3.5 mr-1" />
                            Start Order
                          </Button>
                        )}
                        {order.order_type === "NURSING_CARE" &&
                          (order.status === "PENDING" || order.status === "IN_PROGRESS") && (
                            <div className="flex items-center gap-2">
                              <Input
                                placeholder="Completion notes..."
                                value={fulfillNotes[order.id] || ""}
                                onChange={(e) =>
                                  setFulfillNotes({ ...fulfillNotes, [order.id]: e.target.value })
                                }
                                className="h-8 w-44 text-xs"
                              />
                              <Button
                                type="button"
                                size="sm"
                                disabled={fulfillOrder.isPending}
                                onClick={() =>
                                  fulfillOrder.mutate({
                                    orderId: order.id,
                                    completionNotes:
                                      fulfillNotes[order.id] || "Completed per nursing protocol.",
                                  })
                                }
                              >
                                <CheckCircle2 className="h-3.5 w-3.5 mr-1" />
                                Fulfill
                              </Button>
                            </div>
                          )}
                        {order.order_type !== "NURSING_CARE" && (
                          <Button
                            type="button"
                            size="sm"
                            variant="outline"
                            onClick={() => openPatientIntake(order.patient_id)}
                          >
                            Record {order.order_type === "IMAGING" ? "X-Ray" : "Lab"} Result
                          </Button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        )}
      </div>
    </RoleGuard>
  );
}
