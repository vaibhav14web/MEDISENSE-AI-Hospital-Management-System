"use client";

import React from "react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { StatusBadge } from "@/components/clinical/StatusBadge";
import { FileText, Calendar, HardDrive, FileCheck } from "lucide-react";
import type { UploadedDocumentItem } from "@/types/patient";

interface DocumentHistoryListProps {
  documents: UploadedDocumentItem[];
}

export function DocumentHistoryList({ documents }: DocumentHistoryListProps) {
  return (
    <Card className="border-slate-200 shadow-sm">
      <CardHeader className="pb-3 border-b border-slate-100">
        <div className="flex items-center justify-between">
          <CardTitle className="text-base font-semibold flex items-center gap-2 text-slate-900">
            <FileCheck className="h-5 w-5 text-emerald-600" />
            Uploaded Medical Records ({documents.length})
          </CardTitle>
          <span className="text-xs text-slate-500 font-mono">Encrypted at Rest</span>
        </div>
      </CardHeader>

      <CardContent className="pt-4 p-0 sm:p-6 sm:pt-4">
        {documents.length === 0 ? (
          <div className="p-4 sm:p-0 text-center py-8">
            <FileText className="mx-auto h-8 w-8 text-slate-300" />
            <p className="mt-2 text-sm text-slate-500">No medical records uploaded yet.</p>
            <p className="text-xs text-slate-400">
              Use the upload area above to index prior prescriptions or lab summaries.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm text-slate-600">
              <thead className="bg-slate-50 text-xs uppercase font-semibold text-slate-700 border-b border-slate-200">
                <tr>
                  <th scope="col" className="px-4 py-2.5">Document Name</th>
                  <th scope="col" className="px-4 py-2.5">Classification</th>
                  <th scope="col" className="px-4 py-2.5">Format & Size</th>
                  <th scope="col" className="px-4 py-2.5">Uploaded</th>
                  <th scope="col" className="px-4 py-2.5">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {documents.map((doc) => {
                  const sizeKb = (doc.file_size_bytes / 1024).toFixed(1);
                  const filename =
                    doc.metadata?.original_filename || doc.image_type || "Clinical Document";
                  const classification =
                    doc.metadata?.document_type || doc.modality || "Medical Record";

                  return (
                    <tr key={doc.id} className="hover:bg-slate-50/60 transition-colors">
                      <td className="px-4 py-3 font-medium text-slate-900">
                        <div className="flex items-center gap-2">
                          <FileText className="h-4 w-4 text-sky-600 shrink-0" />
                          <span className="truncate max-w-[220px]" title={filename}>
                            {filename}
                          </span>
                        </div>
                        {doc.metadata?.notes && (
                          <div className="text-xs text-slate-400 font-normal pl-6">
                            {doc.metadata.notes}
                          </div>
                        )}
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-700">
                        <span className="inline-block rounded bg-slate-100 px-2 py-0.5 font-medium">
                          {classification}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-500">
                        <span className="font-mono uppercase font-semibold text-slate-700">
                          {doc.file_format}
                        </span>{" "}
                        • {sizeKb} KB
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-500">
                        {doc.uploaded_at
                          ? new Date(doc.uploaded_at).toLocaleDateString("en-IN")
                          : "Recent"}
                      </td>
                      <td className="px-4 py-3">
                        <StatusBadge variant="confirmed" label="INDEXED" />
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
