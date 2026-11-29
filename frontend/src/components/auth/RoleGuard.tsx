"use client";

import React, { useEffect } from "react";
import { useRouter, usePathname } from "next/navigation";
import { useAuth } from "@/hooks/useAuth";
import { ClinicalRole } from "@/types/auth";
import { ShieldAlert, Loader2 } from "lucide-react";

interface RoleGuardProps {
  children: React.ReactNode;
  allowedRoles: ClinicalRole[];
  fallbackUrl?: string;
}

export function RoleGuard({ children, allowedRoles, fallbackUrl }: RoleGuardProps) {
  const { user, role, isAuthenticated, isLoading } = useAuth();
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (!isLoading) {
      if (!isAuthenticated) {
        const returnUrl = encodeURIComponent(pathname);
        router.replace(`/login?returnUrl=${returnUrl}`);
      } else if (role && !allowedRoles.includes(role)) {
        if (fallbackUrl) {
          router.replace(fallbackUrl);
        } else {
          // Default redirect to their own role portal
          const portalMap: Record<ClinicalRole, string> = {
            PATIENT: "/patient",
            DOCTOR: "/doctor",
            NURSE: "/nurse",
            ADMIN: "/admin",
          };
          router.replace(`${portalMap[role]}?notice=CROSS_ROLE_ACCESS_DENIED`);
        }
      }
    }
  }, [isLoading, isAuthenticated, role, allowedRoles, fallbackUrl, pathname, router]);

  if (isLoading) {
    return (
      <div className="flex min-h-[60vh] flex-col items-center justify-center space-y-4">
        <Loader2 className="h-8 w-8 animate-spin text-sky-600" />
        <p className="text-sm font-medium text-slate-500">Verifying clinical credentials...</p>
      </div>
    );
  }

  if (!isAuthenticated) {
    return null; // Will redirect via useEffect
  }

  if (role && !allowedRoles.includes(role)) {
    return (
      <div className="mx-auto my-12 max-w-lg rounded-xl border border-rose-200 bg-rose-50 p-6 text-center shadow-sm">
        <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-rose-100 text-rose-600">
          <ShieldAlert className="h-6 w-6" />
        </div>
        <h2 className="text-lg font-semibold text-rose-900">Access Restricted</h2>
        <p className="mt-2 text-sm text-rose-700">
          Your active clinical role (<strong className="font-mono">{role}</strong>) does not have
          authorization to access this enclave ({pathname}).
        </p>
        <div className="mt-6">
          <button
            onClick={() => {
              const portal = `/${role.toLowerCase()}`;
              router.push(portal);
            }}
            className="rounded-lg bg-rose-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-rose-700"
          >
            Return to My Portal
          </button>
        </div>
      </div>
    );
  }

  return <>{children}</>;
}
