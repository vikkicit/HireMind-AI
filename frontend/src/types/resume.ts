/**
 * TypeScript interfaces mirroring backend/app/schemas/resume.py
 * and backend/app/api/v1/endpoints/resumes.py.
 */

export interface ContactInfo {
  name: string | null;
  email: string | null;
  phone: string | null;
  location: string | null;
  linkedin_url: string | null;
  github_url: string | null;
}

export interface Education {
  institution: string | null;
  degree: string | null;
  field_of_study: string | null;
  start_date: string | null;
  end_date: string | null;
  cgpa_or_percentage: string | null;
  evidence: string | null;
}

export interface Experience {
  company: string | null;
  job_title: string | null;
  employment_type: string | null;
  location: string | null;
  start_date: string | null;
  end_date: string | null;
  description: string | null;
  technologies: string[];
  evidence: string | null;
}

export interface Project {
  name: string | null;
  description: string | null;
  technologies: string[];
  role: string | null;
  achievements: string[];
  evidence: string | null;
}

export interface Certification {
  name: string | null;
  issuing_organization: string | null;
  issue_date: string | null;
  credential_url: string | null;
  evidence: string | null;
}

export interface Skill {
  name: string;
  category: string | null;
  proficiency: string | null;
  evidence: string | null;
}

export interface ResumeProfile {
  contact_info: ContactInfo;
  professional_summary: string | null;
  education: Education[];
  experience: Experience[];
  projects: Project[];
  certifications: Certification[];
  skills: Skill[];
  achievements: string[];
  total_years_of_experience: number | null;
}

export interface ResumeExtractionResult {
  filename: string;
  file_type: string;
  character_count: number;
  success: boolean;
  extracted_profile: ResumeProfile | null;
  error: string | null;
}

export interface ResumeUploadResponse {
  total_files: number;
  successful_files: number;
  failed_files: number;
  results: ResumeExtractionResult[];
}
