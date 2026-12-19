"use client";

import { useState } from "react";
import {
  AlertCircle,
  Award,
  Briefcase,
  Building2,
  CheckCircle2,
  Clock,
  GraduationCap,
  Layers,
  ListChecks,
  Loader2,
  MapPin,
  Sparkles,
} from "lucide-react";

import { ApiError } from "@/lib/api-client";
import { analyzeJobDescription } from "@/lib/hiremind-api";
import { JobPostingGeneratorPanel } from "@/components/features/JobPostingGeneratorPanel";
import type { JobDescriptionProfile, JobSkill } from "@/types/job";

const MAX_JD_LENGTH = 30_000;

interface JobDescriptionPanelProps {
  profile: JobDescriptionProfile | null;
  onAnalyzed: (profile: JobDescriptionProfile) => void;
}

function formatExperience(profile: JobDescriptionProfile): string | null {
  const { minimum_years, maximum_years, description } = profile.experience;
  if (minimum_years !== null && maximum_years !== null) {
    return `${minimum_years}–${maximum_years} years${description ? ` · ${description}` : ""}`;
  }
  if (minimum_years !== null) {
    return `${minimum_years}+ years${description ? ` · ${description}` : ""}`;
  }
  if (maximum_years !== null) {
    return `Up to ${maximum_years} years${description ? ` · ${description}` : ""}`;
  }
  return description;
}

function SkillBadge({ skill }: { skill: JobSkill }) {
  const isRequired = skill.importance === "required";
  return (
    <span
      title={skill.evidence ?? undefined}
      className={`inline-flex items-center rounded-lg px-2.5 py-1 text-xs font-medium ring-1 ${
        isRequired
          ? "bg-indigo-50 text-indigo-700 ring-indigo-200"
          : "bg-slate-50 text-slate-700 ring-slate-200"
      }`}
    >
      {skill.name}
    </span>
  );
}

export function JobDescriptionPanel({
  profile,
  onAnalyzed,
}: JobDescriptionPanelProps) {
  const [mode, setMode] = useState<"analyze" | "generate">("analyze");
  const [jobDescription, setJobDescription] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const trimmedLength = jobDescription.trim().length;
  const isOverLimit = jobDescription.length > MAX_JD_LENGTH;
  const canSubmit = !isLoading && trimmedLength > 0 && !isOverLimit;

  const handleAnalyze = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!canSubmit) {
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      const result = await analyzeJobDescription(jobDescription.trim());
      onAnalyzed(result);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError(
          "An unexpected error occurred while analyzing the job description. Please try again."
        );
      }
    } finally {
      setIsLoading(false);
    }
  };

  const experienceSummary = profile ? formatExperience(profile) : null;

  return (
    <section
      aria-labelledby="jd-analyzer-heading"
      className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs sm:p-8"
    >
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex items-start gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
            <Briefcase className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <h2
              id="jd-analyzer-heading"
              className="text-base font-semibold tracking-tight text-slate-900 sm:text-lg"
            >
              Job Description Analyzer
            </h2>
            <p className="mt-0.5 text-sm text-slate-600">
              Paste any job description to extract structured requirements using
              the backend AI service.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div
            role="tablist"
            aria-label="Job description mode"
            className="inline-flex rounded-xl border border-slate-200 bg-slate-50 p-1"
          >
            <button
              type="button"
              role="tab"
              aria-selected={mode === "analyze"}
              onClick={() => setMode("analyze")}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
                mode === "analyze"
                  ? "bg-white text-indigo-700 shadow-xs"
                  : "text-slate-600 hover:text-slate-900"
              }`}
            >
              Analyze JD
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={mode === "generate"}
              onClick={() => setMode("generate")}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
                mode === "generate"
                  ? "bg-white text-indigo-700 shadow-xs"
                  : "text-slate-600 hover:text-slate-900"
              }`}
            >
              Generate Job Posting
            </button>
          </div>
          {profile && mode === "analyze" ? (
            <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700">
              <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Analyzed</span>
            </span>
          ) : null}
        </div>
      </div>

      {mode === "generate" ? (
        <JobPostingGeneratorPanel />
      ) : (
        <>
      {/* Input form */}
      <form onSubmit={handleAnalyze} className="mt-6 space-y-3" noValidate>
        <div>
          <label
            htmlFor="job-description-input"
            className="mb-1.5 block text-sm font-medium text-slate-700"
          >
            Job Description
          </label>
          <textarea
            id="job-description-input"
            value={jobDescription}
            onChange={(e) => setJobDescription(e.target.value)}
            rows={8}
            disabled={isLoading}
            placeholder="Paste the full job description here (role title, responsibilities, required skills, preferred qualifications, experience, education)..."
            aria-describedby="jd-char-count"
            className={`w-full resize-y rounded-xl border bg-slate-50/50 px-4 py-3 text-sm leading-relaxed text-slate-900 placeholder:text-slate-400 focus:bg-white focus:outline-none focus:ring-2 disabled:cursor-not-allowed disabled:opacity-60 ${
              isOverLimit
                ? "border-red-300 focus:border-red-400 focus:ring-red-100"
                : "border-slate-200 focus:border-indigo-400 focus:ring-indigo-100"
            }`}
          />
          <div className="mt-1.5 flex flex-wrap items-center justify-between gap-2 text-xs">
            <span className="text-slate-500">
              Works across any role or industry. Do not include confidential
              secrets.
            </span>
            <span
              id="jd-char-count"
              className={
                isOverLimit
                  ? "font-medium text-red-600"
                  : "font-medium text-slate-500"
              }
            >
              {jobDescription.length.toLocaleString()} /{" "}
              {MAX_JD_LENGTH.toLocaleString()} characters
            </span>
          </div>
        </div>

        {error ? (
          <div
            role="alert"
            className="flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
          >
            <AlertCircle
              className="mt-0.5 h-4 w-4 shrink-0 text-red-600"
              aria-hidden="true"
            />
            <span>{error}</span>
          </div>
        ) : null}

        <div className="flex items-center justify-end pt-1">
          <button
            type="submit"
            disabled={!canSubmit}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white shadow-xs transition-colors hover:bg-indigo-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 disabled:cursor-not-allowed disabled:bg-slate-300 disabled:text-slate-500 sm:w-auto"
          >
            {isLoading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                <span>Analyzing Job Description...</span>
              </>
            ) : (
              <>
                <Sparkles className="h-4 w-4" aria-hidden="true" />
                <span>Analyze Job Description</span>
              </>
            )}
          </button>
        </div>
      </form>

      {/* Results area */}
      <div className="mt-8 border-t border-slate-200 pt-6">
        {!profile ? (
          <div className="rounded-xl border border-dashed border-slate-200 bg-slate-50/70 px-4 py-8 text-center">
            <p className="text-sm font-medium text-slate-700">
              No job description analyzed yet
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Paste a job description above and click{" "}
              <span className="font-medium text-slate-700">
                Analyze Job Description
              </span>{" "}
              to extract structured requirements.
            </p>
          </div>
        ) : (
          <div className="space-y-6">
            {/* Role metadata header */}
            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 sm:p-5">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h3 className="text-base font-semibold text-slate-900">
                    {profile.job_title ?? "Untitled Role"}
                  </h3>
                  <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1.5 text-xs text-slate-600">
                    {profile.company_name ? (
                      <span className="inline-flex items-center gap-1.5">
                        <Building2
                          className="h-3.5 w-3.5 text-slate-400"
                          aria-hidden="true"
                        />
                        {profile.company_name}
                      </span>
                    ) : null}
                    {profile.department ? (
                      <span className="inline-flex items-center gap-1.5">
                        <Layers
                          className="h-3.5 w-3.5 text-slate-400"
                          aria-hidden="true"
                        />
                        {profile.department}
                      </span>
                    ) : null}
                    {profile.location ? (
                      <span className="inline-flex items-center gap-1.5">
                        <MapPin
                          className="h-3.5 w-3.5 text-slate-400"
                          aria-hidden="true"
                        />
                        {profile.location}
                      </span>
                    ) : null}
                    {profile.seniority_level ? (
                      <span className="inline-flex items-center rounded-md bg-white px-2 py-0.5 font-medium text-slate-700 ring-1 ring-slate-200">
                        {profile.seniority_level}
                      </span>
                    ) : null}
                  </div>
                </div>
              </div>

              {profile.job_summary ? (
                <p className="mt-3 text-sm leading-relaxed text-slate-600">
                  {profile.job_summary}
                </p>
              ) : null}
            </div>

            {/* Required vs Preferred skills */}
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              <div className="rounded-xl border border-indigo-100 bg-indigo-50/30 p-4">
                <h4 className="text-xs font-semibold uppercase tracking-wide text-indigo-700">
                  Required Skills ({profile.required_skills.length})
                </h4>
                {profile.required_skills.length > 0 ? (
                  <div className="mt-3 flex flex-wrap gap-2">
                    {profile.required_skills.map((skill, idx) => (
                      <SkillBadge
                        key={`${skill.name}-${idx}`}
                        skill={skill}
                      />
                    ))}
                  </div>
                ) : (
                  <p className="mt-2 text-xs text-slate-500">
                    None explicitly listed.
                  </p>
                )}
              </div>

              <div className="rounded-xl border border-slate-200 bg-slate-50/50 p-4">
                <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-600">
                  Preferred Skills ({profile.preferred_skills.length})
                </h4>
                {profile.preferred_skills.length > 0 ? (
                  <div className="mt-3 flex flex-wrap gap-2">
                    {profile.preferred_skills.map((skill, idx) => (
                      <SkillBadge
                        key={`${skill.name}-${idx}`}
                        skill={skill}
                      />
                    ))}
                  </div>
                ) : (
                  <p className="mt-2 text-xs text-slate-500">
                    None explicitly listed.
                  </p>
                )}
              </div>
            </div>

            {/* Experience, Education, Certifications */}
            <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
              <div className="rounded-xl border border-slate-200 bg-white p-4">
                <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
                  <Clock className="h-3.5 w-3.5 text-slate-400" aria-hidden="true" />
                  <span>Experience</span>
                </div>
                <p className="mt-2 text-sm text-slate-700">
                  {experienceSummary ?? "Not explicitly specified."}
                </p>
              </div>

              <div className="rounded-xl border border-slate-200 bg-white p-4">
                <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
                  <GraduationCap
                    className="h-3.5 w-3.5 text-slate-400"
                    aria-hidden="true"
                  />
                  <span>Education</span>
                </div>
                {profile.education.length > 0 ? (
                  <ul className="mt-2 space-y-1.5 text-sm text-slate-700">
                    {profile.education.map((edu, idx) => (
                      <li key={`${edu.qualification ?? "edu"}-${idx}`}>
                        {[edu.qualification, edu.field_of_study]
                          .filter(Boolean)
                          .join(" in ") ||
                          edu.minimum_requirement ||
                          "Qualification listed"}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="mt-2 text-sm text-slate-500">
                    Not explicitly specified.
                  </p>
                )}
              </div>

              <div className="rounded-xl border border-slate-200 bg-white p-4">
                <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
                  <Award className="h-3.5 w-3.5 text-slate-400" aria-hidden="true" />
                  <span>Certifications</span>
                </div>
                {profile.certifications.length > 0 ? (
                  <ul className="mt-2 space-y-1.5 text-sm text-slate-700">
                    {profile.certifications.map((cert, idx) => (
                      <li key={`${cert}-${idx}`}>{cert}</li>
                    ))}
                  </ul>
                ) : (
                  <p className="mt-2 text-sm text-slate-500">
                    None explicitly listed.
                  </p>
                )}
              </div>
            </div>

            {/* Responsibilities */}
            {profile.responsibilities.length > 0 ? (
              <div className="rounded-xl border border-slate-200 bg-white p-4">
                <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
                  <ListChecks
                    className="h-3.5 w-3.5 text-slate-400"
                    aria-hidden="true"
                  />
                  <span>Responsibilities</span>
                </div>
                <ul className="mt-2.5 list-disc space-y-1.5 pl-5 text-sm text-slate-700">
                  {profile.responsibilities.map((item, idx) => (
                    <li key={`${idx}-${item.slice(0, 24)}`}>{item}</li>
                  ))}
                </ul>
              </div>
            ) : null}
          </div>
        )}
      </div>
        </>
      )}
    </section>
  );
}
