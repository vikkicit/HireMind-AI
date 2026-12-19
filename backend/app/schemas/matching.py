"""Structured Pydantic v2 schemas for explainable candidate-to-JD matching.

Design principles:
- Strictly role- and evidence-based: exclude protected characteristics and never
  use contact details as scoring inputs.
- Preserve clear explanations and supporting evidence for every skill match,
  category score, strength, and gap.
- Consistent with resume.py and job_description.py (whitespace stripping,
  ignoring unknown extra fields, independent list defaults via default_factory).
"""

from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class _BaseMatchingModel(BaseModel):
    """Shared Pydantic v2 configuration for candidate matching schemas."""

    model_config = ConfigDict(
        extra="ignore",
        str_strip_whitespace=True,
    )


class SkillMatch(_BaseMatchingModel):
    """Explainable match outcome for a single job requirement skill."""

    required_skill: str = Field(
        ...,
        min_length=1,
        description="Skill required or preferred by the job description.",
    )
    candidate_skill: Optional[str] = Field(
        default=None,
        description="Matched candidate skill name if an exact or related match was found; otherwise None.",
    )
    match_type: Literal["exact", "related", "missing"] = Field(
        ...,
        description="Match classification: 'exact', 'related', or 'missing'.",
    )
    match_score: float = Field(
        ...,
        ge=0,
        le=100,
        description="Normalized match score on a 0 to 100 scale.",
    )
    evidence: Optional[str] = Field(
        default=None,
        description="Supporting resume excerpt verifying the candidate's skill, if available.",
    )
    explanation: str = Field(
        ...,
        min_length=1,
        description="Human-readable reason explaining how the match type and score were determined.",
    )


class CategoryScore(_BaseMatchingModel):
    """Weighted score breakdown for a single evaluation category."""

    category: str = Field(
        ...,
        min_length=1,
        description="Evaluation category name (e.g., required_skills, preferred_skills, experience, education).",
    )
    weight: float = Field(
        ...,
        ge=0,
        le=1,
        description="Category weight as a fraction between 0 and 1.",
    )
    score: float = Field(
        ...,
        ge=0,
        le=100,
        description="Raw category score on a 0 to 100 scale.",
    )
    weighted_score: float = Field(
        ...,
        ge=0,
        le=100,
        description="Contribution of this category to the overall score (score * weight).",
    )
    explanation: str = Field(
        ...,
        min_length=1,
        description="Human-readable explanation summarizing how this category score was calculated.",
    )


class CandidateMatchResult(_BaseMatchingModel):
    """Explainable matching and scoring result for a single candidate."""

    candidate_name: Optional[str] = Field(
        default=None,
        description="Candidate display name if available (never used as a scoring input).",
    )
    overall_score: float = Field(
        ...,
        ge=0,
        le=100,
        description="Overall weighted candidate match score on a 0 to 100 scale.",
    )
    skill_matches: List[SkillMatch] = Field(
        default_factory=list,
        description="Per-skill matching breakdown including exact, related, and missing skills.",
    )
    category_scores: List[CategoryScore] = Field(
        default_factory=list,
        description="Category-level weighted score breakdown.",
    )
    strengths: List[str] = Field(
        default_factory=list,
        description="Key evidence-backed strengths identified against the job description.",
    )
    gaps: List[str] = Field(
        default_factory=list,
        description="Key missing or partially met requirements compared to the job description.",
    )
    explanation: str = Field(
        ...,
        min_length=1,
        description="Concise summary explaining the candidate's overall fit and score.",
    )
    review_recommended: bool = Field(
        default=True,
        description="Indicates whether human HR review is recommended before making a decision.",
    )


class CandidateRankingResult(_BaseMatchingModel):
    """Ranked list of candidates evaluated against a single job description."""

    job_title: Optional[str] = Field(
        default=None,
        description="Job title from the analyzed job description, if available.",
    )
    total_candidates: int = Field(
        ...,
        ge=0,
        description="Total number of candidates evaluated in this ranking result.",
    )
    ranked_candidates: List[CandidateMatchResult] = Field(
        default_factory=list,
        description="Candidates ordered by match score from highest to lowest.",
    )
