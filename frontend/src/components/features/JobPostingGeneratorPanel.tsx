"use client";

import { useState } from "react";
import {
  AlertCircle,
  Check,
  Copy,
  Loader2,
  Sparkles,
} from "lucide-react";

import { ApiError } from "@/lib/api-client";
import { generateJobPosting, recommendPlatforms } from "@/lib/hiremind-api";
import type {
  GeneratedJobPosting,
  PlatformRecommendationResponse,
} from "@/types/job";

function parseList(raw: string): string[] {
  return raw
    .split(/[\n,]/)
    .map((item) => item.trim())
    .filter(Boolean);
}

function parseLines(raw: string): string[] {
  return raw
    .split("\n")
    .map((item) => item.replace(/^[-*•]\s*/, "").trim())
    .filter(Boolean);
}

export function JobPostingGeneratorPanel() {
  const [jobTitle, setJobTitle] = useState("");
  const [company, setCompany] = useState("");
  const [location, setLocation] = useState("");
  const [employmentType, setEmploymentType] = useState("");
  const [experienceLevel, setExperienceLevel] = useState("");
  const [requiredSkills, setRequiredSkills] = useState("");
  const [preferredSkills, setPreferredSkills] = useState("");
  const [responsibilities, setResponsibilities] = useState("");
  const [additionalDetails, setAdditionalDetails] = useState("");

  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [posting, setPosting] = useState<GeneratedJobPosting | null>(null);
  const [editableText, setEditableText] = useState("");
  const [copied, setCopied] = useState(false);

  const [recommendations, setRecommendations] =
    useState<PlatformRecommendationResponse | null>(null);
  const [isRecommending, setIsRecommending] = useState(false);
  const [recError, setRecError] = useState<string | null>(null);

  const canSubmit = !isLoading && jobTitle.trim().length > 0;

  const handleGenerate = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!jobTitle.trim()) {
      setError("Job title is required.");
      return;
    }

    setIsLoading(true);
    setError(null);
    setCopied(false);

    try {
      const result = await generateJobPosting({
        job_title: jobTitle.trim(),
        company: company.trim() || null,
        location: location.trim() || null,
        employment_type: employmentType.trim() || null,
        experience_level: experienceLevel.trim() || null,
        required_skills: parseList(requiredSkills),
        preferred_skills: parseList(preferredSkills),
        responsibilities: parseLines(responsibilities),
        additional_details: additionalDetails.trim() || null,
      });
      setPosting(result);
      setEditableText(result.full_text);

      // Automatically fetch platform recommendations after job posting generation
      setIsRecommending(true);
      setRecError(null);
      try {
        const recResult = await recommendPlatforms({
          job_title: result.title || jobTitle.trim(),
          location: result.location ?? (location.trim() || null),
          employment_type:
            result.employment_type ?? (employmentType.trim() || null),
          experience_level:
            result.experience_level ?? (experienceLevel.trim() || null),
          required_skills: parseList(requiredSkills),
          preferred_skills: parseList(preferredSkills),
        });
        setRecommendations(recResult);
      } catch (recErr) {
        setRecommendations(null);
        setRecError(
          recErr instanceof ApiError
            ? recErr.message
            : "Could not load recruitment platform recommendations."
        );
      } finally {
        setIsRecommending(false);
      }
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError(
          "An unexpected error occurred while generating the job posting. Please try again."
        );
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleCopy = async () => {
    if (!editableText.trim()) return;
    try {
      await navigator.clipboard.writeText(editableText);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      setError("Unable to copy to clipboard. Please copy the text manually.");
    }
  };

  return (
    <div className="mt-6 space-y-6">
      <form onSubmit={handleGenerate} className="space-y-4" noValidate>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label
              htmlFor="gen-job-title"
              className="mb-1 block text-xs font-medium text-slate-700"
            >
              Job Title <span className="text-red-500">*</span>
            </label>
            <input
              id="gen-job-title"
              type="text"
              value={jobTitle}
              onChange={(e) => setJobTitle(e.target.value)}
              disabled={isLoading}
              placeholder="e.g., AI/ML Engineer"
              className="w-full rounded-xl border border-slate-200 bg-slate-50/50 px-3.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-100 disabled:opacity-60"
            />
          </div>
          <div>
            <label
              htmlFor="gen-company"
              className="mb-1 block text-xs font-medium text-slate-700"
            >
              Company
            </label>
            <input
              id="gen-company"
              type="text"
              value={company}
              onChange={(e) => setCompany(e.target.value)}
              disabled={isLoading}
              placeholder="e.g., HireMind Labs"
              className="w-full rounded-xl border border-slate-200 bg-slate-50/50 px-3.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-100 disabled:opacity-60"
            />
          </div>
          <div>
            <label
              htmlFor="gen-location"
              className="mb-1 block text-xs font-medium text-slate-700"
            >
              Location
            </label>
            <input
              id="gen-location"
              type="text"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              disabled={isLoading}
              placeholder="e.g., Remote / Bengaluru"
              className="w-full rounded-xl border border-slate-200 bg-slate-50/50 px-3.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-100 disabled:opacity-60"
            />
          </div>
          <div>
            <label
              htmlFor="gen-employment-type"
              className="mb-1 block text-xs font-medium text-slate-700"
            >
              Employment Type
            </label>
            <input
              id="gen-employment-type"
              type="text"
              value={employmentType}
              onChange={(e) => setEmploymentType(e.target.value)}
              disabled={isLoading}
              placeholder="e.g., Full-time"
              className="w-full rounded-xl border border-slate-200 bg-slate-50/50 px-3.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-100 disabled:opacity-60"
            />
          </div>
          <div className="sm:col-span-2">
            <label
              htmlFor="gen-experience-level"
              className="mb-1 block text-xs font-medium text-slate-700"
            >
              Experience Level
            </label>
            <input
              id="gen-experience-level"
              type="text"
              value={experienceLevel}
              onChange={(e) => setExperienceLevel(e.target.value)}
              disabled={isLoading}
              placeholder="e.g., Entry-level / 2–4 years"
              className="w-full rounded-xl border border-slate-200 bg-slate-50/50 px-3.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-100 disabled:opacity-60"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label
              htmlFor="gen-required-skills"
              className="mb-1 block text-xs font-medium text-slate-700"
            >
              Required Skills (comma or line separated)
            </label>
            <textarea
              id="gen-required-skills"
              value={requiredSkills}
              onChange={(e) => setRequiredSkills(e.target.value)}
              disabled={isLoading}
              rows={3}
              placeholder="Python, PyTorch or TensorFlow, SQL"
              className="w-full resize-y rounded-xl border border-slate-200 bg-slate-50/50 px-3.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-100 disabled:opacity-60"
            />
          </div>
          <div>
            <label
              htmlFor="gen-preferred-skills"
              className="mb-1 block text-xs font-medium text-slate-700"
            >
              Preferred Skills (comma or line separated)
            </label>
            <textarea
              id="gen-preferred-skills"
              value={preferredSkills}
              onChange={(e) => setPreferredSkills(e.target.value)}
              disabled={isLoading}
              rows={3}
              placeholder="Docker, FastAPI, RAG"
              className="w-full resize-y rounded-xl border border-slate-200 bg-slate-50/50 px-3.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-100 disabled:opacity-60"
            />
          </div>
        </div>

        <div>
          <label
            htmlFor="gen-responsibilities"
            className="mb-1 block text-xs font-medium text-slate-700"
          >
            Key Responsibilities (one per line)
          </label>
          <textarea
            id="gen-responsibilities"
            value={responsibilities}
            onChange={(e) => setResponsibilities(e.target.value)}
            disabled={isLoading}
            rows={3}
            placeholder={"Design and train ML models\nBuild APIs for model inference"}
            className="w-full resize-y rounded-xl border border-slate-200 bg-slate-50/50 px-3.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-100 disabled:opacity-60"
          />
        </div>

        <div>
          <label
            htmlFor="gen-additional"
            className="mb-1 block text-xs font-medium text-slate-700"
          >
            Additional Details (optional)
          </label>
          <textarea
            id="gen-additional"
            value={additionalDetails}
            onChange={(e) => setAdditionalDetails(e.target.value)}
            disabled={isLoading}
            rows={2}
            placeholder="Only include confirmed details. Unspecified salary/benefits will never be invented."
            className="w-full resize-y rounded-xl border border-slate-200 bg-slate-50/50 px-3.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-100 disabled:opacity-60"
          />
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

        <div className="flex items-center justify-end">
          <button
            type="submit"
            disabled={!canSubmit}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white shadow-xs transition-colors hover:bg-indigo-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 disabled:cursor-not-allowed disabled:bg-slate-300 disabled:text-slate-500 sm:w-auto"
          >
            {isLoading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                <span>Generating Job Posting...</span>
              </>
            ) : (
              <>
                <Sparkles className="h-4 w-4" aria-hidden="true" />
                <span>Generate Job Posting</span>
              </>
            )}
          </button>
        </div>
      </form>

      {posting ? (
        <div className="space-y-3 border-t border-slate-200 pt-6">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-slate-900">
              Generated Job Posting (Editable)
            </h3>
            <button
              type="button"
              onClick={handleCopy}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              {copied ? (
                <>
                  <Check className="h-3.5 w-3.5 text-emerald-600" aria-hidden="true" />
                  <span className="text-emerald-700">Copied</span>
                </>
              ) : (
                <>
                  <Copy className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>Copy to Clipboard</span>
                </>
              )}
            </button>
          </div>
          <textarea
            aria-label="Editable generated job posting"
            value={editableText}
            onChange={(e) => setEditableText(e.target.value)}
            rows={14}
            className="w-full resize-y rounded-xl border border-slate-200 bg-slate-50/50 px-4 py-3 text-sm leading-relaxed text-slate-900 focus:border-indigo-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-100"
          />

          {/* Recruitment Platform Recommendations */}
          <div className="space-y-3 border-t border-slate-200 pt-5">
            <h4 className="text-sm font-semibold text-slate-900">
              Recommended Recruitment Platforms
            </h4>

            {isRecommending ? (
              <div className="flex items-center gap-2 rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-xs text-slate-600">
                <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                <span>Evaluating suitable platforms...</span>
              </div>
            ) : recError ? (
              <div
                role="alert"
                className="flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-xs text-red-700"
              >
                <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                <span>{recError}</span>
              </div>
            ) : recommendations && recommendations.recommendations.length > 0 ? (
              <div className="space-y-3">
                <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                  {recommendations.recommendations.map((rec) => (
                    <div
                      key={rec.platform_name}
                      className="rounded-xl border border-slate-200 bg-white p-4"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-sm font-semibold text-slate-900">
                          {rec.platform_name}
                        </span>
                        <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-semibold text-indigo-700">
                          {rec.recommendation_score.toFixed(0)} / 100
                        </span>
                      </div>
                      <p className="mt-1.5 text-xs text-slate-600">
                        <span className="font-medium text-slate-700">Audience:</span>{" "}
                        {rec.suitable_audience}
                      </p>
                      {rec.reasons.length > 0 ? (
                        <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-slate-600">
                          {rec.reasons.map((reason, idx) => (
                            <li key={`${rec.platform_name}-r-${idx}`}>{reason}</li>
                          ))}
                        </ul>
                      ) : null}
                      {rec.potential_limitations.length > 0 ? (
                        <p className="mt-2 text-xs text-amber-700">
                          <span className="font-medium">Limitations:</span>{" "}
                          {rec.potential_limitations.join(" ")}
                        </p>
                      ) : null}
                    </div>
                  ))}
                </div>
                <p className="text-xs text-slate-500">
                  {recommendations.disclaimer}
                </p>
              </div>
            ) : (
              <p className="rounded-xl border border-dashed border-slate-200 bg-slate-50 px-4 py-4 text-xs text-slate-500">
                No platform recommendations available yet.
              </p>
            )}
          </div>
        </div>
      ) : null}
    </div>
  );
}
