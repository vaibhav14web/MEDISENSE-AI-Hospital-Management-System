"use client";

import React, { useState } from "react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { StatusBadge } from "@/components/clinical/StatusBadge";
import { useCloudConsent } from "@/hooks/usePatient";
import {
  ShieldCheck,
  Cloud,
  Cpu,
  Lock,
  CheckCircle2,
  XCircle,
  AlertCircle,
  Sparkles,
} from "lucide-react";

export function CloudConsentCard() {
  const { consentQuery, grantMutation, revokeMutation } = useCloudConsent("gemini");
  const consent = consentQuery.data;
  const isGranted = consent?.is_active && consent?.status === "GRANTED";

  const [confirmingGrant, setConfirmingGrant] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  const handleGrant = async () => {
    setActionError(null);
    try {
      await grantMutation.mutateAsync({
        provider: "gemini",
        purpose: "ALL_PURPOSES",
        consent_policy_version: "v1.0-comprehensive",
        explicit_consent_given: true,
      });
      setConfirmingGrant(false);
    } catch (err: any) {
      setActionError(err.message || "Failed to grant cloud consent");
    }
  };

  const handleRevoke = async () => {
    setActionError(null);
    try {
      await revokeMutation.mutateAsync({ provider: "gemini" });
    } catch (err: any) {
      setActionError(err.message || "Failed to revoke cloud consent");
    }
  };

  return (
    <Card className="border-slate-200 shadow-sm">
      <CardHeader className="pb-3 border-b border-slate-100">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <CardTitle className="text-base font-semibold flex items-center gap-2 text-slate-900">
            <Lock className="h-5 w-5 text-indigo-600" />
            AI Cloud Inference & Data Egress Governance
          </CardTitle>
          <StatusBadge
            variant={isGranted ? "confirmed" : "ood-guard"}
            label={isGranted ? "Cloud AI Enabled" : "Hospital Private AI (Default)"}
          />
        </div>
      </CardHeader>

      <CardContent className="pt-4 space-y-4">
        {actionError && (
          <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-900 flex items-center gap-2">
            <AlertCircle className="h-4 w-4 text-rose-600 shrink-0" />
            <span>{actionError}</span>
          </div>
        )}

        {/* Informational comparison cards */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {/* Local Default */}
          <div className="rounded-xl border border-emerald-200 bg-emerald-50/60 p-4">
            <div className="flex items-center gap-2 text-emerald-900 font-semibold text-sm">
              <Cpu className="h-5 w-5 text-emerald-700" />
              <span>Default On-Premise AI (Ollama)</span>
            </div>
            <p className="mt-1.5 text-xs text-emerald-800 leading-relaxed">
              Your health records and symptom chats stay strictly inside the hospital&apos;s private servers. No external data sharing occurs. No consent required.
            </p>
            <div className="mt-3 flex items-center gap-1.5 text-[11px] font-bold text-emerald-700">
              <CheckCircle2 className="h-3.5 w-3.5" />
              <span>Always Active & Free</span>
            </div>
          </div>

          {/* Cloud Optional */}
          <div className="rounded-xl border border-sky-200 bg-sky-50/60 p-4">
            <div className="flex items-center gap-2 text-sky-900 font-semibold text-sm">
              <Cloud className="h-5 w-5 text-sky-700" />
              <span>Cloud AI Co-Pilot (Google Gemini)</span>
            </div>
            <p className="mt-1.5 text-xs text-sky-800 leading-relaxed">
              Optional high-capacity reasoning model. Requires explicit, informed consent under the Indian Digital Personal Data Protection (DPDP) Act.
            </p>
            <div className="mt-3 flex items-center justify-between text-[11px]">
              <span className="font-semibold text-sky-900">
                Status: {consent?.status || "NOT_CONFIGURED"}
              </span>
              {consent?.granted_at && (
                <span className="text-slate-500">
                  Granted: {new Date(consent.granted_at).toLocaleDateString("en-IN")}
                </span>
              )}
            </div>
          </div>
        </div>

        {/* Consent Action Bar */}
        <div className="pt-2 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 border-t border-slate-100">
          <div className="text-xs text-slate-500">
            {isGranted ? (
              <span className="text-emerald-700 font-medium flex items-center gap-1">
                <ShieldCheck className="h-4 w-4" />
                Consent active under comprehensive policy (v1.0-comprehensive). You may revoke anytime.
              </span>
            ) : (
              <span>Your records are processed strictly on on-premise hardware by default.</span>
            )}
          </div>

          <div>
            {isGranted ? (
              <Button
                variant="danger"
                size="sm"
                onClick={handleRevoke}
                isLoading={revokeMutation.isPending}
                className="text-xs font-semibold"
              >
                Revoke Cloud Consent
              </Button>
            ) : confirmingGrant ? (
              <div className="flex items-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setConfirmingGrant(false)}
                  className="text-xs"
                >
                  Cancel
                </Button>
                <Button
                  size="sm"
                  onClick={handleGrant}
                  isLoading={grantMutation.isPending}
                  className="bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold"
                >
                  I Authorize Cloud Processing
                </Button>
              </div>
            ) : (
              <Button
                size="sm"
                variant="outline"
                onClick={() => setConfirmingGrant(true)}
                className="border-indigo-300 text-indigo-700 hover:bg-indigo-50 text-xs font-semibold"
              >
                <Sparkles className="h-3.5 w-3.5 mr-1.5 text-indigo-600" />
                Opt In to Cloud Gemini (v1.0-comprehensive)
              </Button>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
