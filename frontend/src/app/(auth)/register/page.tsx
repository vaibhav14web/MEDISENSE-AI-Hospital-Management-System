"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/hooks/useAuth";
import { api, setAccessToken } from "@/lib/api-client";
import { PatientRegisterRequest, TokenResponse } from "@/types/auth";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from "@/components/ui/card";
import { AlertCircle, UserPlus, CheckCircle2 } from "lucide-react";

export default function RegisterPage() {
  const router = useRouter();
  const { refreshProfile } = useAuth();

  const [formData, setFormData] = useState({
    first_name: "",
    last_name: "",
    email: "",
    password: "",
    phone: "",
    date_of_birth: "",
    gender: "Male",
    blood_group: "O+",
    address: "",
    emergency_contact_name: "",
    emergency_contact_phone: "",
    initial_allergies: "",
    chronic_conditions: "",
  });

  const [isLoading, setIsLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [isSuccess, setIsSuccess] = useState(false);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    setFormData((prev) => ({ ...prev, [e.target.name]: e.target.value }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setErrorMessage("");

    const payload: PatientRegisterRequest = {
      first_name: formData.first_name.trim(),
      last_name: formData.last_name.trim(),
      email: formData.email.trim(),
      password: formData.password,
      phone: formData.phone.trim(),
      gender: formData.gender,
      blood_group: formData.blood_group,
      date_of_birth: formData.date_of_birth || undefined,
      address: formData.address.trim() || undefined,
      emergency_contact_name: formData.emergency_contact_name.trim() || undefined,
      emergency_contact_phone: formData.emergency_contact_phone.trim() || undefined,
      initial_allergies: formData.initial_allergies
        ? formData.initial_allergies.split(",").map((s) => s.trim()).filter(Boolean)
        : [],
      chronic_conditions: formData.chronic_conditions
        ? formData.chronic_conditions.split(",").map((s) => s.trim()).filter(Boolean)
        : [],
    };

    try {
      const response = await api.post<TokenResponse>("/auth/register-patient", payload, {
        skipAuth: true,
      });

      if (response.access_token) {
        setAccessToken(response.access_token);
        await refreshProfile();
      }

      setIsSuccess(true);
      setTimeout(() => {
        router.push("/patient");
      }, 1200);
    } catch (err: any) {
      setErrorMessage(err?.message || "Patient registration failed. Please check your details.");
    } finally {
      setIsLoading(false);
    }
  };

  if (isSuccess) {
    return (
      <Card className="w-full border-slate-200 bg-white p-8 text-center shadow-lg">
        <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-emerald-100 text-emerald-600">
          <CheckCircle2 className="h-8 w-8" />
        </div>
        <CardTitle className="text-xl text-emerald-900">Registration Successful!</CardTitle>
        <CardDescription className="mt-2 text-slate-600">
          Your patient profile and clinical account have been created. Redirecting to your personal Patient Portal...
        </CardDescription>
      </Card>
    );
  }

  return (
    <Card className="w-full border-slate-200 bg-white shadow-lg">
      <CardHeader>
        <div className="flex items-center space-x-2">
          <UserPlus className="h-5 w-5 text-sky-600" />
          <CardTitle>Register as Patient</CardTitle>
        </div>
        <CardDescription>
          Create your MediSense clinical profile for automated triage, slot booking, and record management.
        </CardDescription>
      </CardHeader>

      <CardContent>
        {errorMessage && (
          <div className="mb-4 flex items-center space-x-2 rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-700">
            <AlertCircle className="h-4 w-4 flex-shrink-0 text-rose-500" />
            <span>{errorMessage}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <Input
              label="First Name *"
              name="first_name"
              value={formData.first_name}
              onChange={handleChange}
              placeholder="Aarav"
              required
              disabled={isLoading}
            />
            <Input
              label="Last Name *"
              name="last_name"
              value={formData.last_name}
              onChange={handleChange}
              placeholder="Sharma"
              required
              disabled={isLoading}
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <Input
              label="Email Address *"
              type="email"
              name="email"
              value={formData.email}
              onChange={handleChange}
              placeholder="aarav.sharma@example.com"
              required
              disabled={isLoading}
            />
            <Input
              label="Phone Number *"
              type="tel"
              name="phone"
              value={formData.phone}
              onChange={handleChange}
              placeholder="+91 9876543210"
              required
              disabled={isLoading}
            />
          </div>

          <Input
            label="Password * (min 6 characters)"
            type="password"
            name="password"
            value={formData.password}
            onChange={handleChange}
            placeholder="••••••••••••"
            required
            minLength={6}
            disabled={isLoading}
          />

          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1">
                Gender
              </label>
              <select
                name="gender"
                value={formData.gender}
                onChange={handleChange}
                disabled={isLoading}
                className="flex h-10 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-500/20"
              >
                <option value="Male">Male</option>
                <option value="Female">Female</option>
                <option value="Other">Other</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 mb-1">
                Blood Group
              </label>
              <select
                name="blood_group"
                value={formData.blood_group}
                onChange={handleChange}
                disabled={isLoading}
                className="flex h-10 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-sky-500 focus:outline-none focus:ring-2 focus:ring-sky-500/20"
              >
                <option value="O+">O+</option>
                <option value="O-">O-</option>
                <option value="A+">A+</option>
                <option value="A-">A-</option>
                <option value="B+">B+</option>
                <option value="B-">B-</option>
                <option value="AB+">AB+</option>
                <option value="AB-">AB-</option>
              </select>
            </div>

            <Input
              label="Date of Birth"
              type="date"
              name="date_of_birth"
              value={formData.date_of_birth}
              onChange={handleChange}
              disabled={isLoading}
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <Input
              label="Emergency Contact Name"
              name="emergency_contact_name"
              value={formData.emergency_contact_name}
              onChange={handleChange}
              placeholder="Sunita Sharma"
              disabled={isLoading}
            />
            <Input
              label="Emergency Contact Phone"
              name="emergency_contact_phone"
              value={formData.emergency_contact_phone}
              onChange={handleChange}
              placeholder="+91 9876543211"
              disabled={isLoading}
            />
          </div>

          <Input
            label="Known Allergies (comma-separated)"
            name="initial_allergies"
            value={formData.initial_allergies}
            onChange={handleChange}
            placeholder="Penicillin, Sulfa drugs"
            helperText="Used by Rx safety gate to prevent allergic contraindications."
            disabled={isLoading}
          />

          <Input
            label="Chronic Conditions (comma-separated)"
            name="chronic_conditions"
            value={formData.chronic_conditions}
            onChange={handleChange}
            placeholder="Hypertension, Type 2 Diabetes"
            disabled={isLoading}
          />

          <Button type="submit" className="w-full mt-4" isLoading={isLoading} disabled={isLoading}>
            Complete Patient Registration
          </Button>
        </form>
      </CardContent>

      <CardFooter className="flex justify-center text-xs text-slate-500">
        Already registered?{" "}
        <Link href="/login" className="ml-1 font-semibold text-sky-600 hover:underline">
          Sign In
        </Link>
      </CardFooter>
    </Card>
  );
}
