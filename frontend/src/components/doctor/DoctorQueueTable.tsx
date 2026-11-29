"use client";

import React, { useState, useMemo } from "react";
import Link from "next/link";
import {
  Users,
  Search,
  AlertTriangle,
  Activity,
  Bed,
  Stethoscope,
  ChevronRight,
  ShieldCheck,
  ShieldAlert,
  Clock,
  Filter,
} from "lucide-react";
import { RiskBandBadge } from "@/components/clinical/RiskBandBadge";
import { StatusBadge } from "@/components/clinical/StatusBadge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import type { DoctorQueuePatient } from "@/types/doctor";
import { sortDoctorQueuePatients, isEmergencyCasualtyPatient } from "@/lib/doctor-safety";

interface DoctorQueueTableProps {
  patients: DoctorQueuePatient[];
  isLoading?: boolean;
}

export function DoctorQueueTable({ patients, isLoading = false }: DoctorQueueTableProps) {
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("ALL");
  const [acuityFilter, setAcuityFilter] = useState<string>("ALL");

  // Summary Metrics
  const metrics = useMemo(() => {
    const total = patients.length;
    const highAcuity = patients.filter(
      (p) => p.risk_band === "HIGH" || p.risk_band === "EMERGENCY" || (p.news2_score && p.news2_score >= 7)
    ).length;
    const admitted = patients.filter((p) => p.status?.toLowerCase() === "admitted").length;
    const opd = total - admitted;
    return { total, highAcuity, admitted, opd };
  }, [patients]);

  // Filtered & Acuity-Sorted Patients List (NEWS2 Acuity Descending + Emergency Casualty Pinned)
  const filteredPatients = useMemo(() => {
    const matched = patients.filter((patient) => {
      // Search matching
      const query = searchQuery.trim().toLowerCase();
      const matchesSearch =
        !query ||
        patient.full_name.toLowerCase().includes(query) ||
        patient.patient_id.toLowerCase().includes(query) ||
        patient.blood_group.toLowerCase().includes(query);

      // Status filter matching
      let matchesStatus = true;
      if (statusFilter === "OPD") {
        matchesStatus = patient.status?.toLowerCase() !== "admitted";
      } else if (statusFilter === "ADMITTED") {
        matchesStatus = patient.status?.toLowerCase() === "admitted";
      } else if (statusFilter === "EMERGENCY") {
        matchesStatus =
          patient.risk_band === "EMERGENCY" ||
          patient.risk_band === "HIGH" ||
          (patient.news2_score !== undefined && patient.news2_score >= 7);
      }

      // Acuity filter matching
      let matchesAcuity = true;
      if (acuityFilter === "HIGH") {
        matchesAcuity =
          patient.risk_band === "HIGH" ||
          patient.risk_band === "EMERGENCY" ||
          (patient.news2_score !== undefined && patient.news2_score >= 7);
      } else if (acuityFilter === "MEDIUM") {
        matchesAcuity =
          patient.risk_band === "MEDIUM" ||
          patient.risk_band === "LOW_MEDIUM" ||
          (patient.news2_score !== undefined && patient.news2_score >= 3 && patient.news2_score < 7);
      } else if (acuityFilter === "LOW") {
        matchesAcuity =
          patient.risk_band === "LOW" ||
          (patient.news2_score !== undefined && patient.news2_score < 3) ||
          !patient.risk_band;
      }

      return matchesSearch && matchesStatus && matchesAcuity;
    });

    return sortDoctorQueuePatients(matched);
  }, [patients, searchQuery, statusFilter, acuityFilter]);

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-24 rounded-xl border border-slate-200 bg-slate-50 animate-pulse" />
          ))}
        </div>
        <div className="h-96 rounded-xl border border-slate-200 bg-slate-50 animate-pulse" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* 1. Clinical KPI Metric Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs transition-shadow hover:shadow-sm">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Assigned Patients
              </p>
              <p className="mt-1 text-2xl font-bold text-slate-900">{metrics.total}</p>
            </div>
            <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-sky-50 text-sky-600">
              <Users className="h-5 w-5" />
            </div>
          </div>
          <p className="mt-2 text-xs text-slate-500">Active roster care scope</p>
        </div>

        <div className="rounded-xl border border-rose-200 bg-rose-50/50 p-5 shadow-xs transition-shadow hover:shadow-sm">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-rose-700">
                High Acuity / Critical
              </p>
              <p className="mt-1 text-2xl font-bold text-rose-900">{metrics.highAcuity}</p>
            </div>
            <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-rose-100 text-rose-700">
              <AlertTriangle className="h-5 w-5 animate-pulse" />
            </div>
          </div>
          <p className="mt-2 text-xs text-rose-600 font-medium">NEWS2 ≥ 7 or Critical Escalation</p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs transition-shadow hover:shadow-sm">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Inpatient / Admitted
              </p>
              <p className="mt-1 text-2xl font-bold text-slate-900">{metrics.admitted}</p>
            </div>
            <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600">
              <Bed className="h-5 w-5" />
            </div>
          </div>
          <p className="mt-2 text-xs text-slate-500">Ward & ICU beds under care</p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs transition-shadow hover:shadow-sm">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Outpatient Today
              </p>
              <p className="mt-1 text-2xl font-bold text-slate-900">{metrics.opd}</p>
            </div>
            <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-emerald-50 text-emerald-600">
              <Stethoscope className="h-5 w-5" />
            </div>
          </div>
          <p className="mt-2 text-xs text-slate-500">OPD consultations scheduled</p>
        </div>
      </div>

      {/* 2. Search & Filters Bar */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
        <div className="relative flex-1 max-w-md">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <Input
            type="text"
            placeholder="Search patient by name, ID, or blood group..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-9 h-9 text-sm"
          />
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {/* Status Filter Chips */}
          <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5 text-xs">
            {["ALL", "OPD", "ADMITTED", "EMERGENCY"].map((status) => (
              <button
                key={status}
                type="button"
                onClick={() => setStatusFilter(status)}
                className={`rounded-md px-2.5 py-1 font-medium transition-colors ${
                  statusFilter === status
                    ? "bg-white text-slate-900 shadow-xs"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                {status === "ALL" ? "All Types" : status}
              </button>
            ))}
          </div>

          {/* Acuity Filter Chips */}
          <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5 text-xs">
            {["ALL", "HIGH", "MEDIUM", "LOW"].map((acuity) => (
              <button
                key={acuity}
                type="button"
                onClick={() => setAcuityFilter(acuity)}
                className={`rounded-md px-2.5 py-1 font-medium transition-colors ${
                  acuityFilter === acuity
                    ? "bg-white text-slate-900 shadow-xs"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                {acuity === "ALL" ? "All Acuity" : `${acuity}`}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* 3. Patient Table */}
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm text-slate-600">
            <thead className="border-b border-slate-200 bg-slate-50/80 text-xs font-semibold uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-5 py-3.5">Patient Details</th>
                <th className="px-4 py-3.5">Demographics</th>
                <th className="px-4 py-3.5">Care Scope</th>
                <th className="px-4 py-3.5">Triage Acuity</th>
                <th className="px-4 py-3.5">Pending Orders</th>
                <th className="px-5 py-3.5 text-right">Workbench</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filteredPatients.length === 0 ? (
                <tr>
                  <td colSpan={6} className="py-12 text-center">
                    <Users className="mx-auto h-8 w-8 text-slate-300" />
                    <p className="mt-2 text-sm font-medium text-slate-700">No patients found</p>
                    <p className="mt-1 text-xs text-slate-400">
                      Try adjusting your search query or filter settings.
                    </p>
                  </td>
                </tr>
              ) : (
                filteredPatients.map((patient) => {
                  const isEmergency = isEmergencyCasualtyPatient(patient);
                  const isHighAcuity =
                    isEmergency ||
                    patient.risk_band === "HIGH" ||
                    (patient.news2_score !== undefined && patient.news2_score >= 7);

                  return (
                    <tr
                      key={patient.patient_id}
                      className={`transition-colors hover:bg-slate-50/70 ${
                        isEmergency
                          ? "bg-rose-50/60 border-l-4 border-l-rose-600"
                          : isHighAcuity
                          ? "bg-rose-50/30"
                          : ""
                      }`}
                    >
                      <td className="px-5 py-4">
                        <div className="flex items-center space-x-3">
                          <div
                            className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full font-semibold text-xs ${
                              isEmergency
                                ? "bg-rose-600 text-white animate-pulse"
                                : "bg-sky-100 text-sky-800"
                            }`}
                          >
                            {patient.full_name
                              .split(" ")
                              .map((n) => n[0])
                              .join("")
                              .slice(0, 2)
                              .toUpperCase()}
                          </div>
                          <div>
                            <div className="flex items-center gap-2">
                              <span className="font-semibold text-slate-900">{patient.full_name}</span>
                              {isEmergency && (
                                <span className="inline-flex items-center gap-1 rounded bg-rose-600 px-1.5 py-0.5 text-[10px] font-bold text-white uppercase tracking-wider animate-pulse">
                                  <AlertTriangle className="h-2.5 w-2.5" />
                                  Casualty
                                </span>
                              )}
                            </div>
                            <div className="font-mono text-xs text-slate-400">
                              ID: {patient.patient_id.slice(0, 8)}...
                            </div>
                          </div>
                        </div>
                      </td>

                      <td className="px-4 py-4">
                        <div className="text-xs text-slate-700">
                          <span className="font-medium">{patient.age}y</span> • {patient.gender}
                        </div>
                        <div className="text-[11px] font-semibold text-slate-500">
                          Blood: <span className="text-slate-800">{patient.blood_group}</span>
                        </div>
                      </td>

                      <td className="px-4 py-4">
                        {patient.in_care_scope ? (
                          <span className="inline-flex items-center gap-1 rounded-md bg-emerald-50 px-2 py-1 text-xs font-medium text-emerald-700 border border-emerald-200">
                            <ShieldCheck className="h-3.5 w-3.5 text-emerald-600" />
                            Assigned Roster
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 rounded-md bg-amber-50 px-2 py-1 text-xs font-medium text-amber-800 border border-amber-200">
                            <ShieldAlert className="h-3.5 w-3.5 text-amber-600" />
                            Break-Glass Req
                          </span>
                        )}
                      </td>

                      <td className="px-4 py-4">
                        <RiskBandBadge
                          band={patient.risk_band || "LOW"}
                          score={patient.news2_score}
                          showScore={patient.news2_score !== undefined}
                        />
                      </td>

                      <td className="px-4 py-4">
                        {patient.pending_orders_count && patient.pending_orders_count > 0 ? (
                          <span className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-semibold text-indigo-700 border border-indigo-200">
                            <Clock className="h-3 w-3" />
                            {patient.pending_orders_count} pending
                          </span>
                        ) : (
                          <span className="text-xs text-slate-400">0 pending</span>
                        )}
                      </td>

                      <td className="px-5 py-4 text-right">
                        <Link href={`/doctor/patients/${patient.patient_id}`}>
                          <Button size="sm" variant="primary" className="gap-1.5 h-8 text-xs font-medium">
                            <span>Open Chart</span>
                            <ChevronRight className="h-3.5 w-3.5" />
                          </Button>
                        </Link>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
