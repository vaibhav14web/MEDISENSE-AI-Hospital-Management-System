"use client";

import React, { useState, useEffect } from "react";
import { useSearchParams } from "next/navigation";
import {
  usePatientOverview,
  useDoctorAvailability,
  useBookAppointment,
  useRescheduleAppointment,
  useCancelAppointment,
} from "@/hooks/usePatient";
import { isEmergencyBreakerTriggered, isDateWithinHorizon } from "@/lib/patient-safety";
import { EmergencyCircuitBreaker } from "@/components/clinical/EmergencyCircuitBreaker";
import { StatusBadge } from "@/components/clinical/StatusBadge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import {
  Calendar as CalendarIcon,
  Clock,
  User,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Building2,
  ShieldAlert,
  Loader2,
  RefreshCw,
  Phone,
} from "lucide-react";
import type { AvailableDoctorItem, DoctorTimeSlot } from "@/types/patient";

export function SlotDiscoveryBooking() {
  const searchParams = useSearchParams();
  const rescheduleParamId = searchParams.get("reschedule_id");

  const { data: overview, isLoading: overviewLoading, refetch: refetchOverview } = usePatientOverview();
  const bookMutation = useBookAppointment();
  const rescheduleMutation = useRescheduleAppointment();
  const cancelMutation = useCancelAppointment();

  // 90-day horizon calculation
  const today = new Date();
  const todayStr = today.toISOString().split("T")[0];
  const maxDate = new Date(Date.now() + 90 * 86400000);
  const maxDateStr = maxDate.toISOString().split("T")[0];

  const doctors = overview?.available_doctors || [];
  const [selectedDoctorId, setSelectedDoctorId] = useState<string>("");
  const [selectedDate, setSelectedDate] = useState<string>(todayStr);
  const [selectedSlot, setSelectedSlot] = useState<DoctorTimeSlot | null>(null);

  // Form inputs
  const [reason, setReason] = useState("");
  const [notes, setNotes] = useState("");
  const [bookingError, setBookingError] = useState<string | null>(null);
  const [bookingSuccess, setBookingSuccess] = useState<string | null>(null);

  // Reschedule state
  const [rescheduleTargetId, setRescheduleTargetId] = useState<string | null>(rescheduleParamId);

  // Emergency Breaker Detection
  const hasEmergencyInOverview = isEmergencyBreakerTriggered(overview);
  const [emergencyActive, setEmergencyActive] = useState<boolean>(hasEmergencyInOverview);
  const [emergencyReason, setEmergencyReason] = useState<string>(
    overview?.active_emergency_escalation?.triggered_by_rule ||
      "Urgent warning symptoms require immediate emergency evaluation. Routine outpatient booking is temporarily paused for your safety."
  );

  useEffect(() => {
    if (hasEmergencyInOverview) {
      setEmergencyActive(true);
    }
  }, [hasEmergencyInOverview]);

  // Set default doctor when doctors load
  useEffect(() => {
    if (doctors.length > 0 && !selectedDoctorId) {
      setSelectedDoctorId(doctors[0].id);
    }
  }, [doctors, selectedDoctorId]);

  // Fetch live availability for selected doctor and date
  const {
    data: availability,
    isLoading: availabilityLoading,
    refetch: refetchSlots,
  } = useDoctorAvailability(selectedDoctorId || undefined, selectedDate);

  const handleBookingSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedSlot || !selectedDoctorId) return;

    setBookingError(null);
    setBookingSuccess(null);

    const idempotencyKey = crypto.randomUUID();

    try {
      if (rescheduleTargetId) {
        // Reschedule flow
        await rescheduleMutation.mutateAsync({
          appointmentId: rescheduleTargetId,
          payload: {
            scheduled_at: selectedSlot.start_at_utc,
            reason: reason || "Rescheduled by patient",
            idempotency_key: idempotencyKey,
          },
        });
        setBookingSuccess("Consultation rescheduled successfully!");
        setRescheduleTargetId(null);
      } else {
        // New booking flow
        await bookMutation.mutateAsync({
          doctor_id: selectedDoctorId,
          scheduled_at: selectedSlot.start_at_utc,
          reason: reason || "Routine Consultation",
          notes: notes || undefined,
          idempotency_key: idempotencyKey,
        });
        setBookingSuccess("Consultation booked successfully!");
      }

      setSelectedSlot(null);
      setReason("");
      setNotes("");
      refetchSlots();
      refetchOverview();
    } catch (err: any) {
      // Check for Emergency Circuit Breaker HTTP 409
      if (err.isSafetyConflict409 && (err.code === "EMERGENCY_CIRCUIT_BREAKER_ACTIVE" || err.message?.includes("EMERGENCY"))) {
        setEmergencyActive(true);
        setEmergencyReason(err.message || "Routine OPD booking is disabled while an acute EMERGENCY triage escalation is active.");
      } else if (err.code === "DOCTOR_SLOT_UNAVAILABLE") {
        setBookingError("This slot was just claimed by another patient. Please choose an alternate slot.");
        refetchSlots();
      } else if (err.code === "PATIENT_SLOT_CONFLICT") {
        setBookingError("You already have an active appointment scheduled at this time.");
      } else {
        setBookingError(err.message || "Failed to schedule appointment.");
      }
    }
  };

  const selectedDoctor = doctors.find((d) => d.id === selectedDoctorId);

  return (
    <div className="space-y-6">
      {/* Emergency Circuit-Breaker Lockout Alert */}
      {emergencyActive && (
        <EmergencyCircuitBreaker
          isActive={true}
          escalationId={overview?.active_emergency_escalation?.id}
          reason={emergencyReason}
        />
      )}

      {/* Main Grid: Left = Filters & Slots, Right = Active Appointments & Booking Summary */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column (2 Cols): Doctor, Date & Slot Grid */}
        <div className="lg:col-span-2 space-y-5">
          <Card className="border-slate-200 shadow-sm">
            <CardHeader className="pb-3 border-b border-slate-100">
              <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
                <CardTitle className="text-base font-semibold flex items-center gap-2 text-slate-900">
                  <CalendarIcon className="h-5 w-5 text-sky-600" />
                  Live OPD Slot Discovery
                </CardTitle>
                <StatusBadge variant="scheduled" label="90-Day Horizon" />
              </div>
            </CardHeader>

            <CardContent className="pt-4 space-y-4">
              {/* Doctor and Date Selection Controls */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {/* Doctor Picker */}
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Select Attending Physician
                  </label>
                  <select
                    value={selectedDoctorId}
                    onChange={(e) => {
                      setSelectedDoctorId(e.target.value);
                      setSelectedSlot(null);
                    }}
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-800 focus:border-sky-500 focus:outline-none"
                    disabled={overviewLoading || emergencyActive}
                  >
                    {doctors.map((doc) => (
                      <option key={doc.id} value={doc.id}>
                        {doc.name} — {doc.specialization} ({doc.department_name})
                      </option>
                    ))}
                  </select>
                </div>

                {/* 90-Day Date Picker */}
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Select Consultation Date (Max 90 Days)
                  </label>
                  <input
                    type="date"
                    min={todayStr}
                    max={maxDateStr}
                    value={selectedDate}
                    onChange={(e) => {
                      setSelectedDate(e.target.value);
                      setSelectedSlot(null);
                    }}
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-800 focus:border-sky-500 focus:outline-none"
                    disabled={emergencyActive}
                  />
                </div>
              </div>

              {/* Doctor Profile Banner */}
              {selectedDoctor && (
                <div className="rounded-lg bg-sky-50/60 border border-sky-100 p-3 text-xs flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <User className="h-4 w-4 text-sky-600" />
                    <span className="font-semibold text-sky-950">{selectedDoctor.name}</span>
                    <span className="text-sky-700">• {selectedDoctor.specialization}</span>
                  </div>
                  <div className="flex items-center gap-1 text-slate-500">
                    <Building2 className="h-3.5 w-3.5" />
                    <span>{selectedDoctor.department_name}</span>
                  </div>
                </div>
              )}

              {/* Slot Availability Grid */}
              <div className="pt-2">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-semibold text-slate-700">
                    Available OPD Time Slots (20-min intervals)
                  </span>
                  {availability && (
                    <span className="text-xs text-slate-500">
                      {availability.available_count} of {availability.total_slots} slots open
                    </span>
                  )}
                </div>

                {availabilityLoading ? (
                  <div className="flex items-center justify-center py-10 bg-slate-50 rounded-lg border border-slate-100">
                    <Loader2 className="h-6 w-6 animate-spin text-sky-600 mr-2" />
                    <span className="text-xs text-slate-500">Checking slot availability in real time...</span>
                  </div>
                ) : !availability || availability.slots.length === 0 ? (
                  <div className="text-center py-8 bg-slate-50 rounded-lg border border-dashed border-slate-200">
                    <CalendarIcon className="mx-auto h-7 w-7 text-slate-400" />
                    <p className="mt-1 text-xs text-slate-600">
                      No OPD slots scheduled for Dr. {selectedDoctor?.name || "physician"} on this date.
                    </p>
                    <p className="text-[11px] text-slate-400">
                      Physicians typically hold clinic shifts Monday through Friday.
                    </p>
                  </div>
                ) : (
                  <div className="grid grid-cols-3 sm:grid-cols-4 md:grid-cols-6 gap-2">
                    {availability.slots.map((slot, index) => {
                      const isSelected = selectedSlot?.start_at_utc === slot.start_at_utc;
                      const isAvailable = slot.is_available && !emergencyActive;

                      return (
                        <button
                          key={index}
                          type="button"
                          disabled={!isAvailable}
                          onClick={() => {
                            if (isAvailable) setSelectedSlot(slot);
                          }}
                          className={`flex flex-col items-center justify-center rounded-lg border p-2 text-xs transition-all ${
                            isSelected
                              ? "border-sky-600 bg-sky-600 text-white font-bold shadow-sm ring-2 ring-sky-300"
                              : isAvailable
                              ? "border-emerald-200 bg-emerald-50/70 text-emerald-900 hover:bg-emerald-100 hover:border-emerald-300 cursor-pointer font-medium"
                              : "border-slate-200 bg-slate-100 text-slate-400 cursor-not-allowed opacity-60"
                          }`}
                        >
                          <span className="font-mono text-xs">{slot.start_local}</span>
                          <span className="text-[10px] mt-0.5">
                            {slot.unavailable_reason === "BOOKED"
                              ? "Booked"
                              : slot.unavailable_reason === "PAST"
                              ? "Passed"
                              : `${slot.duration_minutes}m`}
                          </span>
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Right Column: Booking Confirmation Form & Active Appts */}
        <div className="space-y-5">
          {/* Booking Form Card */}
          <Card className="border-slate-200 shadow-sm">
            <CardHeader className="pb-3 border-b border-slate-100">
              <CardTitle className="text-base font-semibold text-slate-900">
                {rescheduleTargetId ? "Reschedule Consultation" : "Confirm Booking"}
              </CardTitle>
            </CardHeader>
            <CardContent className="pt-4">
              {bookingSuccess && (
                <div className="mb-3 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-900 flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
                  <span>{bookingSuccess}</span>
                </div>
              )}

              {bookingError && (
                <div className="mb-3 rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-900 flex items-center gap-2">
                  <AlertTriangle className="h-4 w-4 text-rose-600 shrink-0" />
                  <span>{bookingError}</span>
                </div>
              )}

              {emergencyActive ? (
                <div className="rounded-lg bg-rose-50 border border-rose-200 p-4 text-center space-y-3">
                  <ShieldAlert className="mx-auto h-8 w-8 text-rose-600 animate-pulse" />
                  <div className="text-xs font-bold text-rose-900">
                    ROUTINE OPD BOOKING DISABLED
                  </div>
                  <p className="text-xs text-rose-700">
                    Because acute emergency status is active on your profile, routine clinic visits are locked. Please proceed to Casualty or call 108.
                  </p>
                  <a href="tel:108">
                    <Button variant="danger" size="sm" className="w-full">
                      <Phone className="h-4 w-4 mr-1.5" />
                      Call 108 (Ambulance)
                    </Button>
                  </a>
                </div>
              ) : selectedSlot ? (
                <form onSubmit={handleBookingSubmit} className="space-y-3">
                  {/* Selected Slot Summary */}
                  <div className="rounded-lg bg-sky-50 border border-sky-100 p-3 text-xs text-sky-950 space-y-1">
                    <div className="font-semibold text-sm">{selectedDoctor?.name}</div>
                    <div className="text-sky-800">
                      Date: <span className="font-semibold">{selectedDate}</span>
                    </div>
                    <div className="text-sky-800">
                      Time: <span className="font-semibold">{selectedSlot.start_local} - {selectedSlot.end_local}</span> ({selectedSlot.duration_minutes} min)
                    </div>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Reason for Consultation *
                    </label>
                    <input
                      type="text"
                      required
                      value={reason}
                      onChange={(e) => setReason(e.target.value)}
                      placeholder="e.g. Chronic headache, persistent cough"
                      className="w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm focus:border-sky-500 focus:outline-none"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Clinical Notes for Doctor (Optional)
                    </label>
                    <textarea
                      rows={2}
                      value={notes}
                      onChange={(e) => setNotes(e.target.value)}
                      placeholder="e.g. Fever started 3 days ago, currently on paracetamol"
                      className="w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm focus:border-sky-500 focus:outline-none"
                    />
                  </div>

                  <div className="pt-2">
                    <Button
                      type="submit"
                      disabled={bookMutation.isPending || rescheduleMutation.isPending}
                      isLoading={bookMutation.isPending || rescheduleMutation.isPending}
                      className="w-full bg-sky-600 hover:bg-sky-700 text-white font-semibold"
                    >
                      {rescheduleTargetId ? "Confirm Reschedule" : "Confirm OPD Booking"}
                    </Button>

                    {rescheduleTargetId && (
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        onClick={() => setRescheduleTargetId(null)}
                        className="w-full mt-1.5 text-xs text-slate-500"
                      >
                        Cancel Reschedule
                      </Button>
                    )}
                  </div>
                </form>
              ) : (
                <div className="text-center py-8 text-slate-400">
                  <Clock className="mx-auto h-8 w-8 text-slate-300 mb-2" />
                  <p className="text-xs text-slate-500">
                    Click an available green time slot on the left to schedule your visit.
                  </p>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
