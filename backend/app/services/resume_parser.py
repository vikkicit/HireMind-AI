"""Utilities for extracting plain text from PDF and DOCX resumes."""

import io
import zipfile

import pymupdf
from docx import Document
from docx.opc.exceptions import PackageNotFoundError


class ResumeParseError(Exception):
    """Raised when a resume file cannot be validated or parsed."""


def extract_pdf_text(file_bytes: bytes) -> str:
    """Extract combined plain text from all pages of a PDF file in memory."""
    if not file_bytes:
        raise ResumeParseError("The PDF file is empty.")

    # Check the PDF file header signature within the first 1024 bytes
    if b"%PDF-" not in file_bytes[:1024]:
        raise ResumeParseError(
            "Invalid PDF content. The file does not appear to be a real PDF document."
        )

    page_texts: list[str] = []

    try:
        with pymupdf.open(stream=file_bytes, filetype="pdf") as document:
            if document.needs_pass:
                raise ResumeParseError(
                    "The PDF file is password-protected and cannot be read."
                )

            for page in document:
                text = page.get_text("text").strip()
                if text:
                    page_texts.append(text)
    except ResumeParseError:
        raise
    except (pymupdf.FileDataError, RuntimeError, ValueError) as exc:
        raise ResumeParseError(
            "Unable to read PDF file. It may be corrupted or damaged."
        ) from exc
    except Exception as exc:
        raise ResumeParseError(
            "An unexpected error occurred while reading the PDF file."
        ) from exc

    combined_text = "\n\n".join(page_texts).strip()

    if not combined_text:
        raise ResumeParseError(
            "No extractable text was found in this PDF. "
            "It may be a scanned or image-based document (OCR is not enabled yet)."
        )

    return combined_text


def extract_docx_text(file_bytes: bytes) -> str:
    """Extract plain text from paragraphs and tables of a DOCX file in memory."""
    if not file_bytes:
        raise ResumeParseError("The DOCX file is empty.")

    # DOCX files are ZIP archives that must contain word/document.xml
    buffer = io.BytesIO(file_bytes)
    if not zipfile.is_zipfile(buffer):
        raise ResumeParseError(
            "Invalid DOCX content. The file does not appear to be a valid DOCX document."
        )

    buffer.seek(0)
    try:
        with zipfile.ZipFile(buffer, "r") as archive:
            if "word/document.xml" not in archive.namelist():
                raise ResumeParseError(
                    "Invalid DOCX structure. Missing required Word document content."
                )
    except ResumeParseError:
        raise
    except (zipfile.BadZipFile, OSError, ValueError) as exc:
        raise ResumeParseError(
            "Unable to read DOCX file. It may be corrupted or damaged."
        ) from exc

    parts: list[str] = []

    try:
        buffer.seek(0)
        document = Document(buffer)

        # 1. Extract body paragraphs
        for paragraph in document.paragraphs:
            text = paragraph.text.strip()
            if text:
                parts.append(text)

        # 2. Extract table content row by row (skipping duplicate merged cell references)
        for table in document.tables:
            for row in table.rows:
                seen_cells: set[int] = set()
                row_values: list[str] = []

                for cell in row.cells:
                    cell_id = id(cell._tc)
                    if cell_id in seen_cells:
                        continue
                    seen_cells.add(cell_id)

                    cell_text = cell.text.strip()
                    if cell_text:
                        row_values.append(cell_text)

                if row_values:
                    parts.append(" | ".join(row_values))
    except (PackageNotFoundError, zipfile.BadZipFile, KeyError, ValueError) as exc:
        raise ResumeParseError(
            "Unable to read DOCX file. It may be corrupted or damaged."
        ) from exc
    except Exception as exc:
        raise ResumeParseError(
            "An unexpected error occurred while reading the DOCX file."
        ) from exc

    combined_text = "\n".join(parts).strip()

    if not combined_text:
        raise ResumeParseError("No extractable text was found in this DOCX file.")

    return combined_text
