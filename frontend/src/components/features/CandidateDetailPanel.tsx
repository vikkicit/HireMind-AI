"use client";

import {
  AlertTriangle,
  CheckCircle2,
  FileText,
  Info,
  MinusCircle,
  XCircle,
} from "lucide-react";

import type { CandidateMatchResult, SkillMatch } from "@/types/matching";

export type HrDecision = "shortlist" | "hold" | "reject";

interface CandidateDetailPanelProps {
  candidate: CandidateMatchResult;
  rank: number;
  resolvedFilename: string | null;
  identityAmbiguous: boolean;
  decision: HrDecision | null;
  onDecisionChange: (decision: HrDecision) => void;
}

function SkillMatchBadge({ matchType }: { matchType: SkillMatch["match_type"] }) {
  if (matchType === "exact") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-medium text-emerald-700 ring-1 ring-emerald-200">
        <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
        Exact
      </span>
    );
  }
  if (matchType === "related") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2.5 py-0.5 text-[11px] font-medium text-amber-700 ring-1 ring-amber-200">
        <MinusCircle className="h-3 w-3" aria-hidden="true" />
        Related
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-red-50 px-2.5 py-0.5 text-[11px] font-medium text-red-700 ring-1 ring-red-200">
      <XCircle className="h-3 w-3" aria-hidden="true" />
      Missing
    </span>
  );
}

export function CandidateDetailPanel({
  candidate,
  rank,
  resolvedFilename,
  identityAmbiguous,
  decision,
  onDecisionChange,
}: CandidateDetailPanelProps) {
  const decisionButtons: Array<{
    value: HrDecision;
    label: string;
    activeClass: string;
  }> = [
    {
      value: "shortlist",
      label: "Shortlist",
      activeClass: "bg-emerald-600 text-white ring-emerald-600",
    },
    {
      value: "hold",
      label: "Hold",
      activeClass: "bg-amber-500 text-white ring-amber-500",
    },
    {
      value: "reject",
      label: "Reject",
      activeClass: "bg-red-600 text-white ring-red-600",
    },
  ];

  return (
    <div className="space-y-5 border-t border-slate-200 bg-slate-50/60 p-4 sm:p-5">
      {/* Identity & HR decision bar */}
      <div className="flex flex-col justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 sm:flex-row sm:items-center">
        <div className="space-y-1 text-xs">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-semibold text-slate-900">
              Rank #{rank} Details
            </span>
            {resolvedFilename && !identityAmbiguous ? (
              <span className="inline-flex items-center gap-1 rounded-md bg-slate-100 px-2 py-0.5 font-medium text-slate-700">
                <FileText className="h-3 w-3 text-slate-400" aria-hidden="true" />
                {resolvedFilename}
              </span>
            ) : (
              <span className="inline-flex items-center gap-1 rounded-md bg-amber-50 px-2 py-0.5 font-medium text-amber-800 ring-1 ring-amber-200">
                <AlertTriangle className="h-3 w-3" aria-hidden="true" />
                Identity ambiguous (missing or duplicate name)
              </span>
            )}
          </div>
          <p className="text-[11px] text-slate-500">
            Session-only HR decision (not saved to a database).
          </p>
        </div>

        <div
          role="group"
          aria-label={`HR decision for rank ${rank}`}
          className="flex flex-wrap items-center gap-2"
        >
          {decisionButtons.map(({ value, label, activeClass }) => {
            const isActive = decision === value;
            return (
              <button
                key={value}
                type="button"
                onClick={() => onDecisionChange(value)}
                aria-pressed={isActive}
                className={`rounded-lg px-3 py-1.5 text-xs font-medium ring-1 transition-colors ${
                  isActive
                    ? activeClass
                    : "bg-white text-slate-700 ring-slate-200 hover:bg-slate-100"
                }`}
              >
                {label}
              </button>
            );
          })}
        </div>
      </div>

      {/* Overall explanation */}
      <div className="rounded-xl border border-slate-200 bg-white p-4">
        <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500">
          <Info className="h-3.5 w-3.5 text-slate-400" aria-hidden="true" />
          <span>Overall Explanation</span>
        </div>
        <p className="mt-2 text-sm leading-relaxed text-slate-700">
          {candidate.explanation}
        </p>
      </div>

      {/* Category score breakdown */}
      {candidate.category_scores.length > 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Category Scores
          </h4>
          <div className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-2">
            {candidate.category_scores.map((cat) => (
              <div
                key={cat.category}
                className="rounded-lg border border-slate-200 bg-slate-50/70 p-3"
              >
                <div className="flex items-center justify-between gap-2 text-xs">
                  <span className="font-semibold capitalize text-slate-900">
                    {cat.category.replace(/_/g, " ")}
                  </span>
                  <span className="font-medium text-slate-700">
                    {cat.score.toFixed(1)} / 100
                    <span className="ml-1.5 text-slate-400">
                      (w: {(cat.weight * 100).toFixed(0)}%)
                    </span>
                  </span>
                </div>
                <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-200">
                  <div
                    className="h-full rounded-full bg-indigo-600"
                    style={{ width: `${Math.min(Math.max(cat.score, 0), 100)}%` }}
                  />
                </div>
                <p className="mt-2 text-[11px] leading-relaxed text-slate-600">
                  {cat.explanation}
                </p>
              </div>
            ))}
          </div>
        </div>
      ) : null}

      {/* Skill matches */}
      <div className="rounded-xl border border-slate-200 bg-white p-4">
        <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
          Skill Matches ({candidate.skill_matches.length})
        </h4>
        {candidate.skill_matches.length > 0 ? (
          <div className="mt-3 overflow-x-auto">
            <table className="w-full min-w-[600px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-[11px] uppercase tracking-wide text-slate-500">
                  <th className="py-2 pr-3 font-medium">Required Skill</th>
                  <th className="py-2 pr-3 font-medium">Candidate Skill</th>
                  <th className="py-2 pr-3 font-medium">Match</th>
                  <th className="py-2 pr-3 font-medium">Score</th>
                  <th className="py-2 pr-3 font-medium">Evidence</th>
                  <th className="py-2 font-medium">Explanation</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {candidate.skill_matches.map((sm, idx) => (
                  <tr key={`${sm.required_skill}-${idx}`} className="align-top">
                    <td className="py-2.5 pr-3 font-medium text-slate-900">
                      {sm.required_skill}
                    </td>
                    <td className="py-2.5 pr-3 text-slate-700">
                      {sm.candidate_skill ?? "—"}
                    </td>
                    <td className="py-2.5 pr-3">
                      <SkillMatchBadge matchType={sm.match_type} />
                    </td>
                    <td className="py-2.5 pr-3 font-medium text-slate-800">
                      {sm.match_score.toFixed(0)}
                    </td>
                    <td className="max-w-[200px] py-2.5 pr-3 text-slate-600">
                      {sm.evidence ?? "—"}
                    </td>
                    <td className="py-2.5 text-slate-600">{sm.explanation}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="mt-2 text-xs text-slate-500">
            No JD skill matches were evaluated.
          </p>
        )}
      </div>

      {/* Strengths & Gaps */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <div className="rounded-xl border border-emerald-200 bg-emerald-50/30 p-4">
          <h4 className="text-xs font-semibold uppercase tracking-wide text-emerald-700">
            Strengths ({candidate.strengths.length})
          </h4>
          {candidate.strengths.length > 0 ? (
            <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-slate-700">
              {candidate.strengths.map((s, idx) => (
                <li key={`${idx}-${s.slice(0, 20)}`}>{s}</li>
              ))}
            </ul>
          ) : (
            <p className="mt-2 text-xs text-slate-500">None highlighted.</p>
          )}
        </div>

        <div className="rounded-xl border border-red-200 bg-red-50/30 p-4">
          <h4 className="text-xs font-semibold uppercase tracking-wide text-red-700">
            Gaps ({candidate.gaps.length})
          </h4>
          {candidate.gaps.length > 0 ? (
            <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-slate-700">
              {candidate.gaps.map((g, idx) => (
                <li key={`${idx}-${g.slice(0, 20)}`}>{g}</li>
              ))}
            </ul>
          ) : (
            <p className="mt-2 text-xs text-slate-500">No major gaps reported.</p>
          )}
        </div>
      </div>
    </div>
  );
}
