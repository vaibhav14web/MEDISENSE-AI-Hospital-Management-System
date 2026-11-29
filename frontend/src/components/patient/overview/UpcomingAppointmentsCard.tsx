"use client";

import React, { useState } from "react";
import Link from "next/link";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { StatusBadge } from "@/components/clinical/StatusBadge";
import { Button } from "@/components/ui/button";
import { Calendar, Clock, User, ArrowRight, X, AlertTriangle } from "lucide-react";
import { useCancelAppointment } from "@/hooks/usePatient";
import type { AppointmentItem } from "@/types/patient";

interface UpcomingAppointmentsCardProps {
  appointments: AppointmentItem[];
}

export function UpcomingAppointmentsCard({ appointments }: UpcomingAppointmentsCardProps) {
  const cancelMutation = useCancelAppointment();
  const [cancellingId, setCancellingId] = useState<string | null>(null);
  const [cancelReason, setCancelReason] = useState("");
  const [actionError, setActionError] = useState<string | null>(null);

  const activeAppointments = appointments.filter(
    (a) => a.status !== "cancelled" && a.status !== "completed"
  );

  const handleConfirmCancel = async (id: string) => {
    setActionError(null);
    try {
      await cancelMutation.mutateAsync({
        appointmentId: id,
        reason: cancelReason || "Cancelled by patient via Overview card",
      });
      setCancellingId(null);
      setCancelReason("");
    } catch (err: any) {
      setActionError(err.message || "Failed to cancel appointment");
    }
  };

  return (
    <Card className="border-slate-200 shadow-sm">
      <CardHeader className="pb-3 border-b border-slate-100">
        <div className="flex items-center justify-between">
          <CardTitle className="text-base font-semibold flex items-center gap-2 text-slate-900">
            <Calendar className="h-5 w-5 text-sky-600" />
            Upcoming Consultations ({activeAppointments.length})
          </CardTitle>
          <Link
            href="/patient/appointments"
            className="text-xs font-semibold text-sky-700 hover:text-sky-800 flex items-center gap-1"
          >
            <span>Book New / View All</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </CardHeader>

      <CardContent className="pt-4">
        {actionError && (
          <div className="mb-3 rounded-lg border border-rose-200 bg-rose-50 p-2.5 text-xs text-rose-800 flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 shrink-0 text-rose-600" />
            <span>{actionError}</span>
          </div>
        )}

        {activeAppointments.length === 0 ? (
          <div className="text-center py-6">
            <Calendar className="mx-auto h-8 w-8 text-slate-300" />
            <p className="mt-2 text-sm text-slate-500">No upcoming appointments scheduled.</p>
            <div className="mt-3">
              <Link href="/patient/appointments">
                <Button size="sm" variant="outline">
                  Browse Doctor OPD Slots
                </Button>
              </Link>
            </div>
          </div>
        ) : (
          <div className="space-y-3">
            {activeAppointments.map((appt) => (
              <div
                key={appt.id}
                className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-3 rounded-lg border border-slate-200 bg-white hover:border-slate-300 transition-colors"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-slate-900 text-sm">{appt.doctor_name}</span>
                    <StatusBadge
                      variant={appt.status === "scheduled" ? "scheduled" : "confirmed"}
                      label={appt.status.toUpperCase()}
                    />
                  </div>
                  <div className="text-xs text-slate-500 mt-0.5">
                    {appt.specialization} • {appt.department_name}
                  </div>
                  <div className="flex items-center gap-2 mt-1.5 text-xs font-medium text-slate-700">
                    <span className="inline-flex items-center gap-1">
                      <Clock className="h-3.5 w-3.5 text-slate-400" />
                      {appt.scheduled_at
                        ? new Date(appt.scheduled_at).toLocaleString("en-IN", {
                            dateStyle: "medium",
                            timeStyle: "short",
                          })
                        : "TBD"}
                    </span>
                    {appt.reason && (
                      <span className="text-slate-400">| Reason: {appt.reason}</span>
                    )}
                  </div>
                </div>

                <div className="flex items-center gap-2 self-end sm:self-center">
                  <Link href={`/patient/appointments?reschedule_id=${appt.id}`}>
                    <Button variant="outline" size="sm" className="h-8 text-xs">
                      Reschedule
                    </Button>
                  </Link>
                  <Button
                    variant="danger"
                    size="sm"
                    className="h-8 text-xs"
                    onClick={() => setCancellingId(appt.id)}
                  >
                    Cancel
                  </Button>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Cancellation confirmation modal */}
        {cancellingId && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 backdrop-blur-sm p-4">
            <div className="w-full max-w-md rounded-xl bg-white p-6 shadow-xl border border-slate-200">
              <div className="flex items-center justify-between pb-3 border-b border-slate-100">
                <h3 className="text-base font-semibold text-slate-900">Cancel Consultation</h3>
                <button
                  onClick={() => setCancellingId(null)}
                  className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
              <div className="mt-4 space-y-3">
                <p className="text-sm text-slate-600">
                  Are you sure you want to cancel this consultation? The doctor OPD slot will be immediately released for other patients.
                </p>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">
                    Reason for Cancellation (Optional)
                  </label>
                  <input
                    type="text"
                    value={cancelReason}
                    onChange={(e) => setCancelReason(e.target.value)}
                    placeholder="e.g. Schedule conflict, feeling better"
                    className="w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm focus:border-sky-500 focus:outline-none"
                  />
                </div>
              </div>
              <div className="mt-6 flex justify-end gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCancellingId(null)}
                  disabled={cancelMutation.isPending}
                >
                  Keep Appointment
                </Button>
                <Button
                  variant="danger"
                  size="sm"
                  onClick={() => handleConfirmCancel(cancellingId)}
                  isLoading={cancelMutation.isPending}
                >
                  Confirm Cancellation
                </Button>
              </div>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
