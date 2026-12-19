/**
 * TypeScript interfaces mirroring backend/app/schemas/job_description.py
 * and backend/app/api/v1/endpoints/jobs.py.
 */

export type JobSkillImportance = "required" | "preferred";

export interface JobSkill {
  name: string;
  category: string | null;
  importance: JobSkillImportance;
  evidence: string | null;
}

export interface JobEducation {
  qualification: string | null;
  field_of_study: string | null;
  minimum_requirement: string | null;
  evidence: string | null;
}

export interface JobExperience {
  minimum_years: number | null;
  maximum_years: number | null;
  description: string | null;
  evidence: string | null;
}

export interface JobDescriptionProfile {
  job_title: string | null;
  department: string | null;
  company_name: string | null;
  location: string | null;
  employment_type: string | null;
  seniority_level: string | null;
  job_summary: string | null;
  responsibilities: string[];
  required_skills: JobSkill[];
  preferred_skills: JobSkill[];
  education: JobEducation[];
  experience: JobExperience;
  certifications: string[];
  additional_requirements: string[];
}

export interface JobDescriptionAnalyzeRequest {
  job_description: string;
}

export interface JobPostingGenerateRequest {
  job_title: string;
  company?: string | null;
  location?: string | null;
  employment_type?: string | null;
  experience_level?: string | null;
  required_skills: string[];
  preferred_skills: string[];
  responsibilities: string[];
  additional_details?: string | null;
}

export interface GeneratedJobPosting {
  title: string;
  company: string | null;
  location: string | null;
  employment_type: string | null;
  experience_level: string | null;
  summary: string;
  responsibilities: string[];
  required_qualifications: string[];
  preferred_qualifications: string[];
  additional_information: string[];
  full_text: string;
}

export interface PlatformRecommendationRequest {
  job_title: string;
  location?: string | null;
  employment_type?: string | null;
  experience_level?: string | null;
  required_skills: string[];
  preferred_skills: string[];
}

export interface PlatformRecommendation {
  platform_name: string;
  recommendation_score: number;
  reasons: string[];
  suitable_audience: string;
  potential_limitations: string[];
}

export interface PlatformRecommendationResponse {
  job_title: string;
  total_platforms: number;
  recommendations: PlatformRecommendation[];
  disclaimer: string;
}
