"use client";

import React, { Suspense } from "react";
import { SlotDiscoveryBooking } from "@/components/patient/appointments/SlotDiscoveryBooking";
import { Loader2 } from "lucide-react";

export default function PatientAppointmentsPage() {
  return (
    <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8 space-y-6">
      <div className="border-b border-slate-200 pb-4">
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          Appointments
        </h1>
        <p className="text-sm text-slate-500 mt-1">
          Check doctor availability, book OPD consultation slots, or manage existing visits.
        </p>
      </div>

      <Suspense
        fallback={
          <div className="flex items-center justify-center py-16">
            <Loader2 className="h-8 w-8 animate-spin text-sky-600" />
          </div>
        }
      >
        <SlotDiscoveryBooking />
      </Suspense>
    </div>
  );
}
