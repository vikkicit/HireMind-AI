"""Structured Pydantic v2 schemas for analyzed job description information.

Design principles:
- Role- and industry-agnostic: never hardcode specific job roles or skill taxonomies.
- Only capture requirements explicitly stated in the job description.
- Never invent missing experience ranges, qualifications, certifications, or metadata.
- Exclude protected characteristics (such as age, gender, religion, caste, race,
  ethnicity, nationality, disability, or marital status) as evaluation criteria.
- Preserve short verbatim evidence snippets for future explainable matching.
"""

from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class _BaseJobDescriptionModel(BaseModel):
    """Shared Pydantic v2 configuration for job description schema models."""

    model_config = ConfigDict(
        extra="ignore",
        str_strip_whitespace=True,
    )


class JobSkill(_BaseJobDescriptionModel):
    """Single skill or competency extracted from a job description."""

    name: str = Field(
        ...,
        min_length=1,
        description="Skill, tool, domain knowledge, or competency name stated in the job description.",
    )
    category: Optional[str] = Field(
        default=None,
        description="Optional broad category inferred purely from context (e.g., Technical, Tool, Domain, Soft Skill).",
    )
    importance: Literal["required", "preferred"] = Field(
        ...,
        description="Whether the skill is explicitly required/must-have ('required') or preferred/nice-to-have ('preferred').",
    )
    evidence: Optional[str] = Field(
        default=None,
        description="Short verbatim snippet from the job description supporting this skill requirement.",
    )


class JobEducation(_BaseJobDescriptionModel):
    """Educational qualification requirement extracted from a job description."""

    qualification: Optional[str] = Field(
        default=None,
        description="Degree, diploma, or qualification level stated in the job description.",
    )
    field_of_study: Optional[str] = Field(
        default=None,
        description="Academic discipline or specialization, if explicitly stated.",
    )
    minimum_requirement: Optional[str] = Field(
        default=None,
        description="Minimum academic threshold or status if explicitly stated (e.g., completed, equivalent experience).",
    )
    evidence: Optional[str] = Field(
        default=None,
        description="Short verbatim snippet from the job description supporting this education requirement.",
    )


class JobExperience(_BaseJobDescriptionModel):
    """Work experience requirement extracted from a job description."""

    minimum_years: Optional[float] = Field(
        default=None,
        ge=0,
        description="Minimum years of experience only if explicitly stated numerically; otherwise None.",
    )
    maximum_years: Optional[float] = Field(
        default=None,
        ge=0,
        description="Maximum years of experience only if explicitly stated numerically; otherwise None.",
    )
    description: Optional[str] = Field(
        default=None,
        description="Qualitative description of expected experience (e.g., relevant background or scope).",
    )
    evidence: Optional[str] = Field(
        default=None,
        description="Short verbatim snippet from the job description supporting the experience requirement.",
    )

    @model_validator(mode="after")
    def _validate_year_range(self) -> "JobExperience":
        if (
            self.minimum_years is not None
            and self.maximum_years is not None
            and self.maximum_years < self.minimum_years
        ):
            raise ValueError("maximum_years cannot be less than minimum_years.")
        return self


class JobDescriptionProfile(_BaseJobDescriptionModel):
    """Complete structured representation of any job description.

    Defaults absent scalar fields to None and absent collections to empty lists
    so downstream extraction never fabricates requirements or company details.
    """

    job_title: Optional[str] = Field(
        default=None,
        description="Official job title explicitly stated in the job description.",
    )
    department: Optional[str] = Field(
        default=None,
        description="Team, function, or department explicitly stated in the job description.",
    )
    company_name: Optional[str] = Field(
        default=None,
        description="Hiring organization name if explicitly stated in the job description.",
    )
    location: Optional[str] = Field(
        default=None,
        description="Work location or work arrangement if stated (e.g., Remote, Hybrid, city).",
    )
    employment_type: Optional[str] = Field(
        default=None,
        description="Employment type if stated (e.g., Full-time, Part-time, Contract, Internship).",
    )
    seniority_level: Optional[str] = Field(
        default=None,
        description="Seniority level only if explicitly stated (do not infer if absent).",
    )
    job_summary: Optional[str] = Field(
        default=None,
        description="Concise summary of the role based strictly on the job description text.",
    )
    responsibilities: List[str] = Field(
        default_factory=list,
        description="Key duties and responsibilities stated in the job description.",
    )
    required_skills: List[JobSkill] = Field(
        default_factory=list,
        description="Must-have or mandatory skills (importance='required').",
    )
    preferred_skills: List[JobSkill] = Field(
        default_factory=list,
        description="Nice-to-have, bonus, or preferred skills (importance='preferred').",
    )
    education: List[JobEducation] = Field(
        default_factory=list,
        description="Explicit educational qualification requirements.",
    )
    experience: JobExperience = Field(
        default_factory=JobExperience,
        description="Explicit experience requirements; numeric bounds stay None when vague or absent.",
    )
    certifications: List[str] = Field(
        default_factory=list,
        description="Certifications or licenses explicitly mentioned in the job description.",
    )
    additional_requirements: List[str] = Field(
        default_factory=list,
        description="Other job-relevant requirements (e.g., travel, shift, language, authorization) excluding protected characteristics.",
    )


class JobPostingGenerateRequest(_BaseJobDescriptionModel):
    """Structured HR inputs for generating a professional job posting."""

    job_title: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Role title provided by HR.",
    )
    company: Optional[str] = Field(
        default=None,
        max_length=200,
        description="Hiring company name, if provided by HR.",
    )
    location: Optional[str] = Field(
        default=None,
        max_length=200,
        description="Work location or arrangement (e.g., Remote, Hybrid, City).",
    )
    employment_type: Optional[str] = Field(
        default=None,
        max_length=100,
        description="Employment type (e.g., Full-time, Part-time, Contract, Internship).",
    )
    experience_level: Optional[str] = Field(
        default=None,
        max_length=100,
        description="Experience level or range provided by HR.",
    )
    required_skills: List[str] = Field(
        default_factory=list,
        description="Must-have skills provided by HR.",
    )
    preferred_skills: List[str] = Field(
        default_factory=list,
        description="Nice-to-have skills provided by HR.",
    )
    responsibilities: List[str] = Field(
        default_factory=list,
        description="Key role responsibilities provided by HR.",
    )
    additional_details: Optional[str] = Field(
        default=None,
        max_length=5000,
        description="Any additional factual details provided by HR (no invented info).",
    )


class GeneratedJobPosting(_BaseJobDescriptionModel):
    """Validated structured job posting generated strictly from HR-supplied facts."""

    title: str = Field(..., min_length=1)
    company: Optional[str] = Field(default=None)
    location: Optional[str] = Field(default=None)
    employment_type: Optional[str] = Field(default=None)
    experience_level: Optional[str] = Field(default=None)
    summary: str = Field(..., min_length=1)
    responsibilities: List[str] = Field(default_factory=list)
    required_qualifications: List[str] = Field(default_factory=list)
    preferred_qualifications: List[str] = Field(default_factory=list)
    additional_information: List[str] = Field(default_factory=list)
    full_text: str = Field(
        ...,
        min_length=1,
        description="Complete formatted job posting text ready for editing and copying.",
    )


class PlatformRecommendationRequest(_BaseJobDescriptionModel):
    """Inputs for recommending suitable recruitment platforms for a role."""

    job_title: str = Field(..., min_length=1, max_length=200)
    location: Optional[str] = Field(default=None, max_length=200)
    employment_type: Optional[str] = Field(default=None, max_length=100)
    experience_level: Optional[str] = Field(default=None, max_length=100)
    required_skills: List[str] = Field(default_factory=list)
    preferred_skills: List[str] = Field(default_factory=list)


class PlatformRecommendation(_BaseJobDescriptionModel):
    """Single explainable recruitment platform recommendation."""

    platform_name: str = Field(..., min_length=1)
    recommendation_score: float = Field(..., ge=0.0, le=100.0)
    reasons: List[str] = Field(default_factory=list)
    suitable_audience: str = Field(..., min_length=1)
    potential_limitations: List[str] = Field(default_factory=list)


class PlatformRecommendationResponse(_BaseJobDescriptionModel):
    """Ranked list of explainable recruitment platform recommendations."""

    job_title: str = Field(..., min_length=1)
    total_platforms: int = Field(..., ge=0)
    recommendations: List[PlatformRecommendation] = Field(default_factory=list)
    disclaimer: str = Field(
        default=(
            "Recommendations are heuristic guidance based on role attributes only "
            "and do not reflect real-time platform reach, traffic, or hiring statistics."
        )
    )
