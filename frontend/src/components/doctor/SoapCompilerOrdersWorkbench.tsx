"use client";

import React, { useState } from "react";
import {
  FileText,
  Sparkles,
  RefreshCw,
  Plus,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  Clock,
  ShieldCheck,
  Send,
  Copy,
  ChevronDown,
  Layers,
  Activity,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  useCompileSoap,
  useDoctorOrders,
  useCreateDoctorOrder,
  useDiscontinueDoctorOrder,
} from "@/hooks/useDoctor";
import {
  ORDER_CODE_CATALOG,
  OrderType,
  OrderUrgency,
  PhysicianOrderResponse,
  StructuredDoctorSOAP,
} from "@/types/doctor";
import {
  isValidOrderCode,
  isValidDiscontinueReason,
} from "@/lib/doctor-safety";
import { UnavailableServiceNotice } from "@/components/clinical/UnavailableServiceNotice";

interface SoapCompilerOrdersWorkbenchProps {
  patientId: string;
}

export function SoapCompilerOrdersWorkbench({
  patientId,
}: SoapCompilerOrdersWorkbenchProps) {
  // SOAP compiler state
  const compileSoapMutation = useCompileSoap(patientId);
  const soapNote: StructuredDoctorSOAP | undefined = compileSoapMutation.data;
  const [copiedSoap, setCopiedSoap] = useState(false);

  // Orders queries and mutations
  const ordersQuery = useDoctorOrders(patientId);
  const createOrderMutation = useCreateDoctorOrder(patientId);
  const discontinueOrderMutation = useDiscontinueDoctorOrder(patientId);

  // New Order modal state
  const [showNewOrderModal, setShowNewOrderModal] = useState(false);
  const [orderType, setOrderType] = useState<OrderType>("LAB_TEST");
  const [selectedCatalogItem, setSelectedCatalogItem] = useState<{
    code: string;
    title: string;
  }>(ORDER_CODE_CATALOG.LAB_TEST[0]);
  const [urgency, setUrgency] = useState<OrderUrgency>("ROUTINE");
  const [clinicalInstructions, setClinicalInstructions] = useState("");

  // Discontinue order modal state
  const [discontinueTarget, setDiscontinueTarget] = useState<PhysicianOrderResponse | null>(null);
  const [discontinueReason, setDiscontinueReason] = useState("");
  const [discontinueError, setDiscontinueError] = useState<string | null>(null);

  // Available catalog items for current order type
  const currentCatalogOptions = ORDER_CODE_CATALOG[orderType] || [];

  const handleOrderTypeChange = (newType: OrderType) => {
    setOrderType(newType);
    const options = ORDER_CODE_CATALOG[newType];
    if (options && options.length > 0) {
      setSelectedCatalogItem(options[0]);
    }
  };

  const handleCompileSoap = async () => {
    try {
      await compileSoapMutation.mutateAsync();
    } catch {
      // Handled by mutation error state
    }
  };

  const handleCopySoap = () => {
    if (!soapNote) return;
    const text = `
=== STRUCTURED CLINICAL SOAP NOTE (ICMR Protocol: ${soapNote.verified_protocol_id}) ===

[SUBJECTIVE]
${soapNote.subjective_summary}

[OBJECTIVE]
${soapNote.objective_synthesis}

[ASSESSMENT / DIFFERENTIALS]
${soapNote.differential_diagnoses
  .map((d) => `- ${d.condition_name} (${d.icd10_code}) [Likelihood: ${d.likelihood}] — Evidence: ${d.supporting_clinical_evidence}`)
  .join("\n")}

[PLAN & ICMR CARE PROTOCOLS]
Confirmative Tests:
${soapNote.recommended_confirmative_tests.map((t) => `* ${t}`).join("\n")}

Management Plan:
${soapNote.icmr_aligned_care_plan.map((p) => `* ${p}`).join("\n")}
    `.trim();

    navigator.clipboard.writeText(text);
    setCopiedSoap(true);
    setTimeout(() => setCopiedSoap(false), 2500);
  };

  const handleCreateOrder = async () => {
    if (!isValidOrderCode(orderType, selectedCatalogItem.code)) {
      return;
    }

    try {
      await createOrderMutation.mutateAsync({
        order_type: orderType,
        order_code: selectedCatalogItem.code,
        order_title: selectedCatalogItem.title,
        clinical_instructions: clinicalInstructions.trim() || undefined,
        urgency,
        idempotency_key: typeof crypto !== "undefined" && crypto.randomUUID ? crypto.randomUUID() : undefined,
      });

      setShowNewOrderModal(false);
      setClinicalInstructions("");
    } catch {
      // Handled by createOrderMutation
    }
  };

  const handleOpenDiscontinue = (order: PhysicianOrderResponse) => {
    setDiscontinueTarget(order);
    setDiscontinueReason("");
    setDiscontinueError(null);
  };

  const handleSubmitDiscontinue = async () => {
    if (!discontinueTarget) return;

    if (!isValidDiscontinueReason(discontinueReason)) {
      setDiscontinueError("Discontinuation justification must be at least 10 characters.");
      return;
    }

    try {
      await discontinueOrderMutation.mutateAsync({
        orderId: discontinueTarget.id,
        payload: {
          discontinue_reason: discontinueReason.trim(),
        },
      });

      setDiscontinueTarget(null);
    } catch (err: any) {
      setDiscontinueError(err?.message || "Failed to discontinue order.");
    }
  };

  const orders = ordersQuery.data || [];

  return (
    <div className="space-y-6">
      {/* 1. AI SOAP Note Section */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 border-b border-slate-200 pb-3">
          <div className="flex items-center space-x-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-100 text-indigo-700">
              <FileText className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="font-bold text-slate-900 text-lg">
                  AI SOAP Clinical Progress Note
                </h3>
                <span className="rounded-md bg-indigo-100 px-2 py-0.5 text-xs font-semibold text-indigo-800">
                  ICMR Protocol Grounded
                </span>
              </div>
              <p className="text-xs text-slate-500">
                Synthesizes Subjective, Objective, Assessment, and Plan from validated patient chart data.
              </p>
            </div>
          </div>

          <div className="flex items-center space-x-2">
            {soapNote && (
              <Button
                variant="outline"
                size="sm"
                onClick={handleCopySoap}
                className="gap-1.5 h-8 text-xs font-semibold"
              >
                {copiedSoap ? (
                  <>
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                    <span>Copied!</span>
                  </>
                ) : (
                  <>
                    <Copy className="h-3.5 w-3.5" />
                    <span>Copy Note</span>
                  </>
                )}
              </Button>
            )}

            <Button
              variant="primary"
              size="sm"
              onClick={handleCompileSoap}
              disabled={compileSoapMutation.isPending}
              className="gap-1.5 h-8 text-xs font-semibold"
            >
              {compileSoapMutation.isPending ? (
                <>
                  <RefreshCw className="h-3.5 w-3.5 animate-spin" />
                  <span>Compiling SOAP...</span>
                </>
              ) : (
                <>
                  <Sparkles className="h-3.5 w-3.5" />
                  <span>Compile AI SOAP Note</span>
                </>
              )}
            </Button>
          </div>
        </div>

        {/* Fail-Closed SOAP Compiler Error */}
        {compileSoapMutation.isError && (
          <UnavailableServiceNotice
            serviceName="ICMR Clinical SOAP Compiler Service"
            errorDetail={
              (compileSoapMutation.error as any)?.message ||
              "Unable to synthesize SOAP progress note. Fail closed mode active."
            }
            onRetry={handleCompileSoap}
          />
        )}

        {/* Compiled SOAP Note Display */}
        {soapNote ? (
          <div className="space-y-4">
            <div className="flex items-center justify-between bg-slate-50 p-2.5 rounded-lg border border-slate-200 text-xs">
              <span className="font-semibold text-slate-700">
                Grounding Protocol: <span className="font-mono text-indigo-700">{soapNote.verified_protocol_id}</span>
              </span>
              <span className="text-[11px] font-medium text-slate-500">Deterministic Clinical Synthesis</span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Subjective */}
              <div className="rounded-xl border border-slate-200 bg-slate-50/50 p-4 space-y-1.5">
                <span className="text-[11px] font-bold uppercase tracking-wider text-indigo-700">
                  [S] Subjective Symptoms &amp; History
                </span>
                <p className="text-xs text-slate-700 leading-relaxed">
                  {soapNote.subjective_summary}
                </p>
              </div>

              {/* Objective */}
              <div className="rounded-xl border border-slate-200 bg-slate-50/50 p-4 space-y-1.5">
                <span className="text-[11px] font-bold uppercase tracking-wider text-indigo-700">
                  [O] Objective Vitals &amp; Lab Data
                </span>
                <p className="text-xs text-slate-700 leading-relaxed">
                  {soapNote.objective_synthesis}
                </p>
              </div>
            </div>

            {/* Assessment / Differentials */}
            <div className="rounded-xl border border-slate-200 bg-white p-4 space-y-3">
              <span className="text-[11px] font-bold uppercase tracking-wider text-indigo-700 block">
                [A] Assessment &amp; Differential Diagnoses
              </span>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                {soapNote.differential_diagnoses.map((diff, i) => (
                  <div
                    key={i}
                    className="rounded-lg border border-slate-100 bg-slate-50 p-3 text-xs space-y-1"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-slate-900">{diff.condition_name}</span>
                      <span className="font-mono text-[10px] font-bold text-indigo-700 bg-indigo-50 px-1.5 py-0.2 rounded border border-indigo-200">
                        {diff.icd10_code}
                      </span>
                    </div>
                    <div className="text-[11px] font-semibold text-slate-500">
                      Likelihood: <span className="text-slate-800">{diff.likelihood}</span>
                    </div>
                    <p className="text-slate-600 text-[11px]">{diff.supporting_clinical_evidence}</p>
                  </div>
                ))}
              </div>
            </div>

            {/* Plan */}
            <div className="rounded-xl border border-slate-200 bg-slate-50/50 p-4 space-y-3">
              <span className="text-[11px] font-bold uppercase tracking-wider text-indigo-700 block">
                [P] Plan &amp; Protocol Guidelines
              </span>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
                <div>
                  <span className="font-bold text-slate-800 block mb-1">Recommended Confirmative Tests:</span>
                  <ul className="list-disc pl-4 space-y-1 text-slate-600">
                    {soapNote.recommended_confirmative_tests.map((t, idx) => (
                      <li key={idx}>{t}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <span className="font-bold text-slate-800 block mb-1">ICMR Care Management Steps:</span>
                  <ul className="list-disc pl-4 space-y-1 text-slate-600">
                    {soapNote.icmr_aligned_care_plan.map((p, idx) => (
                      <li key={idx}>{p}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          </div>
        ) : (
          <div className="py-6 text-center text-xs text-slate-400">
            Click &ldquo;Compile AI SOAP Note&rdquo; to generate a comprehensive progress note grounded in ICMR protocols.
          </div>
        )}
      </div>

      {/* 2. CPOE Physician Orders Workbench */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
        <div className="flex items-center justify-between border-b border-slate-200 pb-3">
          <div className="flex items-center space-x-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-sky-100 text-sky-700">
              <Layers className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="font-bold text-slate-900 text-lg">
                  CPOE Physician Orders Workbench
                </h3>
                <span className="rounded-md bg-sky-100 px-2 py-0.5 text-xs font-semibold text-sky-800">
                  {orders.length} Active Order(s)
                </span>
              </div>
              <p className="text-xs text-slate-500">
                Order lab tests, imaging studies, and nursing care from standard clinical catalog.
              </p>
            </div>
          </div>

          <Button
            variant="primary"
            size="sm"
            onClick={() => setShowNewOrderModal(true)}
            className="gap-1.5 h-8 text-xs font-semibold"
          >
            <Plus className="h-4 w-4" />
            <span>Place New Order</span>
          </Button>
        </div>

        {/* Orders Table */}
        {ordersQuery.isLoading ? (
          <div className="h-40 rounded-xl bg-slate-50 animate-pulse border border-slate-200" />
        ) : orders.length === 0 ? (
          <div className="py-8 text-center text-xs text-slate-400">
            No active physician orders recorded for this patient. Click &ldquo;Place New Order&rdquo; to initiate.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-700">
              <thead className="bg-slate-50 text-[11px] font-semibold text-slate-500 uppercase">
                <tr>
                  <th className="py-2.5 px-3">Order Code &amp; Title</th>
                  <th className="py-2.5 px-3">Type</th>
                  <th className="py-2.5 px-3">Urgency</th>
                  <th className="py-2.5 px-3">Status</th>
                  <th className="py-2.5 px-3">Instructions</th>
                  <th className="py-2.5 px-3">Ordered At</th>
                  <th className="py-2.5 px-2 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {orders.map((order) => {
                  const isDiscontinued = order.status === "DISCONTINUED";

                  return (
                    <tr
                      key={order.id}
                      className={`hover:bg-slate-50/50 ${
                        isDiscontinued ? "opacity-60 bg-slate-50/40" : ""
                      }`}
                    >
                      <td className="py-3 px-3">
                        <div className="font-semibold text-slate-900">{order.order_title}</div>
                        <div className="font-mono text-[10px] text-slate-400">
                          Code: {order.order_code}
                        </div>
                      </td>

                      <td className="py-3 px-3">
                        <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-bold text-slate-700 uppercase">
                          {order.order_type}
                        </span>
                      </td>

                      <td className="py-3 px-3">
                        <span
                          className={`rounded px-2 py-0.5 text-[10px] font-bold uppercase ${
                            order.urgency === "STAT"
                              ? "bg-rose-100 text-rose-800 animate-pulse"
                              : order.urgency === "URGENT"
                              ? "bg-amber-100 text-amber-800"
                              : "bg-slate-100 text-slate-700"
                          }`}
                        >
                          {order.urgency}
                        </span>
                      </td>

                      <td className="py-3 px-3">
                        <span
                          className={`rounded px-2 py-0.5 text-[10px] font-bold uppercase ${
                            order.status === "COMPLETED"
                              ? "bg-emerald-100 text-emerald-800"
                              : order.status === "IN_PROGRESS"
                              ? "bg-sky-100 text-sky-800"
                              : order.status === "DISCONTINUED"
                              ? "bg-rose-100 text-rose-800 line-through"
                              : "bg-amber-100 text-amber-800"
                          }`}
                        >
                          {order.status}
                        </span>
                      </td>

                      <td className="py-3 px-3 text-slate-600 max-w-xs truncate">
                        {order.clinical_instructions || "—"}
                      </td>

                      <td className="py-3 px-3 text-slate-500 font-mono text-[11px]">
                        {new Date(order.ordered_at).toLocaleTimeString([], {
                          hour: "2-digit",
                          minute: "2-digit",
                        })}
                      </td>

                      <td className="py-3 px-2 text-right">
                        {!isDiscontinued && (
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => handleOpenDiscontinue(order)}
                            className="h-6 text-[10px] text-rose-700 border-rose-200 hover:bg-rose-50"
                          >
                            Discontinue
                          </Button>
                        )}
                        {isDiscontinued && order.discontinue_reason && (
                          <span
                            title={order.discontinue_reason}
                            className="text-[10px] text-slate-400 italic cursor-help"
                          >
                            Reason: {order.discontinue_reason.slice(0, 15)}...
                          </span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* 3. New Order Modal */}
      {showNewOrderModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-xs">
          <div className="w-full max-w-lg rounded-2xl border border-slate-200 bg-white p-6 shadow-xl space-y-4">
            <div className="flex items-center justify-between border-b border-slate-200 pb-3">
              <h4 className="font-bold text-slate-900 text-base">Place New Physician Order</h4>
              <button
                type="button"
                onClick={() => setShowNewOrderModal(false)}
                className="text-slate-400 hover:text-slate-600"
              >
                <XCircle className="h-5 w-5" />
              </button>
            </div>

            <div className="space-y-3">
              {/* Order Type */}
              <div>
                <label className="block text-xs font-bold text-slate-600 uppercase">
                  Order Type
                </label>
                <div className="mt-1 flex gap-2">
                  {(["LAB_TEST", "IMAGING", "NURSING_CARE"] as const).map((type) => (
                    <button
                      key={type}
                      type="button"
                      onClick={() => handleOrderTypeChange(type)}
                      className={`flex-1 rounded-lg border py-1.5 text-xs font-semibold transition ${
                        orderType === type
                          ? "border-sky-500 bg-sky-50 text-sky-800"
                          : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                      }`}
                    >
                      {type.replace(/_/g, " ")}
                    </button>
                  ))}
                </div>
              </div>

              {/* Order Catalog Select */}
              <div>
                <label className="block text-xs font-bold text-slate-600 uppercase">
                  Select Item from Catalog
                </label>
                <select
                  value={selectedCatalogItem.code}
                  onChange={(e) => {
                    const found = currentCatalogOptions.find((c) => c.code === e.target.value);
                    if (found) setSelectedCatalogItem(found);
                  }}
                  className="mt-1 w-full rounded-md border border-slate-300 p-2 text-xs focus:border-sky-500 focus:outline-hidden"
                >
                  {currentCatalogOptions.map((opt) => (
                    <option key={opt.code} value={opt.code}>
                      [{opt.code}] {opt.title}
                    </option>
                  ))}
                </select>
              </div>

              {/* Urgency */}
              <div>
                <label className="block text-xs font-bold text-slate-600 uppercase">
                  Urgency Level
                </label>
                <div className="mt-1 flex gap-2">
                  {(["ROUTINE", "URGENT", "STAT"] as const).map((urg) => (
                    <button
                      key={urg}
                      type="button"
                      onClick={() => setUrgency(urg)}
                      className={`flex-1 rounded-lg border py-1.5 text-xs font-semibold transition ${
                        urgency === urg
                          ? urg === "STAT"
                            ? "border-rose-500 bg-rose-50 text-rose-800"
                            : urg === "URGENT"
                            ? "border-amber-500 bg-amber-50 text-amber-800"
                            : "border-sky-500 bg-sky-50 text-sky-800"
                          : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                      }`}
                    >
                      {urg}
                    </button>
                  ))}
                </div>
              </div>

              {/* Clinical Instructions */}
              <div>
                <label className="block text-xs font-bold text-slate-600 uppercase">
                  Clinical Instructions (Optional)
                </label>
                <textarea
                  rows={2}
                  value={clinicalInstructions}
                  onChange={(e) => setClinicalInstructions(e.target.value)}
                  placeholder="e.g. Serial monitoring every 4 hours, fasting sample, etc."
                  className="mt-1 w-full rounded-md border border-slate-300 p-2 text-xs focus:border-sky-500 focus:outline-hidden"
                />
              </div>
            </div>

            <div className="flex items-center justify-end space-x-2 pt-3 border-t border-slate-100">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setShowNewOrderModal(false)}
                disabled={createOrderMutation.isPending}
              >
                Cancel
              </Button>
              <Button
                variant="primary"
                size="sm"
                onClick={handleCreateOrder}
                disabled={createOrderMutation.isPending}
                className="gap-1.5"
              >
                {createOrderMutation.isPending ? (
                  <>
                    <RefreshCw className="h-3.5 w-3.5 animate-spin" />
                    <span>Placing...</span>
                  </>
                ) : (
                  <>
                    <Send className="h-3.5 w-3.5" />
                    <span>Submit Order</span>
                  </>
                )}
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* 4. Discontinue Order Modal */}
      {discontinueTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-xs">
          <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-6 shadow-xl space-y-4">
            <div className="flex items-center justify-between border-b border-slate-200 pb-3">
              <div className="flex items-center space-x-2 text-rose-600">
                <AlertTriangle className="h-5 w-5" />
                <h4 className="font-bold text-slate-900 text-base">Discontinue Physician Order</h4>
              </div>
              <button
                type="button"
                onClick={() => setDiscontinueTarget(null)}
                className="text-slate-400 hover:text-slate-600"
              >
                <XCircle className="h-5 w-5" />
              </button>
            </div>

            <p className="text-xs text-slate-600">
              You are discontinuing <strong>{discontinueTarget.order_title}</strong> ({discontinueTarget.order_code}).
              Per hospital governance, enter a clinical discontinuation justification (minimum 10 characters).
            </p>

            <div>
              <div className="flex items-center justify-between">
                <label className="block text-xs font-bold text-slate-600 uppercase">
                  Discontinuation Justification
                </label>
                <span
                  className={`font-mono text-xs font-bold ${
                    discontinueReason.trim().length >= 10 ? "text-emerald-700" : "text-amber-700"
                  }`}
                >
                  {discontinueReason.trim().length} / 10 min chars
                </span>
              </div>
              <textarea
                rows={3}
                value={discontinueReason}
                onChange={(e) => {
                  setDiscontinueReason(e.target.value);
                  setDiscontinueError(null);
                }}
                placeholder="e.g. Clinical improvement noted; lab test no longer indicated."
                className="mt-1 w-full rounded-md border border-slate-300 p-2 text-xs focus:border-rose-500 focus:outline-hidden"
              />
              {discontinueError && (
                <p className="mt-1 text-xs text-rose-600 font-semibold">{discontinueError}</p>
              )}
            </div>

            <div className="flex items-center justify-end space-x-2 pt-3 border-t border-slate-100">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setDiscontinueTarget(null)}
                disabled={discontinueOrderMutation.isPending}
              >
                Cancel
              </Button>
              <Button
                variant="primary"
                size="sm"
                onClick={handleSubmitDiscontinue}
                disabled={
                  discontinueOrderMutation.isPending ||
                  !isValidDiscontinueReason(discontinueReason)
                }
                className="bg-rose-600 hover:bg-rose-700 border-rose-600 text-white gap-1.5"
              >
                {discontinueOrderMutation.isPending ? (
                  <>
                    <RefreshCw className="h-3.5 w-3.5 animate-spin" />
                    <span>Discontinuing...</span>
                  </>
                ) : (
                  <span>Confirm Discontinue</span>
                )}
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
