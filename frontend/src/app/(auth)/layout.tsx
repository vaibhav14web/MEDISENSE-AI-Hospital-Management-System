import React from "react";
import { Activity, ShieldCheck, Stethoscope, Lock, HeartPulse } from "lucide-react";

export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-[calc(100vh-4rem)] bg-slate-50">
      {/* Left Column: Clinical Credentials & Architecture Highlights */}
      <div className="hidden lg:flex lg:w-1/2 flex-col justify-between bg-gradient-to-br from-slate-900 via-sky-950 to-slate-900 p-12 text-white">
        <div>
          <div className="flex items-center space-x-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-sky-500 text-white shadow-lg shadow-sky-500/30">
              <Activity className="h-7 w-7" />
            </div>
            <div>
              <h1 className="text-2xl font-bold tracking-tight">MediSense</h1>
              <p className="text-xs font-semibold text-sky-400 tracking-wider uppercase">
                AI Hospital Management System
              </p>
            </div>
          </div>

          <div className="mt-12 space-y-6">
            <h2 className="text-3xl font-extrabold leading-tight">
              Intelligent Hospital Care, Built for Clinical Safety
            </h2>
            <p className="text-slate-300 text-sm leading-relaxed max-w-md">
              MediSense brings together smart symptom guidance, verified medication safety checks,
              real-time appointment scheduling, and unified clinician workbenches.
            </p>
          </div>

          <div className="mt-10 space-y-4">
            <div className="flex items-start space-x-3 rounded-xl bg-white/5 p-4 border border-white/10 backdrop-blur-xs">
              <ShieldCheck className="h-5 w-5 text-sky-400 mt-0.5 flex-shrink-0" />
              <div>
                <h4 className="text-sm font-semibold text-white">Medication Safety Verification</h4>
                <p className="text-xs text-slate-300">
                  Real-time allergy screening, drug interaction alerts, safe dosing checks, and doctor sign-off.
                </p>
              </div>
            </div>

            <div className="flex items-start space-x-3 rounded-xl bg-white/5 p-4 border border-white/10 backdrop-blur-xs">
              <HeartPulse className="h-5 w-5 text-emerald-400 mt-0.5 flex-shrink-0" />
              <div>
                <h4 className="text-sm font-semibold text-white">Smart Acuity &amp; Emergency Triage</h4>
                <p className="text-xs text-slate-300">
                  Standardized vital-sign monitoring with immediate priority escalation for urgent symptoms.
                </p>
              </div>
            </div>

            <div className="flex items-start space-x-3 rounded-xl bg-white/5 p-4 border border-white/10 backdrop-blur-xs">
              <Lock className="h-5 w-5 text-violet-400 mt-0.5 flex-shrink-0" />
              <div>
                <h4 className="text-sm font-semibold text-white">Clear, Patient-First Guidance</h4>
                <p className="text-xs text-slate-300">
                  Patients receive easy-to-understand care steps and urgency guidance, always reviewed by doctors.
                </p>
              </div>
            </div>
          </div>
        </div>

        <div className="border-t border-white/10 pt-6 text-xs text-slate-400 flex items-center justify-between">
          <span>Compliant with Indian IDSP & Clinical Governance</span>
          <span>FastAPI + Next.js 15</span>
        </div>
      </div>

      {/* Right Column: Form Container */}
      <div className="flex w-full lg:w-1/2 items-center justify-center p-6 sm:p-12">
        <div className="w-full max-w-md">{children}</div>
      </div>
    </div>
  );
}
