"""Endpoints for analyzing job descriptions into structured requirements."""

import logging

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field

from app.schemas.job_description import (
    GeneratedJobPosting,
    JobDescriptionProfile,
    JobPostingGenerateRequest,
    PlatformRecommendationRequest,
    PlatformRecommendationResponse,
)
from app.services.job_description_extractor import (
    GeminiAPIError,
    GeminiConfigurationError,
    GeminiExtractionError,
    GeminiInputError,
    GeminiResponseValidationError,
    GeminiTimeoutError,
    extract_job_description_profile,
    generate_job_posting,
)
from app.services.platform_recommender import recommend_platforms

logger = logging.getLogger(__name__)

router = APIRouter()

MAX_JOB_DESCRIPTION_LENGTH = 30_000


class JobDescriptionAnalyzeRequest(BaseModel):
    """Request payload for job description analysis."""

    model_config = ConfigDict(str_strip_whitespace=True)

    job_description: str = Field(
        ...,
        min_length=1,
        max_length=MAX_JOB_DESCRIPTION_LENGTH,
        description="Full job description text (1 to 30,000 characters after stripping whitespace).",
    )


@router.post(
    "/analyze",
    response_model=JobDescriptionProfile,
    status_code=status.HTTP_200_OK,
    summary="Analyze a job description and extract structured requirements",
)
async def analyze_job_description(
    payload: JobDescriptionAnalyzeRequest,
) -> JobDescriptionProfile:
    """Analyze a job description using Gemini and return a validated JobDescriptionProfile."""
    input_chars = len(payload.job_description)

    try:
        profile = await extract_job_description_profile(payload.job_description)

        # Log safe operational metadata only (never JD text or company details)
        logger.info(
            "Job description analyzed: input_chars=%d required_skills=%d preferred_skills=%d",
            input_chars,
            len(profile.required_skills),
            len(profile.preferred_skills),
        )
        return profile

    except GeminiInputError as exc:
        logger.warning(
            "Job description rejected: input_chars=%d error_type=%s",
            input_chars,
            type(exc).__name__,
        )
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Job description cannot be empty.",
        ) from None

    except GeminiConfigurationError as exc:
        logger.warning(
            "Job description analysis unavailable: input_chars=%d error_type=%s",
            input_chars,
            type(exc).__name__,
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI analysis service is not configured properly.",
        ) from None

    except GeminiTimeoutError as exc:
        logger.warning(
            "Job description analysis timed out: input_chars=%d error_type=%s",
            input_chars,
            type(exc).__name__,
        )
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="AI analysis timed out. Please try again.",
        ) from None

    except GeminiResponseValidationError as exc:
        logger.warning(
            "Job description analysis invalid AI response: input_chars=%d error_type=%s",
            input_chars,
            type(exc).__name__,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI analysis returned an invalid structured response.",
        ) from None

    except GeminiAPIError as exc:
        logger.warning(
            "Job description analysis API failure: input_chars=%d error_type=%s",
            input_chars,
            type(exc).__name__,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI analysis service encountered an error. Please try again later.",
        ) from None

    except GeminiExtractionError as exc:
        logger.warning(
            "Job description analysis extraction failure: input_chars=%d error_type=%s",
            input_chars,
            type(exc).__name__,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI analysis failed for this job description.",
        ) from None

    except Exception as exc:
        logger.warning(
            "Job description analysis unexpected failure: input_chars=%d error_type=%s",
            input_chars,
            type(exc).__name__,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while analyzing the job description.",
        ) from None


@router.post(
    "/generate",
    response_model=GeneratedJobPosting,
    status_code=status.HTTP_200_OK,
    summary="Generate a structured job posting from HR inputs",
)
async def generate_job_posting_endpoint(
    payload: JobPostingGenerateRequest,
) -> GeneratedJobPosting:
    """Generate a structured, validated job posting strictly from HR-supplied facts."""
    try:
        posting = await generate_job_posting(payload)
        logger.info(
            "Job posting generated: required_quals=%d preferred_quals=%d responsibilities=%d",
            len(posting.required_qualifications),
            len(posting.preferred_qualifications),
            len(posting.responsibilities),
        )
        return posting

    except GeminiInputError as exc:
        logger.warning("Job posting request rejected: error_type=%s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Job title is required to generate a job posting.",
        ) from None

    except GeminiConfigurationError as exc:
        logger.warning("Job posting generation unavailable: error_type=%s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI generation service is not configured properly.",
        ) from None

    except GeminiTimeoutError as exc:
        logger.warning("Job posting generation timed out: error_type=%s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="AI generation timed out. Please try again.",
        ) from None

    except GeminiResponseValidationError as exc:
        logger.warning("Job posting invalid AI response: error_type=%s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI generation returned an invalid structured response.",
        ) from None

    except GeminiAPIError as exc:
        logger.warning("Job posting generation API failure: error_type=%s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI generation service encountered an error. Please try again later.",
        ) from None

    except GeminiExtractionError as exc:
        logger.warning("Job posting generation failure: error_type=%s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI generation failed for this job posting.",
        ) from None

    except Exception as exc:
        logger.warning("Job posting unexpected failure: error_type=%s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while generating the job posting.",
        ) from None


@router.post(
    "/recommend-platforms",
    response_model=PlatformRecommendationResponse,
    status_code=status.HTTP_200_OK,
    summary="Recommend suitable recruitment platforms for a role",
)
async def recommend_platforms_endpoint(
    payload: PlatformRecommendationRequest,
) -> PlatformRecommendationResponse:
    """Return ranked, explainable recruitment platform recommendations without external API calls."""
    result = recommend_platforms(payload)
    logger.info(
        "Platform recommendations generated: total_platforms=%d",
        result.total_platforms,
    )
    return result
