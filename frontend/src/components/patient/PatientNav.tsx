"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { LayoutDashboard, MessageSquare, Calendar, FileText, AlertTriangle } from "lucide-react";
import { cn } from "@/lib/utils";

interface PatientNavProps {
  hasActiveEmergency?: boolean;
}

export function PatientNav({ hasActiveEmergency }: PatientNavProps) {
  const pathname = usePathname();

  const navItems = [
    {
      name: "Overview",
      href: "/patient",
      icon: LayoutDashboard,
      exact: true,
    },
    {
      name: "AI Triage",
      href: "/patient/triage",
      icon: MessageSquare,
      exact: false,
    },
    {
      name: "Appointments",
      href: "/patient/appointments",
      icon: Calendar,
      exact: false,
    },
    {
      name: "Medical Records",
      href: "/patient/records",
      icon: FileText,
      exact: false,
    },
  ];

  return (
    <div className="border-b border-slate-200 bg-white/95 backdrop-blur sticky top-14 z-20">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-12">
          <nav className="flex space-x-1 sm:space-x-4 overflow-x-auto py-1 scrollbar-none">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = item.exact
                ? pathname === item.href
                : pathname === item.href || pathname?.startsWith(`${item.href}/`);

              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={cn(
                    "flex items-center px-3 py-1.5 rounded-md text-xs sm:text-sm font-medium transition-colors whitespace-nowrap",
                    isActive
                      ? "bg-violet-50 text-violet-700 font-semibold"
                      : "text-slate-600 hover:text-slate-900 hover:bg-slate-100"
                  )}
                >
                  <Icon className={cn("h-4 w-4 mr-1.5", isActive ? "text-violet-600" : "text-slate-400")} />
                  {item.name}
                </Link>
              );
            })}
          </nav>

          {hasActiveEmergency && (
            <div className="flex items-center space-x-1.5 px-2.5 py-1 rounded-full bg-rose-100 border border-rose-300 text-rose-800 text-xs font-semibold animate-pulse">
              <AlertTriangle className="h-3.5 w-3.5 text-rose-600" />
              <span>CASUALTY ALERT ACTIVE</span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
