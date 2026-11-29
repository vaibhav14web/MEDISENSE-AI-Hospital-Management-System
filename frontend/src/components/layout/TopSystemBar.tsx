"use client";

import React from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/hooks/useAuth";
import { Activity, LogOut, ShieldCheck, Stethoscope, User, HeartPulse, Shield } from "lucide-react";
import { ClinicalRole } from "@/types/auth";

export function TopSystemBar() {
  const { user, role, logout } = useAuth();
  const router = useRouter();

  const handleLogout = async () => {
    await logout();
    router.push("/login");
  };

  const getRoleBadge = (r: ClinicalRole) => {
    switch (r) {
      case "DOCTOR":
        return {
          icon: <Stethoscope className="h-3.5 w-3.5" />,
          label: "Doctor Portal",
          className: "bg-sky-100 text-sky-800 border-sky-300",
        };
      case "NURSE":
        return {
          icon: <HeartPulse className="h-3.5 w-3.5" />,
          label: "Nurse Station",
          className: "bg-emerald-100 text-emerald-800 border-emerald-300",
        };
      case "PATIENT":
        return {
          icon: <User className="h-3.5 w-3.5" />,
          label: "Patient Portal",
          className: "bg-violet-100 text-violet-800 border-violet-300",
        };
      case "ADMIN":
        return {
          icon: <Shield className="h-3.5 w-3.5" />,
          label: "Hospital Admin",
          className: "bg-slate-200 text-slate-800 border-slate-400",
        };
      default:
        return {
          icon: <ShieldCheck className="h-3.5 w-3.5" />,
          label: r,
          className: "bg-slate-100 text-slate-700 border-slate-300",
        };
    }
  };

  return (
    <header className="sticky top-0 z-40 w-full border-b border-slate-200 bg-white/95 backdrop-blur-sm shadow-xs">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        {/* Left: Hospital Brand */}
        <div className="flex items-center space-x-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-sky-600 text-white shadow-xs">
            <Activity className="h-6 w-6" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <span className="text-lg font-bold tracking-tight text-slate-900">
                MediSense
              </span>
              <span className="rounded bg-sky-100 px-1.5 py-0.5 text-[10px] font-bold text-sky-700">
                AI-HMS
              </span>
            </div>
            <p className="text-[11px] font-medium text-slate-500">
              Hospital Management System
            </p>
          </div>
        </div>

        {/* Right: User Profile + Logout */}
        <div className="flex items-center space-x-4">
          {user && role ? (
            <div className="flex items-center space-x-3">
              {/* Role Badge */}
              {(() => {
                const badge = getRoleBadge(role);
                return (
                  <span
                    className={`hidden sm:inline-flex items-center space-x-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${badge.className}`}
                  >
                    {badge.icon}
                    <span>{badge.label}</span>
                  </span>
                );
              })()}

              {/* User Identity */}
              <div className="text-right">
                <p className="text-sm font-semibold text-slate-900">
                  {user.first_name} {user.last_name || ""}
                </p>
                <p className="text-xs text-slate-500 truncate max-w-[160px] font-mono">
                  {user.email}
                </p>
              </div>

              {/* Logout Button */}
              <button
                onClick={handleLogout}
                aria-label="Log out"
                title="Log out of clinical session"
                className="flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 text-slate-600 transition hover:bg-rose-50 hover:border-rose-200 hover:text-rose-600 focus:outline-none focus:ring-2 focus:ring-rose-500/20"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </div>
          ) : (
            <button
              onClick={() => router.push("/login")}
              className="rounded-lg bg-sky-600 px-4 py-2 text-xs font-semibold text-white hover:bg-sky-700 transition"
            >
              Sign In
            </button>
          )}
        </div>
      </div>
    </header>
  );
}
