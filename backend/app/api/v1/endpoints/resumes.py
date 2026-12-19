"""Endpoints for uploading resumes, extracting text, and parsing structured profiles."""

import logging
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, File, HTTPException, UploadFile, status
from pydantic import BaseModel

from app.schemas.resume import ResumeProfile
from app.services.gemini_extractor import (
    GeminiAPIError,
    GeminiConfigurationError,
    GeminiExtractionError,
    GeminiInputError,
    GeminiResponseValidationError,
    GeminiTimeoutError,
    extract_resume_profile,
)
from app.services.resume_parser import (
    ResumeParseError,
    extract_docx_text,
    extract_pdf_text,
)

logger = logging.getLogger(__name__)

router = APIRouter()

MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB per file
MAX_BATCH_SIZE = 20  # Maximum files per upload request
ALLOWED_EXTENSIONS = {".pdf", ".docx"}


class ResumeExtractionResult(BaseModel):
    """Structured extraction outcome for a single uploaded resume."""

    filename: str
    file_type: str
    character_count: int = 0
    success: bool
    extracted_profile: Optional[ResumeProfile] = None
    error: Optional[str] = None


class ResumeUploadResponse(BaseModel):
    """Summary response returned after processing a batch of resumes."""

    total_files: int
    successful_files: int
    failed_files: int
    results: List[ResumeExtractionResult]


def _failed_result(
    *,
    filename: str,
    file_type: str,
    error: str,
    stage: str,
    character_count: int = 0,
    error_type: Optional[str] = None,
) -> ResumeExtractionResult:
    """Build a failed per-file result and log only safe operational metadata."""
    logger.warning(
        "Resume processing failed: filename=%s file_type=%s stage=%s character_count=%d error_type=%s",
        filename,
        file_type,
        stage,
        character_count,
        error_type or "ValidationError",
    )
    return ResumeExtractionResult(
        filename=filename,
        file_type=file_type,
        character_count=character_count,
        success=False,
        extracted_profile=None,
        error=error,
    )


async def _process_single_resume(upload_file: UploadFile) -> ResumeExtractionResult:
    """Validate, parse, and extract a structured ResumeProfile for one file in memory."""
    safe_filename = Path(upload_file.filename or "unnamed_file").name
    extension = Path(safe_filename).suffix.lower()
    file_type = extension.lstrip(".") if extension else "unknown"
    character_count = 0

    try:
        # 1. Validate file extension
        if extension not in ALLOWED_EXTENSIONS:
            return _failed_result(
                filename=safe_filename,
                file_type=file_type,
                stage="validation",
                error="Unsupported file type. Only PDF and DOCX files are allowed.",
                error_type="UnsupportedFileType",
            )

        # 2. Read file bytes safely in memory (1 byte over limit detects oversized files)
        file_bytes = await upload_file.read(MAX_FILE_SIZE_BYTES + 1)

        if len(file_bytes) == 0:
            return _failed_result(
                filename=safe_filename,
                file_type=file_type,
                stage="validation",
                error="The uploaded file is empty.",
                error_type="EmptyFile",
            )

        if len(file_bytes) > MAX_FILE_SIZE_BYTES:
            return _failed_result(
                filename=safe_filename,
                file_type=file_type,
                stage="validation",
                error="File exceeds the maximum allowed size of 10 MB.",
                error_type="FileTooLarge",
            )

        # 3. Extract plain text using the existing PDF/DOCX parser
        if extension == ".pdf":
            extracted_text = extract_pdf_text(file_bytes)
        else:
            extracted_text = extract_docx_text(file_bytes)

        if not extracted_text or not extracted_text.strip():
            return _failed_result(
                filename=safe_filename,
                file_type=file_type,
                stage="parse",
                error="No extractable text was found in the uploaded file.",
                error_type="EmptyExtractedText",
            )

        character_count = len(extracted_text)

        # 4. Extract structured ResumeProfile using Gemini (called sequentially per batch)
        profile = await extract_resume_profile(extracted_text)

        # Never log resume text, extracted profile contents, or personal details
        logger.info(
            "Resume processed: filename=%s file_type=%s success=True character_count=%d",
            safe_filename,
            file_type,
            character_count,
        )
        return ResumeExtractionResult(
            filename=safe_filename,
            file_type=file_type,
            character_count=character_count,
            success=True,
            extracted_profile=profile,
            error=None,
        )

    except ResumeParseError as exc:
        return _failed_result(
            filename=safe_filename,
            file_type=file_type,
            stage="parse",
            error=str(exc),
            error_type=type(exc).__name__,
        )

    except GeminiInputError as exc:
        return _failed_result(
            filename=safe_filename,
            file_type=file_type,
            stage="ai_extraction",
            character_count=character_count,
            error="No extractable text was found in the uploaded file.",
            error_type=type(exc).__name__,
        )

    except GeminiConfigurationError as exc:
        return _failed_result(
            filename=safe_filename,
            file_type=file_type,
            stage="ai_extraction",
            character_count=character_count,
            error="AI extraction service is not configured properly.",
            error_type=type(exc).__name__,
        )

    except GeminiTimeoutError as exc:
        return _failed_result(
            filename=safe_filename,
            file_type=file_type,
            stage="ai_extraction",
            character_count=character_count,
            error="AI extraction timed out. Please try again.",
            error_type=type(exc).__name__,
        )

    except GeminiResponseValidationError as exc:
        return _failed_result(
            filename=safe_filename,
            file_type=file_type,
            stage="ai_extraction",
            character_count=character_count,
            error="AI extraction returned an invalid structured response.",
            error_type=type(exc).__name__,
        )

    except GeminiAPIError as exc:
        return _failed_result(
            filename=safe_filename,
            file_type=file_type,
            stage="ai_extraction",
            character_count=character_count,
            error="AI extraction service encountered an error. Please try again later.",
            error_type=type(exc).__name__,
        )

    except GeminiExtractionError as exc:
        return _failed_result(
            filename=safe_filename,
            file_type=file_type,
            stage="ai_extraction",
            character_count=character_count,
            error="AI extraction failed for this file.",
            error_type=type(exc).__name__,
        )

    except Exception as exc:
        return _failed_result(
            filename=safe_filename,
            file_type=file_type,
            stage="unexpected",
            character_count=character_count,
            error="An unexpected error occurred while processing this file.",
            error_type=type(exc).__name__,
        )

    finally:
        await upload_file.close()


@router.post(
    "/upload",
    response_model=ResumeUploadResponse,
    status_code=status.HTTP_200_OK,
    summary="Upload multiple resumes and extract structured profiles",
)
async def upload_resumes(
    files: list[UploadFile] = File(
        ...,
        description="One or more PDF or DOCX resume files (max 20 files, 10 MB each).",
    ),
) -> ResumeUploadResponse:
    """Upload PDF/DOCX resumes, process sequentially in memory, and return structured profiles."""
    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please upload at least one PDF or DOCX file.",
        )

    if len(files) > MAX_BATCH_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Maximum batch size is {MAX_BATCH_SIZE} files per request.",
        )

    results: List[ResumeExtractionResult] = []
    for upload_file in files:
        results.append(await _process_single_resume(upload_file))

    successful_files = sum(1 for item in results if item.success)
    failed_files = len(results) - successful_files

    return ResumeUploadResponse(
        total_files=len(results),
        successful_files=successful_files,
        failed_files=failed_files,
        results=results,
    )
