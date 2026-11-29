"use client";

import React, { useState, Suspense } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useAuth } from "@/hooks/useAuth";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from "@/components/ui/card";
import { Stethoscope, HeartPulse, User, Shield, AlertCircle, ArrowRight } from "lucide-react";
import { ClinicalRole } from "@/types/auth";

const DEMO_ACCOUNTS = [
  {
    role: "PATIENT" as ClinicalRole,
    title: "Patient Demo",
    email: "patient@aihms.in",
    password: "Patient@123",
    icon: <User className="h-4 w-4" />,
    color: "border-violet-200 bg-violet-50 text-violet-800 hover:bg-violet-100",
    redirect: "/patient",
  },
  {
    role: "DOCTOR" as ClinicalRole,
    title: "Doctor Demo",
    email: "doctor@aihms.in",
    password: "Doctor@123",
    icon: <Stethoscope className="h-4 w-4" />,
    color: "border-sky-200 bg-sky-50 text-sky-800 hover:bg-sky-100",
    redirect: "/doctor",
  },
  {
    role: "NURSE" as ClinicalRole,
    title: "Nurse Demo",
    email: "nurse@aihms.in",
    password: "Nurse@123",
    icon: <HeartPulse className="h-4 w-4" />,
    color: "border-emerald-200 bg-emerald-50 text-emerald-800 hover:bg-emerald-100",
    redirect: "/nurse",
  },
  {
    role: "ADMIN" as ClinicalRole,
    title: "Admin Demo",
    email: "admin@aihms.in",
    password: "Admin@123",
    icon: <Shield className="h-4 w-4" />,
    color: "border-slate-300 bg-slate-100 text-slate-800 hover:bg-slate-200",
    redirect: "/admin",
  },
];

function LoginForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const returnUrl = searchParams.get("returnUrl");
  const errorParam = searchParams.get("error");

  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState(
    errorParam === "SESSION_EXPIRED" ? "Your session has expired. Please sign in again." : ""
  );

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email || !password) {
      setErrorMessage("Please enter both email and password.");
      return;
    }

    setIsLoading(true);
    setErrorMessage("");

    try {
      const response = await login({ email, password });
      const targetRole = response.user.role;
      if (returnUrl) {
        router.push(returnUrl);
      } else {
        const portalMap: Record<ClinicalRole, string> = {
          PATIENT: "/patient",
          DOCTOR: "/doctor",
          NURSE: "/nurse",
          ADMIN: "/admin",
        };
        router.push(portalMap[targetRole] || "/");
      }
    } catch (err: any) {
      setErrorMessage(err?.message || "Invalid clinical credentials. Please try again.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleQuickAutofill = async (demo: (typeof DEMO_ACCOUNTS)[0]) => {
    setEmail(demo.email);
    setPassword(demo.password);
    setErrorMessage("");
    setIsLoading(true);

    try {
      await login({ email: demo.email, password: demo.password });
      router.push(demo.redirect);
    } catch (err: any) {
      setErrorMessage(err?.message || `Failed to authenticate as ${demo.role}.`);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <Card className="w-full border-slate-200 bg-white shadow-lg">
      <CardHeader>
        <CardTitle>Sign in to Clinical Portal</CardTitle>
        <CardDescription>
          Enter your institutional credentials or use a 1-click demo role below.
        </CardDescription>
      </CardHeader>

      <CardContent>
        {/* 1-Click Demo Quick Autofill Section */}
        <div className="mb-6 space-y-2">
          <p className="text-xs font-bold uppercase tracking-wider text-slate-500">
            1-Click Demo Access
          </p>
          <div className="grid grid-cols-2 gap-2">
            {DEMO_ACCOUNTS.map((demo) => (
              <button
                key={demo.role}
                type="button"
                disabled={isLoading}
                onClick={() => handleQuickAutofill(demo)}
                className={`flex items-center justify-between rounded-lg border p-2.5 text-xs font-semibold transition ${demo.color} disabled:opacity-50`}
              >
                <div className="flex items-center space-x-2">
                  {demo.icon}
                  <span>{demo.title}</span>
                </div>
                <ArrowRight className="h-3 w-3 opacity-60" />
              </button>
            ))}
          </div>
        </div>

        <div className="relative my-4">
          <div className="absolute inset-0 flex items-center">
            <span className="w-full border-t border-slate-200" />
          </div>
          <div className="relative flex justify-center text-xs uppercase">
            <span className="bg-white px-2 text-slate-400 font-semibold">
              Or sign in with email
            </span>
          </div>
        </div>

        {errorMessage && (
          <div className="mb-4 flex items-center space-x-2 rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-700">
            <AlertCircle className="h-4 w-4 flex-shrink-0 text-rose-500" />
            <span>{errorMessage}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <Input
            label="Email Address"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="doctor@aihms.in"
            required
            disabled={isLoading}
          />

          <Input
            label="Password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="••••••••••••"
            required
            disabled={isLoading}
          />

          <Button type="submit" className="w-full" isLoading={isLoading} disabled={isLoading}>
            Sign In
          </Button>
        </form>
      </CardContent>

      <CardFooter className="flex flex-col space-y-2 text-center text-xs text-slate-500">
        <div>
          New patient?{" "}
          <Link href="/register" className="font-semibold text-sky-600 hover:underline">
            Register for Patient Portal
          </Link>
        </div>
        <p className="text-[11px] text-slate-400">
          Protected by MediSense Hospital Security & Role-Based Access
        </p>
      </CardFooter>
    </Card>
  );
}

export default function LoginPage() {
  return (
    <Suspense
      fallback={
        <Card className="w-full p-8 text-center text-sm text-slate-500">
          Loading sign in portal...
        </Card>
      }
    >
      <LoginForm />
    </Suspense>
  );
}
