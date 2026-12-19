"""Integration tests for POST /api/v1/resumes/upload with mocked Gemini extraction."""

import io
import unittest
from unittest.mock import AsyncMock, patch

import pymupdf
from docx import Document
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.resume import ContactInfo, ResumeProfile, Skill
from app.services.gemini_extractor import (
    GeminiAPIError,
    GeminiConfigurationError,
    GeminiInputError,
    GeminiResponseValidationError,
    GeminiTimeoutError,
)


def _make_pdf_bytes(text: str) -> bytes:
    """Create an in-memory PDF containing the provided text."""
    doc = pymupdf.open()
    page = doc.new_page()
    if text:
        page.insert_text((72, 72), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def _make_docx_bytes(paragraph_text: str, table_row: list[str] | None = None) -> bytes:
    """Create an in-memory DOCX with optional paragraph and table text."""
    doc = Document()
    if paragraph_text:
        doc.add_paragraph(paragraph_text)
    if table_row:
        table = doc.add_table(rows=1, cols=len(table_row))
        for idx, value in enumerate(table_row):
            table.cell(0, idx).text = value
    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def _sample_profile(name: str = "Test Candidate", skill: str = "Python") -> ResumeProfile:
    """Build a synthetic validated ResumeProfile for mocked tests."""
    return ResumeProfile(
        contact_info=ContactInfo(
            name=name,
            email="private-test@example.com",
            phone="+91-0000000000",
        ),
        skills=[Skill(name=skill, category="Language", evidence=f"Used {skill} in APIs.")],
    )


class TestResumeUploadIntegration(unittest.TestCase):
    """End-to-end endpoint tests covering parsing, Gemini integration, and errors."""

    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_valid_pdf_and_docx_upload_calls_gemini_and_returns_profiles(self) -> None:
        pdf_bytes = _make_pdf_bytes("SENSITIVE_PDF_TEXT Python FastAPI developer")
        docx_bytes = _make_docx_bytes(
            "SENSITIVE_DOCX_TEXT Backend Engineer",
            table_row=["Skill", "PostgreSQL"],
        )

        mock_extract = AsyncMock(
            side_effect=[
                _sample_profile("PDF Candidate", "Python"),
                _sample_profile("DOCX Candidate", "PostgreSQL"),
            ]
        )

        with patch(
            "app.api.v1.endpoints.resumes.extract_resume_profile",
            new=mock_extract,
        ), self.assertLogs("app.api.v1.endpoints.resumes", level="INFO") as captured:
            response = self.client.post(
                "/api/v1/resumes/upload",
                files=[
                    ("files", ("alice.pdf", pdf_bytes, "application/pdf")),
                    (
                        "files",
                        (
                            "bob.docx",
                            docx_bytes,
                            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        ),
                    ),
                ],
            )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["total_files"], 2)
        self.assertEqual(payload["successful_files"], 2)
        self.assertEqual(payload["failed_files"], 0)
        self.assertEqual(mock_extract.await_count, 2)

        first, second = payload["results"]
        self.assertTrue(first["success"])
        self.assertEqual(first["file_type"], "pdf")
        self.assertGreater(first["character_count"], 0)
        self.assertEqual(first["extracted_profile"]["contact_info"]["name"], "PDF Candidate")
        self.assertIsNone(first["error"])

        self.assertTrue(second["success"])
        self.assertEqual(second["file_type"], "docx")
        self.assertGreater(second["character_count"], 0)
        self.assertEqual(second["extracted_profile"]["skills"][0]["name"], "PostgreSQL")
        self.assertIsNone(second["error"])

        # Ensure extracted text and contact details are never logged
        logs = "\n".join(captured.output)
        self.assertNotIn("SENSITIVE_PDF_TEXT", logs)
        self.assertNotIn("SENSITIVE_DOCX_TEXT", logs)
        self.assertNotIn("private-test@example.com", logs)
        self.assertNotIn("+91-0000000000", logs)

    def test_empty_extracted_text_returns_per_file_error_without_calling_gemini(self) -> None:
        blank_pdf = _make_pdf_bytes("")
        mock_extract = AsyncMock()

        with patch(
            "app.api.v1.endpoints.resumes.extract_resume_profile",
            new=mock_extract,
        ):
            response = self.client.post(
                "/api/v1/resumes/upload",
                files=[("files", ("scanned.pdf", blank_pdf, "application/pdf"))],
            )

        self.assertEqual(response.status_code, 200)
        item = response.json()["results"][0]
        self.assertFalse(item["success"])
        self.assertEqual(item["character_count"], 0)
        self.assertIsNone(item["extracted_profile"])
        self.assertIn("No extractable text", item["error"])
        mock_extract.assert_not_awaited()

    def test_whitespace_only_parser_output_returns_per_file_error(self) -> None:
        pdf_bytes = _make_pdf_bytes("placeholder")
        mock_extract = AsyncMock()

        with patch(
            "app.api.v1.endpoints.resumes.extract_pdf_text",
            return_value="   \n\t  ",
        ), patch(
            "app.api.v1.endpoints.resumes.extract_resume_profile",
            new=mock_extract,
        ):
            response = self.client.post(
                "/api/v1/resumes/upload",
                files=[("files", ("blank_text.pdf", pdf_bytes, "application/pdf"))],
            )

        self.assertEqual(response.status_code, 200)
        item = response.json()["results"][0]
        self.assertFalse(item["success"])
        self.assertEqual(item["character_count"], 0)
        self.assertIsNone(item["extracted_profile"])
        self.assertEqual(item["error"], "No extractable text was found in the uploaded file.")
        mock_extract.assert_not_awaited()

    def test_invalid_files_are_rejected_independently(self) -> None:
        oversized_pdf = b"%PDF-1.4\n" + (b"0" * (10 * 1024 * 1024))
        mock_extract = AsyncMock()

        with patch(
            "app.api.v1.endpoints.resumes.extract_resume_profile",
            new=mock_extract,
        ):
            response = self.client.post(
                "/api/v1/resumes/upload",
                files=[
                    ("files", ("notes.txt", b"hello", "text/plain")),
                    ("files", ("empty.pdf", b"", "application/pdf")),
                    ("files", ("corrupt.pdf", b"not a real pdf", "application/pdf")),
                    ("files", ("corrupt.docx", b"not a real docx", "application/octet-stream")),
                    ("files", ("huge.pdf", oversized_pdf, "application/pdf")),
                ],
            )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["total_files"], 5)
        self.assertEqual(payload["successful_files"], 0)
        self.assertEqual(payload["failed_files"], 5)
        mock_extract.assert_not_awaited()

        errors = {item["filename"]: item["error"] for item in payload["results"]}
        self.assertIn("Unsupported file type", errors["notes.txt"])
        self.assertIn("empty", errors["empty.pdf"].lower())
        self.assertIn("Invalid PDF", errors["corrupt.pdf"])
        self.assertIn("Invalid DOCX", errors["corrupt.docx"])
        self.assertIn("10 MB", errors["huge.pdf"])

    def test_gemini_error_types_return_safe_messages(self) -> None:
        pdf_bytes = _make_pdf_bytes("Python developer resume content")
        cases = [
            (
                GeminiConfigurationError("GEMINI_API_KEY secret missing at backend/.env"),
                "AI extraction service is not configured properly.",
            ),
            (
                GeminiTimeoutError("Timed out after 30s"),
                "AI extraction timed out. Please try again.",
            ),
            (
                GeminiResponseValidationError("Invalid JSON"),
                "AI extraction returned an invalid structured response.",
            ),
            (
                GeminiAPIError("Upstream 500 internal trace"),
                "AI extraction service encountered an error. Please try again later.",
            ),
            (
                GeminiInputError("Empty input"),
                "No extractable text was found in the uploaded file.",
            ),
        ]

        for exc, expected_error in cases:
            with self.subTest(exc=type(exc).__name__):
                with patch(
                    "app.api.v1.endpoints.resumes.extract_resume_profile",
                    new=AsyncMock(side_effect=exc),
                ):
                    response = self.client.post(
                        "/api/v1/resumes/upload",
                        files=[("files", ("resume.pdf", pdf_bytes, "application/pdf"))],
                    )
                self.assertEqual(response.status_code, 200)
                item = response.json()["results"][0]
                self.assertFalse(item["success"])
                self.assertGreater(item["character_count"], 0)
                self.assertIsNone(item["extracted_profile"])
                self.assertEqual(item["error"], expected_error)
                self.assertNotIn("GEMINI_API_KEY", item["error"])
                self.assertNotIn("backend/.env", item["error"])

    def test_mixed_success_batch_continues_after_failures_and_runs_sequentially(self) -> None:
        pdf_one = _make_pdf_bytes("First valid resume")
        pdf_two = _make_pdf_bytes("Second valid resume failing AI")
        pdf_three = _make_pdf_bytes("Third valid resume")

        call_order: list[str] = []
        active_calls = 0
        max_concurrent = 0

        async def sequential_mock(text: str) -> ResumeProfile:
            nonlocal active_calls, max_concurrent
            active_calls += 1
            max_concurrent = max(max_concurrent, active_calls)
            try:
                if "First" in text:
                    call_order.append("first")
                    return _sample_profile("First Candidate", "Python")
                if "Second" in text:
                    call_order.append("second")
                    raise GeminiTimeoutError("timeout")
                call_order.append("third")
                return _sample_profile("Third Candidate", "SQL")
            finally:
                active_calls -= 1

        with patch(
            "app.api.v1.endpoints.resumes.extract_resume_profile",
            new=sequential_mock,
        ):
            response = self.client.post(
                "/api/v1/resumes/upload",
                files=[
                    ("files", ("one.pdf", pdf_one, "application/pdf")),
                    ("files", ("skip.txt", b"ignored", "text/plain")),
                    ("files", ("two.pdf", pdf_two, "application/pdf")),
                    ("files", ("three.pdf", pdf_three, "application/pdf")),
                ],
            )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["total_files"], 4)
        self.assertEqual(payload["successful_files"], 2)
        self.assertEqual(payload["failed_files"], 2)
        self.assertEqual(call_order, ["first", "second", "third"])
        self.assertEqual(max_concurrent, 1)

        by_name = {item["filename"]: item for item in payload["results"]}
        self.assertTrue(by_name["one.pdf"]["success"])
        self.assertFalse(by_name["skip.txt"]["success"])
        self.assertFalse(by_name["two.pdf"]["success"])
        self.assertTrue(by_name["three.pdf"]["success"])

    def test_batch_limit_over_20_files_returns_400(self) -> None:
        files = [
            ("files", (f"r{i}.pdf", b"%PDF-1.4\n", "application/pdf"))
            for i in range(21)
        ]
        response = self.client.post("/api/v1/resumes/upload", files=files)
        self.assertEqual(response.status_code, 400)
        self.assertIn("20", response.json()["detail"])

    def test_openapi_schema_remains_valid_3_0_3_with_binary_upload_and_profile(self) -> None:
        response = self.client.get("/openapi.json")
        self.assertEqual(response.status_code, 200)
        schema = response.json()
        self.assertEqual(schema["openapi"], "3.0.3")

        body_schema = schema["components"]["schemas"][
            "Body_upload_resumes_api_v1_resumes_upload_post"
        ]
        files_schema = body_schema["properties"]["files"]
        self.assertEqual(files_schema["type"], "array")
        self.assertEqual(files_schema["items"], {"type": "string", "format": "binary"})

        result_props = schema["components"]["schemas"]["ResumeExtractionResult"][
            "properties"
        ]
        for field in (
            "filename",
            "file_type",
            "character_count",
            "success",
            "extracted_profile",
            "error",
        ):
            self.assertIn(field, result_props)

        raw = response.text
        self.assertNotIn("contentMediaType", raw)
        self.assertNotIn('"type":"null"', raw.replace(" ", ""))


if __name__ == "__main__":
    unittest.main()
