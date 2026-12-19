"""Integration tests for POST /api/v1/jobs/analyze with mocked Gemini extraction."""

import unittest
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.main import app
from app.schemas.job_description import (
    JobDescriptionProfile,
    JobExperience,
    JobSkill,
)
from app.services.job_description_extractor import (
    GeminiAPIError,
    GeminiConfigurationError,
    GeminiInputError,
    GeminiResponseValidationError,
    GeminiTimeoutError,
)


def _sample_jd_profile() -> JobDescriptionProfile:
    """Build a synthetic validated JobDescriptionProfile for mocked API tests."""
    return JobDescriptionProfile(
        job_title="Supply Chain Analyst",
        company_name="Confidential Example Corp",
        location="Hybrid",
        employment_type="Full-time",
        required_skills=[
            JobSkill(
                name="SQL",
                category="Technical",
                importance="required",
                evidence="Strong SQL experience is required.",
            )
        ],
        preferred_skills=[
            JobSkill(
                name="Power BI",
                category="Tool",
                importance="preferred",
                evidence="Power BI dashboard experience is a plus.",
            )
        ],
        experience=JobExperience(
            minimum_years=2.0,
            maximum_years=4.0,
            description="2-4 years in analytics.",
            evidence="2-4 years of experience in analytics.",
        ),
    )


class TestJobsAnalyzeAPI(unittest.TestCase):
    """Endpoint tests for job description analysis, validation, and error mapping."""

    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_successful_job_description_analysis_strips_whitespace(self) -> None:
        mock_extract = AsyncMock(return_value=_sample_jd_profile())

        with patch(
            "app.api.v1.endpoints.jobs.extract_job_description_profile",
            new=mock_extract,
        ), self.assertLogs("app.api.v1.endpoints.jobs", level="INFO") as captured:
            response = self.client.post(
                "/api/v1/jobs/analyze",
                json={
                    "job_description": "   SECRET_JD_CONTENT Hiring a Supply Chain Analyst.   \n"
                },
            )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["job_title"], "Supply Chain Analyst")
        self.assertEqual(payload["required_skills"][0]["name"], "SQL")
        self.assertEqual(payload["preferred_skills"][0]["name"], "Power BI")
        mock_extract.assert_awaited_once_with(
            "SECRET_JD_CONTENT Hiring a Supply Chain Analyst."
        )

        # Ensure JD content and company name are never logged
        logs = "\n".join(captured.output)
        self.assertNotIn("SECRET_JD_CONTENT", logs)
        self.assertNotIn("Confidential Example Corp", logs)

    def test_empty_and_whitespace_only_inputs_return_422(self) -> None:
        mock_extract = AsyncMock()
        with patch(
            "app.api.v1.endpoints.jobs.extract_job_description_profile",
            new=mock_extract,
        ):
            for bad_value in ("", "   \n\t   "):
                with self.subTest(bad_value=repr(bad_value)):
                    response = self.client.post(
                        "/api/v1/jobs/analyze",
                        json={"job_description": bad_value},
                    )
                    self.assertEqual(response.status_code, 422)
        mock_extract.assert_not_awaited()

    def test_missing_request_field_returns_422(self) -> None:
        response = self.client.post("/api/v1/jobs/analyze", json={})
        self.assertEqual(response.status_code, 422)

    def test_input_exceeding_30000_characters_returns_422(self) -> None:
        mock_extract = AsyncMock()
        with patch(
            "app.api.v1.endpoints.jobs.extract_job_description_profile",
            new=mock_extract,
        ):
            response = self.client.post(
                "/api/v1/jobs/analyze",
                json={"job_description": "a" * 30_001},
            )
        self.assertEqual(response.status_code, 422)
        mock_extract.assert_not_awaited()

    def test_error_status_code_mappings_hide_internal_details(self) -> None:
        cases = [
            (
                GeminiInputError("empty internal"),
                422,
                "Job description cannot be empty.",
            ),
            (
                GeminiConfigurationError("GEMINI_API_KEY missing in backend/.env"),
                503,
                "AI analysis service is not configured properly.",
            ),
            (
                GeminiTimeoutError("Timed out after 30s"),
                504,
                "AI analysis timed out. Please try again.",
            ),
            (
                GeminiAPIError("Upstream 500 trace"),
                502,
                "AI analysis service encountered an error. Please try again later.",
            ),
            (
                GeminiResponseValidationError("Bad JSON at line 2"),
                502,
                "AI analysis returned an invalid structured response.",
            ),
            (
                RuntimeError("Secret traceback /internal/path"),
                500,
                "An unexpected error occurred while analyzing the job description.",
            ),
        ]

        for exc, expected_status, expected_detail in cases:
            with self.subTest(exc=type(exc).__name__):
                with patch(
                    "app.api.v1.endpoints.jobs.extract_job_description_profile",
                    new=AsyncMock(side_effect=exc),
                ):
                    response = self.client.post(
                        "/api/v1/jobs/analyze",
                        json={"job_description": "Hiring a data analyst with SQL."},
                    )
                self.assertEqual(response.status_code, expected_status)
                detail = response.json()["detail"]
                self.assertEqual(detail, expected_detail)
                self.assertNotIn("GEMINI_API_KEY", detail)
                self.assertNotIn("backend/.env", detail)
                self.assertNotIn("/internal/path", detail)
                self.assertNotIn("traceback", detail.lower())

    def test_docs_and_openapi_register_jobs_and_resumes_endpoints(self) -> None:
        docs_response = self.client.get("/docs")
        self.assertEqual(docs_response.status_code, 200)

        schema_response = self.client.get("/openapi.json")
        self.assertEqual(schema_response.status_code, 200)
        schema = schema_response.json()

        self.assertEqual(schema["openapi"], "3.0.3")
        self.assertIn("/api/v1/jobs/analyze", schema["paths"])
        self.assertIn("post", schema["paths"]["/api/v1/jobs/analyze"])
        self.assertEqual(
            schema["paths"]["/api/v1/jobs/analyze"]["post"]["tags"], ["Jobs"]
        )

        # Resume endpoint remains registered with binary upload schema
        self.assertIn("/api/v1/resumes/upload", schema["paths"])
        files_schema = schema["components"]["schemas"][
            "Body_upload_resumes_api_v1_resumes_upload_post"
        ]["properties"]["files"]
        self.assertEqual(files_schema["items"], {"type": "string", "format": "binary"})

    def test_resume_endpoint_still_handles_requests(self) -> None:
        response = self.client.post(
            "/api/v1/resumes/upload",
            files=[("files", ("notes.txt", b"hello", "text/plain"))],
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["total_files"], 1)
        self.assertEqual(payload["failed_files"], 1)
        self.assertFalse(payload["results"][0]["success"])


if __name__ == "__main__":
    unittest.main()
