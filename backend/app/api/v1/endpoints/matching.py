"""Endpoints for matching and ranking candidate profiles against a job description."""

import logging
from typing import List

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field

from app.schemas.job_description import JobDescriptionProfile
from app.schemas.matching import CandidateRankingResult
from app.schemas.resume import ResumeProfile
from app.services.candidate_matcher import rank_candidates

logger = logging.getLogger(__name__)

router = APIRouter()

MIN_RESUMES = 1
MAX_RESUMES = 20


class CandidateMatchingRequest(BaseModel):
    """Request payload for ranking candidate profiles against a job description."""

    model_config = ConfigDict(
        extra="ignore",
        str_strip_whitespace=True,
    )

    resumes: List[ResumeProfile] = Field(
        ...,
        min_length=MIN_RESUMES,
        max_length=MAX_RESUMES,
        description="List of 1 to 20 structured candidate ResumeProfile objects.",
    )
    job_description: JobDescriptionProfile = Field(
        ...,
        description="Structured JobDescriptionProfile to evaluate candidates against.",
    )


@router.post(
    "/analyze",
    response_model=CandidateRankingResult,
    status_code=status.HTTP_200_OK,
    summary="Match and rank candidate profiles against a job description",
)
def analyze_candidate_matches(
    payload: CandidateMatchingRequest,
) -> CandidateRankingResult:
    """Evaluate and rank 1 to 20 ResumeProfiles against a JobDescriptionProfile."""
    resume_count = len(payload.resumes)
    required_skill_count = len(payload.job_description.required_skills)
    preferred_skill_count = len(payload.job_description.preferred_skills)

    try:
        ranking = rank_candidates(payload.resumes, payload.job_description)

        # Log safe operational metadata only (never candidate names, contact info, or resume text)
        logger.info(
            "Candidate matching completed: resume_count=%d required_skills=%d preferred_skills=%d total_candidates=%d",
            resume_count,
            required_skill_count,
            preferred_skill_count,
            ranking.total_candidates,
        )
        return ranking

    except ValueError as exc:
        logger.warning(
            "Candidate matching validation failed: resume_count=%d error_type=%s",
            resume_count,
            type(exc).__name__,
        )
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Invalid matching request parameters.",
        ) from None

    except Exception as exc:
        logger.warning(
            "Candidate matching unexpected failure: resume_count=%d error_type=%s",
            resume_count,
            type(exc).__name__,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while matching candidates.",
        ) from None
