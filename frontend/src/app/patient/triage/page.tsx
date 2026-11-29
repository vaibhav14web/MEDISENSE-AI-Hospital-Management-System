"use client";

import React from "react";
import { TriageChatWindow } from "@/components/patient/triage/TriageChatWindow";

export default function PatientTriagePage() {
  return (
    <div className="mx-auto max-w-5xl px-4 py-6 sm:px-6 lg:px-8 space-y-4">
      <div className="border-b border-slate-200 pb-4">
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          Symptom Assistant
        </h1>
        <p className="text-sm text-slate-500 mt-1">
          Describe your symptoms in English or Hinglish for care guidance and urgency recommendations.
        </p>
      </div>

      <TriageChatWindow />
    </div>
  );
}
