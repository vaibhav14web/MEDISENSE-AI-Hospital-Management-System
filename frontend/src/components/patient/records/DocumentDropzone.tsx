"use client";

import React, { useState, useRef } from "react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { useUploadDocument } from "@/hooks/usePatient";
import { UploadCloud, FileText, CheckCircle2, AlertTriangle, X } from "lucide-react";
import type { DocumentUploadRequest } from "@/types/patient";

export function DocumentDropzone() {
  const uploadMutation = useUploadDocument();
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [documentType, setDocumentType] = useState<DocumentUploadRequest["document_type"]>("Prescription");
  const [notes, setNotes] = useState("");
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploadSuccess, setUploadSuccess] = useState<string | null>(null);

  const ALLOWED_EXTENSIONS = ["pdf", "png", "jpeg", "jpg"];
  const MAX_FILE_SIZE = 10 * 1024 * 1024; // 10MB limit

  const handleFileChange = (file: File | undefined) => {
    if (!file) return;

    setUploadError(null);
    setUploadSuccess(null);

    const ext = file.name.split(".").pop()?.toLowerCase();
    if (!ext || !ALLOWED_EXTENSIONS.includes(ext)) {
      setUploadError("Unsupported file format. Please upload a PDF, PNG, or JPEG document.");
      setSelectedFile(null);
      return;
    }

    if (file.size > MAX_FILE_SIZE) {
      setUploadError("File size exceeds 10MB limit. Please compress or choose a smaller file.");
      setSelectedFile(null);
      return;
    }

    setSelectedFile(file);
  };

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileChange(e.dataTransfer.files[0]);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) return;

    setUploadError(null);
    setUploadSuccess(null);

    const ext = selectedFile.name.split(".").pop()?.toUpperCase() || "PDF";
    const normalizedFormat = ext === "JPG" ? "JPEG" : (ext as "PDF" | "PNG" | "JPEG");

    const reader = new FileReader();
    reader.onerror = () => {
      setUploadError("Failed to read file for upload.");
    };

    reader.onload = async () => {
      try {
        const dataUrl = reader.result as string;
        // Strip data URI prefix (e.g. "data:application/pdf;base64,")
        const base64Content = dataUrl.includes(",") ? dataUrl.split(",")[1] : dataUrl;

        await uploadMutation.mutateAsync({
          document_name: selectedFile.name,
          document_type: documentType,
          file_format: normalizedFormat,
          file_size_bytes: selectedFile.size,
          data_base64: base64Content,
          notes: notes.trim() || undefined,
        });

        setUploadSuccess(`Document "${selectedFile.name}" successfully uploaded and indexed.`);
        setSelectedFile(null);
        setNotes("");
        if (fileInputRef.current) {
          fileInputRef.current.value = "";
        }
      } catch (err: any) {
        setUploadError(err.message || "Failed to upload clinical document.");
      }
    };

    reader.readAsDataURL(selectedFile);
  };

  return (
    <Card className="border-slate-200 shadow-sm">
      <CardHeader className="pb-3 border-b border-slate-100">
        <CardTitle className="text-base font-semibold flex items-center gap-2 text-slate-900">
          <UploadCloud className="h-5 w-5 text-sky-600" />
          Clinical Document Upload (EHR Intake)
        </CardTitle>
      </CardHeader>

      <CardContent className="pt-4">
        {uploadSuccess && (
          <div className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-900 flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
            <span>{uploadSuccess}</span>
          </div>
        )}

        {uploadError && (
          <div className="mb-4 rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-900 flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-rose-600 shrink-0" />
            <span>{uploadError}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {/* Dropzone Area */}
          <div
            onDragOver={(e) => e.preventDefault()}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
            className="flex flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50/50 p-6 text-center cursor-pointer hover:border-sky-400 hover:bg-sky-50/30 transition-colors"
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.png,.jpeg,.jpg"
              onChange={(e) => handleFileChange(e.target.files?.[0])}
              className="hidden"
            />

            {selectedFile ? (
              <div className="flex items-center gap-2 text-sm font-semibold text-slate-800">
                <FileText className="h-6 w-6 text-sky-600" />
                <span>{selectedFile.name}</span>
                <span className="text-xs text-slate-500 font-normal">
                  ({(selectedFile.size / 1024).toFixed(1)} KB)
                </span>
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    setSelectedFile(null);
                    if (fileInputRef.current) fileInputRef.current.value = "";
                  }}
                  className="rounded-full p-1 text-slate-400 hover:bg-slate-200"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
            ) : (
              <>
                <UploadCloud className="h-8 w-8 text-slate-400 mb-2" />
                <p className="text-sm font-medium text-slate-700">
                  Click or drag files here to upload medical documents
                </p>
                <p className="text-xs text-slate-500 mt-1">
                  Supported formats: PDF, PNG, JPEG (Maximum size: 10MB)
                </p>
              </>
            )}
          </div>

          {/* Metadata inputs */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Document Classification
              </label>
              <select
                value={documentType}
                onChange={(e) => setDocumentType(e.target.value as any)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-800 focus:border-sky-500 focus:outline-none"
              >
                <option value="Prescription">External Prescription</option>
                <option value="Lab Report">Diagnostic Lab Report</option>
                <option value="Discharge Summary">Hospital Discharge Summary</option>
                <option value="Clinical Record">Prior Clinical Record</option>
                <option value="Imaging">Radiology / Imaging</option>
                <option value="Other">Other Clinical Document</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Clinical Context / Notes (Optional)
              </label>
              <input
                type="text"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="e.g. Previous blood test from City Diagnostics"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-sky-500 focus:outline-none"
              />
            </div>
          </div>

          <div className="flex justify-end">
            <Button
              type="submit"
              disabled={!selectedFile || uploadMutation.isPending}
              isLoading={uploadMutation.isPending}
              className="bg-sky-600 hover:bg-sky-700 text-white font-semibold text-xs"
            >
              Upload Clinical Document
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}
