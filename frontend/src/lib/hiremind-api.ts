/**
 * Typed API functions for the HireMind AI recruitment workflow.
 */

import { apiRequest } from "@/lib/api-client";
import type {
  GeneratedJobPosting,
  JobDescriptionAnalyzeRequest,
  JobDescriptionProfile,
  JobPostingGenerateRequest,
  PlatformRecommendationRequest,
  PlatformRecommendationResponse,
} from "@/types/job";
import type {
  CandidateMatchingRequest,
  CandidateRankingResult,
} from "@/types/matching";
import type { ResumeProfile, ResumeUploadResponse } from "@/types/resume";

/**
 * Upload one or more PDF/DOCX resumes and return structured extraction results.
 * Endpoint: POST /api/v1/resumes/upload
 */
export async function uploadResumes(
  files: File[]
): Promise<ResumeUploadResponse> {
  const formData = new FormData();
  for (const file of files) {
    formData.append("files", file);
  }

  return apiRequest<ResumeUploadResponse>("/api/v1/resumes/upload", {
    method: "POST",
    formData,
  });
}

/**
 * Analyze a raw job description and return structured requirements.
 * Endpoint: POST /api/v1/jobs/analyze
 */
export async function analyzeJobDescription(
  jobDescription: string
): Promise<JobDescriptionProfile> {
  const payload: JobDescriptionAnalyzeRequest = {
    job_description: jobDescription,
  };

  return apiRequest<JobDescriptionProfile>("/api/v1/jobs/analyze", {
    method: "POST",
    body: payload,
  });
}

/**
 * Generate a structured job posting strictly from HR-supplied facts.
 * Endpoint: POST /api/v1/jobs/generate
 */
export async function generateJobPosting(
  payload: JobPostingGenerateRequest
): Promise<GeneratedJobPosting> {
  return apiRequest<GeneratedJobPosting>("/api/v1/jobs/generate", {
    method: "POST",
    body: payload,
  });
}

/**
 * Recommend ranked, explainable recruitment platforms for a role.
 * Endpoint: POST /api/v1/jobs/recommend-platforms
 */
export async function recommendPlatforms(
  payload: PlatformRecommendationRequest
): Promise<PlatformRecommendationResponse> {
  return apiRequest<PlatformRecommendationResponse>(
    "/api/v1/jobs/recommend-platforms",
    {
      method: "POST",
      body: payload,
    }
  );
}

/**
 * Match and rank structured candidate resumes against a structured job description.
 * Endpoint: POST /api/v1/matching/analyze
 */
export async function analyzeMatches(
  resumes: ResumeProfile[],
  jobDescription: JobDescriptionProfile
): Promise<CandidateRankingResult> {
  const payload: CandidateMatchingRequest = {
    resumes,
    job_description: jobDescription,
  };

  return apiRequest<CandidateRankingResult>("/api/v1/matching/analyze", {
    method: "POST",
    body: payload,
  });
}
