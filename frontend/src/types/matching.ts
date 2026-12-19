/**
 * TypeScript interfaces mirroring backend/app/schemas/matching.py
 * and backend/app/api/v1/endpoints/matching.py.
 */

import type { JobDescriptionProfile } from "@/types/job";
import type { ResumeProfile } from "@/types/resume";

export type SkillMatchType = "exact" | "related" | "missing";

export interface SkillMatch {
  required_skill: string;
  candidate_skill: string | null;
  match_type: SkillMatchType;
  match_score: number;
  evidence: string | null;
  explanation: string;
}

export interface CategoryScore {
  category: string;
  weight: number;
  score: number;
  weighted_score: number;
  explanation: string;
}

export interface CandidateMatchResult {
  candidate_name: string | null;
  overall_score: number;
  skill_matches: SkillMatch[];
  category_scores: CategoryScore[];
  strengths: string[];
  gaps: string[];
  explanation: string;
  review_recommended: boolean;
}

export interface CandidateRankingResult {
  job_title: string | null;
  total_candidates: number;
  ranked_candidates: CandidateMatchResult[];
}

export interface CandidateMatchingRequest {
  resumes: ResumeProfile[];
  job_description: JobDescriptionProfile;
}
