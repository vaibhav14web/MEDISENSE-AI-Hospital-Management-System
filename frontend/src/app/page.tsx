"use client";

import React, { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/hooks/useAuth";
import { ClinicalRole } from "@/types/auth";
import { Activity, Loader2 } from "lucide-react";

export default function RootPage() {
  const router = useRouter();
  const { user, role, isAuthenticated, isLoading } = useAuth();

  useEffect(() => {
    if (!isLoading) {
      if (!isAuthenticated || !role) {
        router.replace("/login");
      } else {
        const portalMap: Record<ClinicalRole, string> = {
          PATIENT: "/patient",
          DOCTOR: "/doctor",
          NURSE: "/nurse",
          ADMIN: "/admin",
        };
        router.replace(portalMap[role] || "/login");
      }
    }
  }, [isLoading, isAuthenticated, role, router]);

  return (
    <div className="flex min-h-[70vh] flex-col items-center justify-center p-6 text-center">
      <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-sky-600 text-white shadow-md">
        <Activity className="h-9 w-9" />
      </div>
      <h1 className="mt-4 text-2xl font-bold tracking-tight text-slate-900">
        MediSense (AI-HMS)
      </h1>
      <p className="mt-1 text-sm text-slate-500">
        Routing to your portal...
      </p>
      <div className="mt-6 flex items-center space-x-2 text-sky-600 text-sm font-medium">
        <Loader2 className="h-5 w-5 animate-spin" />
        <span>Verifying clinical authorization...</span>
      </div>
    </div>
  );
}
