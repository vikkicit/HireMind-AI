"""Structured Pydantic v2 schemas for extracted resume information.

Design principles:
- Only capture job-relevant details explicitly present in a resume.
- Never invent or guess missing candidate information; keep fields optional.
- Never include or infer protected characteristics (such as age, gender,
  religion, caste, ethnicity, nationality, marital status, or disability).
- Preserve supporting resume evidence strings so future matching and scoring
  steps can explain why each skill or qualification was identified.
"""

from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class _BaseResumeModel(BaseModel):
    """Shared Pydantic v2 configuration for resume schema models."""

    model_config = ConfigDict(
        extra="ignore",
        str_strip_whitespace=True,
    )


class ContactInfo(_BaseResumeModel):
    """Candidate contact and public professional profile details."""

    name: Optional[str] = Field(
        default=None,
        description="Candidate's full name as written in the resume.",
    )
    email: Optional[str] = Field(
        default=None,
        description="Primary email address explicitly listed in the resume.",
    )
    phone: Optional[str] = Field(
        default=None,
        description="Phone number explicitly listed in the resume.",
    )
    location: Optional[str] = Field(
        default=None,
        description="City, state, or country listed in the resume (do not infer).",
    )
    linkedin_url: Optional[str] = Field(
        default=None,
        description="LinkedIn profile URL or handle if provided in the resume.",
    )
    github_url: Optional[str] = Field(
        default=None,
        description="GitHub profile URL or handle if provided in the resume.",
    )


class Education(_BaseResumeModel):
    """Academic qualification entry extracted from a resume."""

    institution: Optional[str] = Field(
        default=None,
        description="Name of the school, college, or university.",
    )
    degree: Optional[str] = Field(
        default=None,
        description="Degree or qualification title (e.g., B.Tech, M.S., B.Sc.).",
    )
    field_of_study: Optional[str] = Field(
        default=None,
        description="Major, specialization, or academic discipline.",
    )
    start_date: Optional[str] = Field(
        default=None,
        description="Start date or year as stated in the resume.",
    )
    end_date: Optional[str] = Field(
        default=None,
        description="Graduation/end date, year, or status (e.g., Expected 2027).",
    )
    cgpa_or_percentage: Optional[str] = Field(
        default=None,
        description="CGPA, GPA, or percentage exactly as stated in the resume.",
    )
    evidence: Optional[str] = Field(
        default=None,
        description="Short supporting excerpt from the resume verifying this entry.",
    )


class Experience(_BaseResumeModel):
    """Work, internship, or freelance experience entry extracted from a resume."""

    company: Optional[str] = Field(
        default=None,
        description="Employer or organization name.",
    )
    job_title: Optional[str] = Field(
        default=None,
        description="Role or designation held.",
    )
    employment_type: Optional[str] = Field(
        default=None,
        description="Employment type if stated (e.g., Full-time, Internship, Contract).",
    )
    location: Optional[str] = Field(
        default=None,
        description="Work location or mode if stated (e.g., Remote, Bengaluru).",
    )
    start_date: Optional[str] = Field(
        default=None,
        description="Start date as written in the resume.",
    )
    end_date: Optional[str] = Field(
        default=None,
        description="End date as written in the resume (e.g., Present, Mar 2025).",
    )
    description: Optional[str] = Field(
        default=None,
        description="Summary of responsibilities and key contributions.",
    )
    technologies: List[str] = Field(
        default_factory=list,
        description="Tools, frameworks, or technologies explicitly mentioned for this role.",
    )
    evidence: Optional[str] = Field(
        default=None,
        description="Short supporting excerpt from the resume verifying this role.",
    )


class Project(_BaseResumeModel):
    """Technical, academic, or domain project entry extracted from a resume."""

    name: Optional[str] = Field(
        default=None,
        description="Project title.",
    )
    description: Optional[str] = Field(
        default=None,
        description="Brief overview of what the project does and its purpose.",
    )
    technologies: List[str] = Field(
        default_factory=list,
        description="Technologies, libraries, or tools explicitly used in the project.",
    )
    role: Optional[str] = Field(
        default=None,
        description="Candidate's role in the project if explicitly stated.",
    )
    achievements: List[str] = Field(
        default_factory=list,
        description="Measurable outcomes or notable highlights stated for the project.",
    )
    evidence: Optional[str] = Field(
        default=None,
        description="Short supporting excerpt from the resume verifying this project.",
    )


class Certification(_BaseResumeModel):
    """Professional certification or license entry extracted from a resume."""

    name: Optional[str] = Field(
        default=None,
        description="Official certification or license name.",
    )
    issuing_organization: Optional[str] = Field(
        default=None,
        description="Organization that issued the certification.",
    )
    issue_date: Optional[str] = Field(
        default=None,
        description="Date or year the certification was issued, if stated.",
    )
    credential_url: Optional[str] = Field(
        default=None,
        description="Verification link or credential URL if provided.",
    )
    evidence: Optional[str] = Field(
        default=None,
        description="Short supporting excerpt from the resume verifying this credential.",
    )


class Skill(_BaseResumeModel):
    """Single skill entry with optional category, stated proficiency, and evidence."""

    name: str = Field(
        ...,
        min_length=1,
        description="Skill name as mentioned in the resume.",
    )
    category: Optional[str] = Field(
        default=None,
        description="Broad category (e.g., Language, Framework, Cloud, Tool, Domain, Soft Skill).",
    )
    proficiency: Optional[str] = Field(
        default=None,
        description="Proficiency level only if explicitly stated in the resume (do not infer).",
    )
    evidence: Optional[str] = Field(
        default=None,
        description="Short resume excerpt showing where or how this skill was demonstrated.",
    )


class ResumeProfile(_BaseResumeModel):
    """Complete structured representation of a candidate's resume.

    Excludes protected characteristics and defaults missing fields to None or
    empty lists so downstream AI extraction and API responses never fabricate data.
    """

    contact_info: ContactInfo = Field(
        default_factory=ContactInfo,
        description="Candidate contact information and public profile links.",
    )
    professional_summary: Optional[str] = Field(
        default=None,
        description="Professional summary or career objective stated in the resume.",
    )
    education: List[Education] = Field(
        default_factory=list,
        description="List of academic qualifications.",
    )
    experience: List[Experience] = Field(
        default_factory=list,
        description="List of work, internship, or freelance experiences.",
    )
    projects: List[Project] = Field(
        default_factory=list,
        description="List of notable projects.",
    )
    certifications: List[Certification] = Field(
        default_factory=list,
        description="List of certifications and professional licenses.",
    )
    skills: List[Skill] = Field(
        default_factory=list,
        description="List of identified skills with optional evidence.",
    )
    achievements: List[str] = Field(
        default_factory=list,
        description="General awards, honors, or notable achievements stated in the resume.",
    )
    total_years_of_experience: Optional[float] = Field(
        default=None,
        ge=0,
        description="Total years of relevant experience if explicitly available or reliable; otherwise None.",
    )
