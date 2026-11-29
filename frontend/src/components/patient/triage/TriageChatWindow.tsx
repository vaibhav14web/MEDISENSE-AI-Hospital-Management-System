"use client";

import React, { useState, useRef, useEffect } from "react";
import Link from "next/link";
import { useTriageMessage, useCloudConsent } from "@/hooks/usePatient";
import { sanitizePatientFacingText, isEmergencyBreakerTriggered, isServiceUnavailable } from "@/lib/patient-safety";
import { EmergencyCircuitBreaker } from "@/components/clinical/EmergencyCircuitBreaker";
import { UnavailableServiceNotice } from "@/components/clinical/UnavailableServiceNotice";
import { StatusBadge } from "@/components/clinical/StatusBadge";
import { RiskBandBadge } from "@/components/clinical/RiskBandBadge";
import { Button } from "@/components/ui/button";
import {
  Send,
  Bot,
  User,
  ShieldCheck,
  AlertTriangle,
  BookOpen,
  Calendar,
  Phone,
  Sparkles,
  Info,
  Loader2,
  Cpu,
} from "lucide-react";
import type {
  TriageMessageResponse,
  QuickReplyChip,
  HydratedCitationRef,
} from "@/types/patient";

interface ChatMessage {
  id: string;
  sender: "user" | "assistant";
  text: string;
  timestamp: Date;
  assessment?: TriageMessageResponse["assessment"];
  symptoms?: string[];
  selfCarePrecautions?: string[];
  redFlagWatchSigns?: string[];
  quickReplyChips?: QuickReplyChip[];
  citedSources?: HydratedCitationRef[];
  isEmergency?: boolean;
  isUnavailable?: boolean;
}

const mapUrgencyToRiskBand = (urgency: string): "LOW" | "MEDIUM" | "HIGH" | "EMERGENCY" => {
  switch (urgency) {
    case "ROUTINE":
      return "LOW";
    case "MODERATE":
      return "MEDIUM";
    case "URGENT":
      return "HIGH";
    case "EMERGENCY":
      return "EMERGENCY";
    default:
      return "LOW";
  }
};

export function TriageChatWindow() {
  const triageMutation = useTriageMessage();
  const { consentQuery } = useCloudConsent("gemini");
  const isCloudAllowed = consentQuery.data?.is_active && consentQuery.data?.status === "GRANTED";

  const [inputMessage, setInputMessage] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "initial-welcome",
      sender: "assistant",
      text: "Hello! I am your MediSense Clinical Triage Assistant. How are you feeling today? You can describe any symptoms you are experiencing in plain language.",
      timestamp: new Date(),
      quickReplyChips: [
        { id: "mild_fever", label: "Mild fever & headache" },
        { id: "sore_throat", label: "Cold & cough" },
        { id: "chest_pain_demo", label: "Severe chest tightness & breathlessness" },
      ],
    },
  ]);

  const [emergencyActive, setEmergencyActive] = useState(false);
  const [emergencyDetails, setEmergencyDetails] = useState<{ id?: string; text?: string }>({});
  const [serviceOffline, setServiceOffline] = useState(false);
  const [providerMode, setProviderMode] = useState<"ollama" | "gemini">("ollama");

  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, triageMutation.isPending]);

  const handleSendMessage = async (textToSend: string, chipId?: string) => {
    const trimmed = textToSend.trim();
    if (!trimmed || triageMutation.isPending) return;

    const userMsg: ChatMessage = {
      id: `user-${Date.now()}`,
      sender: "user",
      text: trimmed,
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMsg]);
    setInputMessage("");

    try {
      const response = await triageMutation.mutateAsync({
        message: trimmed,
        selected_chip_id: chipId,
        requested_provider: isCloudAllowed && providerMode === "gemini" ? "gemini" : "ollama",
      });

      const isEmergency = isEmergencyBreakerTriggered(response);
      const isUnavailable = isServiceUnavailable(response);

      if (isEmergency) {
        setEmergencyActive(true);
        setEmergencyDetails({
          id: response.escalation_id || undefined,
          text: response.assistant_message,
        });
      }

      if (isUnavailable) {
        setServiceOffline(true);
      }

      // Strictly sanitize assistant output with Zero Probabilities Guard
      const safeAssistantMessage = sanitizePatientFacingText(response.assistant_message);
      const safeGuidance = response.assessment?.friendly_guidance
        ? sanitizePatientFacingText(response.assessment.friendly_guidance)
        : "";

      const safeAssessment = response.assessment
        ? {
            ...response.assessment,
            friendly_guidance: safeGuidance,
          }
        : undefined;

      const assistantMsg: ChatMessage = {
        id: `assistant-${Date.now()}`,
        sender: "assistant",
        text: safeAssistantMessage,
        timestamp: new Date(),
        assessment: safeAssessment,
        symptoms: response.symptoms || [],
        selfCarePrecautions: (response.self_care_precautions || []).map(sanitizePatientFacingText),
        redFlagWatchSigns: (response.red_flag_watch_signs || []).map(sanitizePatientFacingText),
        quickReplyChips: response.quick_reply_chips || [],
        citedSources: (response.cited_sources || []).map((cit) => ({
          ...cit,
          excerpt: sanitizePatientFacingText(cit.excerpt),
        })),
        isEmergency,
        isUnavailable,
      };

      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err: any) {
      const is503 = isServiceUnavailable(err);
      if (is503) {
        setServiceOffline(true);
      }

      const errorMsg: ChatMessage = {
        id: `assistant-err-${Date.now()}`,
        sender: "assistant",
        text: is503
          ? "The AI Clinical Advisory Service is currently offline or undergoing maintenance. Fail-closed rule is active: no automated guidance is provided."
          : err.message || "An unexpected error occurred during triage. Please seek direct medical consultation.",
        timestamp: new Date(),
        isUnavailable: is503,
      };
      setMessages((prev) => [...prev, errorMsg]);
    }
  };

  const handleChipClick = (chip: QuickReplyChip) => {
    if (chip.id === "call_108") {
      window.location.href = "tel:108";
      return;
    }
    handleSendMessage(chip.label, chip.id);
  };

  return (
    <div className="flex flex-col h-[calc(100vh-14rem)] min-h-[500px] rounded-xl border border-slate-200 bg-white shadow-sm overflow-hidden">
      {/* Chat Header */}
      <div className="flex flex-wrap items-center justify-between border-b border-slate-200 bg-slate-50/80 px-4 py-3">
        <div className="flex items-center space-x-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-violet-100 text-violet-700">
            <Bot className="h-5 w-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-sm font-bold text-slate-900">Clinical AI Triage Assistant</h2>
              <StatusBadge variant="ai-advisory" label="Zero Probabilities" />
            </div>
            <p className="text-[11px] text-slate-500">
              Guidance & possible causes only • Never asserts a diagnosis
            </p>
          </div>
        </div>

        {/* Runtime Provider Pill */}
        <div className="flex items-center gap-2 mt-2 sm:mt-0">
          <div className="flex items-center rounded-lg border border-slate-200 bg-white p-1 text-xs">
            <button
              onClick={() => setProviderMode("ollama")}
              className={`flex items-center gap-1 rounded px-2 py-0.5 font-medium transition-colors ${
                providerMode === "ollama" ? "bg-violet-100 text-violet-800" : "text-slate-600 hover:text-slate-900"
              }`}
            >
              <Cpu className="h-3 w-3" />
              <span>Local Ollama</span>
            </button>
            {isCloudAllowed && (
              <button
                onClick={() => setProviderMode("gemini")}
                className={`flex items-center gap-1 rounded px-2 py-0.5 font-medium transition-colors ${
                  providerMode === "gemini" ? "bg-sky-100 text-sky-800" : "text-slate-600 hover:text-slate-900"
                }`}
              >
                <Sparkles className="h-3 w-3 text-sky-600" />
                <span>Cloud Gemini</span>
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Emergency Alert Banner inside Triage if triggered */}
      {emergencyActive && (
        <div className="p-3 border-b border-rose-200 bg-rose-50">
          <EmergencyCircuitBreaker
            isActive={true}
            escalationId={emergencyDetails.id}
            reason={
              emergencyDetails.text ||
              "Critical cardiorespiratory red flags detected. Routine booking is physically locked."
            }
          />
        </div>
      )}

      {/* Service Offline Notice if triggered */}
      {serviceOffline && (
        <div className="p-3 border-b border-slate-200 bg-slate-50">
          <UnavailableServiceNotice
            serviceName="AI Clinical Advisory Service (Ollama qwen3:4b)"
            errorDetail="Inference service offline. Per safety guidelines, no synthetic predictions or fabricated assessments are produced."
            onRetry={() => setServiceOffline(false)}
          />
        </div>
      )}

      {/* Messages Feed */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`flex items-start gap-3 ${
              msg.sender === "user" ? "flex-row-reverse" : "flex-row"
            }`}
          >
            {/* Avatar */}
            <div
              className={`flex h-8 w-8 shrink-0 select-none items-center justify-center rounded-full text-xs font-semibold ${
                msg.sender === "user"
                  ? "bg-sky-600 text-white"
                  : msg.isEmergency
                  ? "bg-rose-600 text-white animate-pulse"
                  : "bg-violet-100 text-violet-700"
              }`}
            >
              {msg.sender === "user" ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
            </div>

            {/* Bubble */}
            <div
              className={`max-w-[85%] sm:max-w-[75%] rounded-2xl px-4 py-3 text-sm shadow-sm ${
                msg.sender === "user"
                  ? "bg-sky-600 text-white rounded-br-xs"
                  : msg.isEmergency
                  ? "border border-rose-200 bg-rose-50 text-rose-950 rounded-bl-xs"
                  : "border border-slate-200 bg-slate-50/70 text-slate-800 rounded-bl-xs"
              }`}
            >
              {/* Message text */}
              <div className="leading-relaxed whitespace-pre-wrap">{msg.text}</div>

              {/* Recognized Symptoms Pills */}
              {msg.symptoms && msg.symptoms.length > 0 && (
                <div className="mt-3 pt-2 border-t border-slate-200/60">
                  <div className="text-[11px] font-semibold text-slate-600 mb-1">
                    Recognized Clinical Symptoms:
                  </div>
                  <div className="flex flex-wrap gap-1">
                    {msg.symptoms.map((symptom, i) => (
                      <span
                        key={i}
                        className="rounded-full bg-slate-200/80 px-2 py-0.5 text-[11px] font-medium text-slate-700"
                      >
                        {symptom}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Structured Assessment Box */}
              {msg.assessment && (
                <div className="mt-3 rounded-xl border border-slate-200 bg-white p-3 text-xs space-y-2 text-slate-700">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-slate-900">Recommended Care:</span>
                    <RiskBandBadge band={mapUrgencyToRiskBand(msg.assessment.urgency)} showScore={false} />
                  </div>
                  <div className="text-slate-600">
                    <div>
                      <strong>Department:</strong> {msg.assessment.recommended_department}
                    </div>
                    <div>
                      <strong>Specialist:</strong> {msg.assessment.suggested_doctor_type}
                    </div>
                  </div>
                  {msg.assessment.friendly_guidance && (
                    <div className="rounded bg-slate-50 p-2 text-slate-600 italic border border-slate-100">
                      "{msg.assessment.friendly_guidance}"
                    </div>
                  )}

                  {msg.assessment.recommended_action === "BOOK_OPD" && !emergencyActive && (
                    <div className="pt-1">
                      <Link href="/patient/appointments">
                        <Button size="sm" className="w-full bg-sky-600 hover:bg-sky-700 text-white h-7 text-xs">
                          <Calendar className="h-3.5 w-3.5 mr-1" />
                          Proceed to Book OPD Slot
                        </Button>
                      </Link>
                    </div>
                  )}

                  {msg.assessment.recommended_action === "GO_TO_CASUALTY" && (
                    <div className="pt-1">
                      <a href="tel:108">
                        <Button size="sm" variant="danger" className="w-full h-8 text-xs font-bold animate-pulse">
                          <Phone className="h-3.5 w-3.5 mr-1" />
                          Call 108 Ambulance Immediately
                        </Button>
                      </a>
                    </div>
                  )}
                </div>
              )}

              {/* Self-care Precautions */}
              {msg.selfCarePrecautions && msg.selfCarePrecautions.length > 0 && (
                <div className="mt-3 rounded-lg bg-emerald-50/70 border border-emerald-100 p-2.5 text-xs text-emerald-900">
                  <strong className="block font-semibold text-emerald-950 mb-1">
                    Self-Care Precautions:
                  </strong>
                  <ul className="list-disc pl-4 space-y-0.5">
                    {msg.selfCarePrecautions.map((p, idx) => (
                      <li key={idx}>{p}</li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Red Flag Watch Signs */}
              {msg.redFlagWatchSigns && msg.redFlagWatchSigns.length > 0 && (
                <div className="mt-2 rounded-lg bg-amber-50/70 border border-amber-200 p-2.5 text-xs text-amber-950">
                  <strong className="block font-semibold text-amber-900 mb-1 flex items-center gap-1">
                    <AlertTriangle className="h-3.5 w-3.5 text-amber-600" />
                    Seek Immediate Medical Care If You Notice:
                  </strong>
                  <ul className="list-disc pl-4 space-y-0.5">
                    {msg.redFlagWatchSigns.map((w, idx) => (
                      <li key={idx}>{w}</li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Server-Hydrated RAG Citations */}
              {msg.citedSources && msg.citedSources.length > 0 && (
                <div className="mt-3 rounded-lg border border-slate-200 bg-white p-2.5 text-xs space-y-1.5">
                  <div className="flex items-center gap-1 font-semibold text-slate-800 text-[11px]">
                    <BookOpen className="h-3.5 w-3.5 text-violet-600" />
                    Clinical Reference Guidelines:
                  </div>
                  {msg.citedSources.map((cit, idx) => (
                    <div key={idx} className="rounded border border-slate-100 bg-slate-50 p-1.5 text-[11px]">
                      <div className="font-semibold text-slate-700">
                        {cit.source} — {cit.focus}
                      </div>
                      <div className="text-slate-500 italic mt-0.5 line-clamp-2">"{cit.excerpt}"</div>
                    </div>
                  ))}
                </div>
              )}

              {/* Timestamp */}
              <div
                className={`mt-1.5 text-[10px] ${
                  msg.sender === "user" ? "text-sky-200 text-right" : "text-slate-400"
                }`}
              >
                {msg.timestamp.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
              </div>
            </div>
          </div>
        ))}

        {triageMutation.isPending && (
          <div className="flex items-center gap-2 text-slate-500 text-xs py-2 px-3 bg-slate-50 rounded-lg w-fit border border-slate-200">
            <Loader2 className="h-3.5 w-3.5 animate-spin text-violet-600" />
            <span>Consulting clinical triage knowledge base...</span>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Quick Reply Chips */}
      {messages.length > 0 &&
        messages[messages.length - 1].quickReplyChips &&
        messages[messages.length - 1].quickReplyChips!.length > 0 && (
          <div className="px-4 py-2 border-t border-slate-100 bg-slate-50/50 flex flex-wrap gap-1.5">
            {messages[messages.length - 1].quickReplyChips!.map((chip) => (
              <button
                key={chip.id}
                onClick={() => handleChipClick(chip)}
                className={`rounded-full border px-3 py-1 text-xs font-medium transition-colors shadow-2xs ${
                  chip.id === "call_108"
                    ? "border-rose-400 bg-rose-100 text-rose-900 hover:bg-rose-200 font-bold animate-pulse"
                    : chip.id === "book_opd"
                    ? "border-sky-300 bg-sky-50 text-sky-800 hover:bg-sky-100"
                    : "border-slate-300 bg-white text-slate-700 hover:bg-slate-100"
                }`}
              >
                {chip.label}
              </button>
            ))}
          </div>
        )}

      {/* Input Bar */}
      <div className="border-t border-slate-200 bg-white p-3">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleSendMessage(inputMessage);
          }}
          className="flex items-center gap-2"
        >
          <input
            type="text"
            value={inputMessage}
            onChange={(e) => setInputMessage(e.target.value)}
            placeholder="Type your symptoms or questions (e.g. fever, headache since 2 days)..."
            disabled={triageMutation.isPending}
            className="flex-1 rounded-lg border border-slate-300 px-3.5 py-2 text-sm focus:border-violet-500 focus:outline-none focus:ring-1 focus:ring-violet-500 disabled:bg-slate-50"
          />
          <Button
            type="submit"
            disabled={!inputMessage.trim() || triageMutation.isPending}
            isLoading={triageMutation.isPending}
            className="bg-violet-600 hover:bg-violet-700 text-white shrink-0 px-4"
          >
            <Send className="h-4 w-4" />
          </Button>
        </form>
        <p className="mt-1 text-[11px] text-slate-400 text-center">
          In emergency conditions (chest pain, severe breathlessness), routine booking locks immediately. Always call 108.
        </p>
      </div>
    </div>
  );
}
