"use client";

import { useMemo, useState } from "react";
import {
  AlertCircle,
  AlertTriangle,
  ChevronDown,
  ChevronUp,
  Loader2,
  Scale,
} from "lucide-react";

import {
  CandidateDetailPanel,
  type HrDecision,
} from "@/components/features/CandidateDetailPanel";
import type { UploadedResumeEntry } from "@/components/features/ResumeUploadPanel";
import { ApiError } from "@/lib/api-client";
import { analyzeMatches } from "@/lib/hiremind-api";
import type { JobDescriptionProfile } from "@/types/job";
import type { CandidateMatchResult, CandidateRankingResult } from "@/types/matching";

interface CandidateRankingPanelProps {
  jobProfile: JobDescriptionProfile | null;
  retainedResumes: UploadedResumeEntry[];
  rankingResult: CandidateRankingResult | null;
  isStale: boolean;
  decisions: Record<string, HrDecision>;
  onRankingComplete: (result: CandidateRankingResult) => void;
  onDecisionChange: (candidateKey: string, decision: HrDecision) => void;
}

interface ResolvedIdentity {
  key: string;
  filename: string | null;
  ambiguous: boolean;
}

function normalizeName(name: string | null): string {
  return (name ?? "").trim().toLowerCase();
}

function resolveCandidateIdentity(
  candidate: CandidateMatchResult,
  rankIndex: number,
  nameMap: Map<string, UploadedResumeEntry[]>
): ResolvedIdentity {
  const normName = normalizeName(candidate.candidate_name);
  if (normName.length > 0) {
    const matches = nameMap.get(normName) ?? [];
    if (matches.length === 1) {
      return {
        key: matches[0].id,
        filename: matches[0].filename,
        ambiguous: false,
      };
    }
  }

  return {
    key: `ambiguous::${rankIndex}::${normName || "unnamed"}::${candidate.overall_score}`,
    filename: null,
    ambiguous: true,
  };
}

function decisionBadgeLabel(decision: HrDecision | null): {
  label: string;
  className: string;
} | null {
  if (decision === "shortlist") {
    return {
      label: "Shortlisted",
      className: "bg-emerald-50 text-emerald-700 ring-emerald-200",
    };
  }
  if (decision === "hold") {
    return {
      label: "On Hold",
      className: "bg-amber-50 text-amber-700 ring-amber-200",
    };
  }
  if (decision === "reject") {
    return {
      label: "Rejected",
      className: "bg-red-50 text-red-700 ring-red-200",
    };
  }
  return null;
}

export function CandidateRankingPanel({
  jobProfile,
  retainedResumes,
  rankingResult,
  isStale,
  decisions,
  onRankingComplete,
  onDecisionChange,
}: CandidateRankingPanelProps) {
  const [isMatching, setIsMatching] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [expandedKey, setExpandedKey] = useState<string | null>(null);

  const canMatch =
    !isMatching && jobProfile !== null && retainedResumes.length > 0;

  const nameMap = useMemo(() => {
    const map = new Map<string, UploadedResumeEntry[]>();
    for (const entry of retainedResumes) {
      const key = normalizeName(entry.profile.contact_info.name);
      if (!key) {
        continue;
      }
      const list = map.get(key) ?? [];
      list.push(entry);
      map.set(key, list);
    }
    return map;
  }, [retainedResumes]);

  const handleMatch = async () => {
    if (!canMatch || !jobProfile) {
      return;
    }

    setIsMatching(true);
    setError(null);

    try {
      const resumes = retainedResumes.map((entry) => entry.profile);
      const result = await analyzeMatches(resumes, jobProfile);
      onRankingComplete(result);
      setExpandedKey(null);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError(
          "An unexpected error occurred while matching candidates. Please try again."
        );
      }
    } finally {
      setIsMatching(false);
    }
  };

  return (
    <section
      id="candidates"
      aria-labelledby="candidate-ranking-heading"
      className="scroll-mt-24 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs sm:p-8"
    >
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
        <div className="flex items-start gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
            <Scale className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <h2
              id="candidate-ranking-heading"
              className="text-base font-semibold tracking-tight text-slate-900 sm:text-lg"
            >
              Candidate Matching &amp; Ranking
            </h2>
            <p className="mt-0.5 text-sm text-slate-600">
              Evaluate retained candidate profiles against the analyzed job
              description with explainable backend scores.
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={handleMatch}
          disabled={!canMatch}
          className="inline-flex w-full shrink-0 items-center justify-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white shadow-xs transition-colors hover:bg-indigo-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 disabled:cursor-not-allowed disabled:bg-slate-300 disabled:text-slate-500 sm:w-auto"
        >
          {isMatching ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              <span>Matching Candidates...</span>
            </>
          ) : (
            <>
              <Scale className="h-4 w-4" aria-hidden="true" />
              <span>Match &amp; Rank Candidates</span>
            </>
          )}
        </button>
      </div>

      {/* Prerequisite helper */}
      {!jobProfile || retainedResumes.length === 0 ? (
        <div className="mt-5 rounded-xl border border-dashed border-slate-200 bg-slate-50/70 px-4 py-8 text-center">
          <p className="text-sm font-medium text-slate-700">
            Complete the steps above to enable matching
          </p>
          <p className="mt-1 text-xs text-slate-500">
            {!jobProfile && retainedResumes.length === 0
              ? "Analyze a job description and upload at least one valid resume."
              : !jobProfile
              ? "Analyze a job description above to continue."
              : "Upload and extract at least one valid resume above to continue."}
          </p>
        </div>
      ) : null}

      {/* Stale warning */}
      {rankingResult && isStale ? (
        <div
          role="status"
          className="mt-4 flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-800"
        >
          <AlertTriangle
            className="mt-0.5 h-4 w-4 shrink-0 text-amber-600"
            aria-hidden="true"
          />
          <span>
            The job description or uploaded resume list changed since this
            ranking was generated. These results are <strong>outdated</strong>
            —click <strong>Match &amp; Rank Candidates</strong> to refresh.
          </span>
        </div>
      ) : null}

      {/* Error banner */}
      {error ? (
        <div
          role="alert"
          className="mt-4 flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
        >
          <AlertCircle
            className="mt-0.5 h-4 w-4 shrink-0 text-red-600"
            aria-hidden="true"
          />
          <span>{error}</span>
        </div>
      ) : null}

      {/* Ranking list */}
      {rankingResult ? (
        <div className="mt-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-600">
            <span>
              Role:{" "}
              <strong className="text-slate-900">
                {rankingResult.job_title ?? "Untitled Role"}
              </strong>{" "}
              · Evaluated:{" "}
              <strong className="text-slate-900">
                {rankingResult.total_candidates}
              </strong>
            </span>
            <span className="text-[11px] text-slate-500">
              Decisions are session-only and not persisted.
            </span>
          </div>

          <div className="space-y-3">
            {rankingResult.ranked_candidates.map((candidate, idx) => {
              const rank = idx + 1;
              const identity = resolveCandidateIdentity(candidate, idx, nameMap);
              const isExpanded = expandedKey === identity.key;
              const decision = decisions[identity.key] ?? null;
              const badge = decisionBadgeLabel(decision);

              return (
                <article
                  key={identity.key}
                  className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-2xs"
                >
                  <button
                    type="button"
                    onClick={() =>
                      setExpandedKey(isExpanded ? null : identity.key)
                    }
                    aria-expanded={isExpanded}
                    className="flex w-full flex-col gap-3 p-4 text-left transition-colors hover:bg-slate-50 sm:flex-row sm:items-center sm:justify-between"
                  >
                    <div className="flex min-w-0 items-start gap-3">
                      <span className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-slate-100 text-xs font-semibold text-slate-700">
                        #{rank}
                      </span>
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <h3 className="truncate text-sm font-semibold text-slate-900">
                            {candidate.candidate_name ?? "Unnamed Candidate"}
                          </h3>
                          {candidate.review_recommended ? (
                            <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2 py-0.5 text-[11px] font-medium text-amber-700 ring-1 ring-amber-200">
                              <AlertTriangle
                                className="h-3 w-3"
                                aria-hidden="true"
                              />
                              Review recommended
                            </span>
                          ) : null}
                          {badge ? (
                            <span
                              className={`inline-flex items-center rounded-full px-2 py-0.5 text-[11px] font-medium ring-1 ${badge.className}`}
                            >
                              {badge.label}
                            </span>
                          ) : null}
                        </div>
                        <p className="mt-1 line-clamp-2 text-xs text-slate-600">
                          {candidate.explanation}
                        </p>
                      </div>
                    </div>

                    <div className="flex shrink-0 items-center gap-4 self-end sm:self-center">
                      <div className="text-right">
                        <p className="text-[11px] uppercase tracking-wide text-slate-500">
                          Score
                        </p>
                        <p className="text-lg font-semibold text-indigo-700">
                          {candidate.overall_score.toFixed(1)}
                          <span className="text-xs font-normal text-slate-400">
                            /100
                          </span>
                        </p>
                      </div>
                      {isExpanded ? (
                        <ChevronUp
                          className="h-4 w-4 text-slate-400"
                          aria-hidden="true"
                        />
                      ) : (
                        <ChevronDown
                          className="h-4 w-4 text-slate-400"
                          aria-hidden="true"
                        />
                      )}
                    </div>
                  </button>

                  {isExpanded ? (
                    <CandidateDetailPanel
                      candidate={candidate}
                      rank={rank}
                      resolvedFilename={identity.filename}
                      identityAmbiguous={identity.ambiguous}
                      decision={decision}
                      onDecisionChange={(nextDecision) =>
                        onDecisionChange(identity.key, nextDecision)
                      }
                    />
                  ) : null}
                </article>
              );
            })}
          </div>
        </div>
      ) : jobProfile && retainedResumes.length > 0 ? (
        <div className="mt-5 rounded-xl border border-dashed border-slate-200 bg-slate-50/70 px-4 py-8 text-center">
          <p className="text-sm font-medium text-slate-700">
            Ready to match {retainedResumes.length} candidate profile
            {retainedResumes.length === 1 ? "" : "s"}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Click <strong>Match &amp; Rank Candidates</strong> to compute
            explainable rankings.
          </p>
        </div>
      ) : null}
    </section>
  );
}
