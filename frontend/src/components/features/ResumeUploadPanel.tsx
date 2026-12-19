"use client";

import { useRef, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  FileText,
  FileUp,
  Info,
  Loader2,
  Trash2,
  Upload,
  XCircle,
} from "lucide-react";

import { ApiError } from "@/lib/api-client";
import { uploadResumes } from "@/lib/hiremind-api";
import type { ResumeExtractionResult, ResumeProfile, ResumeUploadResponse } from "@/types/resume";

const MAX_BATCH_SIZE = 20;
const MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024; // 10 MB
const ALLOWED_EXTENSIONS = [".pdf", ".docx"];

export interface UploadedResumeEntry {
  id: string;
  filename: string;
  fileType: string;
  characterCount: number;
  profile: ResumeProfile;
}

interface ResumeUploadPanelProps {
  retainedResumes: UploadedResumeEntry[];
  onResumesUploaded: (newEntries: UploadedResumeEntry[]) => void;
}

function getFileKey(file: File): string {
  return `${file.name.toLowerCase()}::${file.size}::${file.lastModified}`;
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) {
    return `${bytes} B`;
  }
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function hasAllowedExtension(filename: string): boolean {
  const lower = filename.toLowerCase();
  return ALLOWED_EXTENSIONS.some((ext) => lower.endsWith(ext));
}

function buildStableResumeId(result: ResumeExtractionResult): string {
  const profile = result.extracted_profile;
  const name = (profile?.contact_info.name ?? "").trim().toLowerCase();
  const email = (profile?.contact_info.email ?? "").trim().toLowerCase();
  const skillNames = (profile?.skills ?? [])
    .map((s) => s.name.trim().toLowerCase())
    .sort()
    .join(",");
  return [
    result.filename.trim().toLowerCase(),
    result.file_type.trim().toLowerCase(),
    String(result.character_count),
    name,
    email,
    skillNames,
  ].join("::");
}

export function ResumeUploadPanel({
  retainedResumes,
  onResumesUploaded,
}: ResumeUploadPanelProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [selectionNotice, setSelectionNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [lastBatch, setLastBatch] = useState<ResumeUploadResponse | null>(null);

  const addFiles = (incoming: FileList | File[]) => {
    const fileArray = Array.from(incoming);
    if (fileArray.length === 0) {
      return;
    }

    const existingKeys = new Set(selectedFiles.map(getFileKey));
    const accepted: File[] = [];
    const rejectedMessages: string[] = [];

    for (const file of fileArray) {
      if (!hasAllowedExtension(file.name)) {
        rejectedMessages.push(`${file.name} (unsupported type; PDF/DOCX only)`);
        continue;
      }
      if (file.size === 0) {
        rejectedMessages.push(`${file.name} (empty file)`);
        continue;
      }
      if (file.size > MAX_FILE_SIZE_BYTES) {
        rejectedMessages.push(`${file.name} (exceeds 10 MB limit)`);
        continue;
      }
      const key = getFileKey(file);
      if (existingKeys.has(key)) {
        rejectedMessages.push(`${file.name} (already selected)`);
        continue;
      }
      if (selectedFiles.length + accepted.length >= MAX_BATCH_SIZE) {
        rejectedMessages.push(`${file.name} (max ${MAX_BATCH_SIZE} files per batch)`);
        continue;
      }
      existingKeys.add(key);
      accepted.push(file);
    }

    if (accepted.length > 0) {
      setSelectedFiles((prev) => [...prev, ...accepted]);
      setError(null);
    }

    if (rejectedMessages.length > 0) {
      setSelectionNotice(`Skipped: ${rejectedMessages.join(", ")}.`);
    } else {
      setSelectionNotice(null);
    }
  };

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    if (event.target.files) {
      addFiles(event.target.files);
    }
    // Reset input so re-selecting a previously removed file triggers onChange
    event.target.value = "";
  };

  const handleDrop = (event: React.DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setIsDragging(false);
    if (isUploading) {
      return;
    }
    addFiles(event.dataTransfer.files);
  };

  const handleRemoveFile = (indexToRemove: number) => {
    setSelectedFiles((prev) => prev.filter((_, idx) => idx !== indexToRemove));
    setSelectionNotice(null);
  };

  const handleUpload = async () => {
    if (isUploading || selectedFiles.length === 0) {
      return;
    }

    setIsUploading(true);
    setError(null);
    setSelectionNotice(null);

    try {
      const response = await uploadResumes(selectedFiles);
      setLastBatch(response);

      const newEntries: UploadedResumeEntry[] = response.results
        .filter(
          (
            item
          ): item is ResumeExtractionResult & { extracted_profile: ResumeProfile } =>
            item.success && item.extracted_profile !== null
        )
        .map((item) => ({
          id: buildStableResumeId(item),
          filename: item.filename,
          fileType: item.file_type,
          characterCount: item.character_count,
          profile: item.extracted_profile,
        }));

      if (newEntries.length > 0) {
        onResumesUploaded(newEntries);
      }

      setSelectedFiles([]);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError(
          "An unexpected error occurred while uploading resumes. Please try again."
        );
      }
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <section
      aria-labelledby="resume-upload-heading"
      className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs sm:p-8"
    >
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex items-start gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
            <FileUp className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <h2
              id="resume-upload-heading"
              className="text-base font-semibold tracking-tight text-slate-900 sm:text-lg"
            >
              Bulk Resume Upload &amp; Extraction
            </h2>
            <p className="mt-0.5 text-sm text-slate-600">
              Upload up to {MAX_BATCH_SIZE} PDF or DOCX resumes (max 10 MB each)
              to extract structured candidate profiles.
            </p>
          </div>
        </div>

        <span className="inline-flex items-center rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-medium text-slate-700">
          {retainedResumes.length} retained in session
        </span>
      </div>

      {/* OCR notice */}
      <div className="mt-4 flex items-start gap-2 rounded-xl border border-slate-200 bg-slate-50/70 px-3.5 py-2.5 text-xs text-slate-600">
        <Info
          className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-400"
          aria-hidden="true"
        />
        <span>
          Scanned or image-only PDFs may fail text extraction because backend
          OCR is not enabled yet. Files are processed sequentially in memory and
          never stored permanently.
        </span>
      </div>

      {/* Drag and drop zone */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          if (!isUploading) {
            setIsDragging(true);
          }
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={handleDrop}
        className={`mt-5 rounded-xl border-2 border-dashed px-6 py-8 text-center transition-colors ${
          isDragging
            ? "border-indigo-400 bg-indigo-50/60"
            : "border-slate-300 bg-slate-50/50 hover:border-indigo-300"
        }`}
      >
        <input
          ref={inputRef}
          id="resume-files-input"
          type="file"
          multiple
          accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
          disabled={isUploading}
          onChange={handleFileChange}
          className="sr-only"
        />
        <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-xl border border-slate-200 bg-white text-indigo-600">
          <Upload className="h-5 w-5" aria-hidden="true" />
        </div>
        <p className="mt-3 text-sm font-medium text-slate-900">
          Drag and drop resumes here, or{" "}
          <button
            type="button"
            disabled={isUploading}
            onClick={() => inputRef.current?.click()}
            className="text-indigo-600 underline decoration-indigo-300 underline-offset-2 hover:text-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            browse files
          </button>
        </p>
        <p className="mt-1 text-xs text-slate-500">
          PDF or DOCX · Max 10 MB per file · Up to {MAX_BATCH_SIZE} files per batch
        </p>
      </div>

      {/* Selection notices & API errors */}
      {selectionNotice ? (
        <div
          role="status"
          className="mt-3 flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 px-4 py-2.5 text-xs text-amber-800"
        >
          <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          <span>{selectionNotice}</span>
        </div>
      ) : null}

      {error ? (
        <div
          role="alert"
          className="mt-3 flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
        >
          <AlertCircle
            className="mt-0.5 h-4 w-4 shrink-0 text-red-600"
            aria-hidden="true"
          />
          <span>{error}</span>
        </div>
      ) : null}

      {/* Selected files list */}
      {selectedFiles.length > 0 ? (
        <div className="mt-5 space-y-2">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              Selected Files ({selectedFiles.length} / {MAX_BATCH_SIZE})
            </h3>
            <button
              type="button"
              disabled={isUploading}
              onClick={() => setSelectedFiles([])}
              className="text-xs font-medium text-slate-500 hover:text-slate-800 disabled:opacity-50"
            >
              Clear all
            </button>
          </div>
          <ul className="divide-y divide-slate-200 rounded-xl border border-slate-200 bg-white">
            {selectedFiles.map((file, idx) => (
              <li
                key={getFileKey(file)}
                className="flex items-center justify-between gap-3 px-4 py-2.5 text-sm"
              >
                <div className="flex min-w-0 items-center gap-2.5">
                  <FileText
                    className="h-4 w-4 shrink-0 text-slate-400"
                    aria-hidden="true"
                  />
                  <span className="truncate font-medium text-slate-800">
                    {file.name}
                  </span>
                  <span className="shrink-0 text-xs text-slate-500">
                    {formatFileSize(file.size)}
                  </span>
                </div>
                <button
                  type="button"
                  disabled={isUploading}
                  onClick={() => handleRemoveFile(idx)}
                  aria-label={`Remove ${file.name}`}
                  className="inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-lg text-slate-400 hover:bg-slate-100 hover:text-red-600 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                </button>
              </li>
            ))}
          </ul>
        </div>
      ) : null}

      {/* Upload button */}
      <div className="mt-5 flex items-center justify-end">
        <button
          type="button"
          onClick={handleUpload}
          disabled={isUploading || selectedFiles.length === 0}
          className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white shadow-xs transition-colors hover:bg-indigo-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 disabled:cursor-not-allowed disabled:bg-slate-300 disabled:text-slate-500 sm:w-auto"
        >
          {isUploading ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              <span>Uploading &amp; Extracting...</span>
            </>
          ) : (
            <>
              <Upload className="h-4 w-4" aria-hidden="true" />
              <span>
                Upload &amp; Extract
                {selectedFiles.length > 0 ? ` (${selectedFiles.length})` : ""}
              </span>
            </>
          )}
        </button>
      </div>

      {/* Latest batch summary & per-file results */}
      <div className="mt-8 border-t border-slate-200 pt-6">
        {!lastBatch ? (
          <div className="rounded-xl border border-dashed border-slate-200 bg-slate-50/70 px-4 py-8 text-center">
            <p className="text-sm font-medium text-slate-700">
              No resumes uploaded yet
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Select PDF or DOCX resumes above and click{" "}
              <span className="font-medium text-slate-700">
                Upload &amp; Extract
              </span>{" "}
              to inspect extracted candidate profiles.
            </p>
          </div>
        ) : (
          <div className="space-y-4">
            {/* Batch summary */}
            <div className="flex flex-wrap items-center gap-2 text-xs font-medium">
              <span className="rounded-lg bg-slate-100 px-3 py-1.5 text-slate-700">
                Total: {lastBatch.total_files}
              </span>
              <span className="rounded-lg bg-emerald-50 px-3 py-1.5 text-emerald-700 ring-1 ring-emerald-200">
                Successful: {lastBatch.successful_files}
              </span>
              <span className="rounded-lg bg-red-50 px-3 py-1.5 text-red-700 ring-1 ring-red-200">
                Failed: {lastBatch.failed_files}
              </span>
            </div>

            {/* Per-file result cards */}
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
              {lastBatch.results.map((item, idx) => {
                const profile = item.extracted_profile;
                const skillsPreview = profile?.skills.slice(0, 8) ?? [];
                return (
                  <article
                    key={`${item.filename}-${idx}`}
                    className={`rounded-xl border p-4 ${
                      item.success
                        ? "border-emerald-200 bg-emerald-50/20"
                        : "border-red-200 bg-red-50/20"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <p className="truncate text-sm font-semibold text-slate-900">
                          {item.filename}
                        </p>
                        <p className="mt-0.5 text-xs text-slate-500">
                          {item.file_type.toUpperCase()} ·{" "}
                          {item.character_count.toLocaleString()} characters
                        </p>
                      </div>
                      {item.success ? (
                        <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-medium text-emerald-700 ring-1 ring-emerald-200">
                          <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                          Success
                        </span>
                      ) : (
                        <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-red-50 px-2.5 py-0.5 text-[11px] font-medium text-red-700 ring-1 ring-red-200">
                          <XCircle className="h-3 w-3" aria-hidden="true" />
                          Failed
                        </span>
                      )}
                    </div>

                    {item.success && profile ? (
                      <div className="mt-3 space-y-2.5 text-xs text-slate-700">
                        <p>
                          <span className="font-medium text-slate-900">
                            Candidate:
                          </span>{" "}
                          {profile.contact_info.name ?? "Not explicitly stated"}
                        </p>

                        {profile.professional_summary ? (
                          <p className="line-clamp-3 leading-relaxed text-slate-600">
                            {profile.professional_summary}
                          </p>
                        ) : null}

                        <div className="flex flex-wrap gap-3 text-[11px] text-slate-600">
                          <span>
                            Experience:{" "}
                            <strong className="text-slate-900">
                              {profile.experience.length}
                            </strong>
                          </span>
                          <span>
                            Projects:{" "}
                            <strong className="text-slate-900">
                              {profile.projects.length}
                            </strong>
                          </span>
                          <span>
                            Skills:{" "}
                            <strong className="text-slate-900">
                              {profile.skills.length}
                            </strong>
                          </span>
                        </div>

                        {skillsPreview.length > 0 ? (
                          <div className="flex flex-wrap gap-1.5 pt-0.5">
                            {skillsPreview.map((skill, sIdx) => (
                              <span
                                key={`${skill.name}-${sIdx}`}
                                className="rounded-md bg-white px-2 py-0.5 text-[11px] font-medium text-slate-700 ring-1 ring-slate-200"
                              >
                                {skill.name}
                              </span>
                            ))}
                            {profile.skills.length > skillsPreview.length ? (
                              <span className="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] text-slate-600">
                                +{profile.skills.length - skillsPreview.length} more
                              </span>
                            ) : null}
                          </div>
                        ) : null}
                      </div>
                    ) : (
                      <p className="mt-3 text-xs text-red-700">
                        {item.error ?? "Resume extraction failed."}
                      </p>
                    )}
                  </article>
                );
              })}
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
