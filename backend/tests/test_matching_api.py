"""Integration tests for POST /api/v1/matching/analyze."""

import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app


def _sample_jd() -> dict:
    return {
        "job_title": "Backend Engineer",
        "required_skills": [
            {"name": "Python", "importance": "required"},
            {"name": "PostgreSQL", "importance": "required"},
        ],
        "preferred_skills": [
            {"name": "Docker", "importance": "preferred"},
        ],
        "experience": {"minimum_years": 2.0},
    }


def _strong_resume() -> dict:
    return {
        "contact_info": {
            "name": "PRIVATE_CANDIDATE_STRONG",
            "email": "strong@example.com",
            "phone": "+91-9000000001",
        },
        "skills": [
            {"name": "Python", "evidence": "Built APIs in Python"},
            {"name": "PostgreSQL", "evidence": "Designed PostgreSQL schemas"},
            {"name": "Docker", "evidence": "Containerized services with Docker"},
        ],
        "total_years_of_experience": 3.0,
    }


def _partial_resume() -> dict:
    return {
        "contact_info": {
            "name": "PRIVATE_CANDIDATE_PARTIAL",
            "email": "partial@example.com",
            "phone": "+91-9000000002",
        },
        "skills": [
            {"name": "Python", "evidence": "Skills: Python"},
        ],
        "total_years_of_experience": 1.0,
    }


class TestMatchingAnalyzeAPI(unittest.TestCase):
    """Endpoint tests for candidate matching, validation, safety, and route coexistence."""

    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_successful_matching_multiple_resumes_descending_order_and_safe_logs(self) -> None:
        with self.assertLogs("app.api.v1.endpoints.matching", level="INFO") as captured:
            response = self.client.post(
                "/api/v1/matching/analyze",
                json={
                    "resumes": [_partial_resume(), _strong_resume()],
                    "job_description": _sample_jd(),
                },
            )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["job_title"], "Backend Engineer")
        self.assertEqual(payload["total_candidates"], 2)
        ranked = payload["ranked_candidates"]
        self.assertEqual(len(ranked), 2)
        self.assertEqual(ranked[0]["candidate_name"], "PRIVATE_CANDIDATE_STRONG")
        self.assertEqual(ranked[1]["candidate_name"], "PRIVATE_CANDIDATE_PARTIAL")
        self.assertGreater(ranked[0]["overall_score"], ranked[1]["overall_score"])
        self.assertIn("skill_matches", ranked[0])
        self.assertIn("category_scores", ranked[0])
        self.assertIn("explanation", ranked[0])

        # Ensure candidate names and contact details are never logged
        logs = "\n".join(captured.output)
        self.assertNotIn("PRIVATE_CANDIDATE_STRONG", logs)
        self.assertNotIn("PRIVATE_CANDIDATE_PARTIAL", logs)
        self.assertNotIn("strong@example.com", logs)
        self.assertNotIn("+91-9000000001", logs)

    def test_empty_resume_list_is_rejected_with_422(self) -> None:
        response = self.client.post(
            "/api/v1/matching/analyze",
            json={
                "resumes": [],
                "job_description": _sample_jd(),
            },
        )
        self.assertEqual(response.status_code, 422)

    def test_more_than_20_resumes_is_rejected_with_422(self) -> None:
        response = self.client.post(
            "/api/v1/matching/analyze",
            json={
                "resumes": [_partial_resume() for _ in range(21)],
                "job_description": _sample_jd(),
            },
        )
        self.assertEqual(response.status_code, 422)

    def test_invalid_nested_resume_data_is_rejected_with_422(self) -> None:
        cases = [
            {"total_years_of_experience": -2},
            {"skills": [{"name": "   "}]},
        ]
        for bad_resume in cases:
            with self.subTest(bad_resume=bad_resume):
                response = self.client.post(
                    "/api/v1/matching/analyze",
                    json={
                        "resumes": [bad_resume],
                        "job_description": _sample_jd(),
                    },
                )
                self.assertEqual(response.status_code, 422)

    def test_invalid_job_description_is_rejected_with_422(self) -> None:
        cases = [
            {"required_skills": [{"name": "Python", "importance": "optional"}]},
            {"experience": {"minimum_years": 5, "maximum_years": 2}},
            "not-an-object",
        ]
        for bad_jd in cases:
            with self.subTest(bad_jd=bad_jd):
                response = self.client.post(
                    "/api/v1/matching/analyze",
                    json={
                        "resumes": [_partial_resume()],
                        "job_description": bad_jd,
                    },
                )
                self.assertEqual(response.status_code, 422)

    def test_empty_candidate_fields_are_handled_correctly(self) -> None:
        response = self.client.post(
            "/api/v1/matching/analyze",
            json={
                "resumes": [{}],
                "job_description": _sample_jd(),
            },
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["total_candidates"], 1)
        candidate = payload["ranked_candidates"][0]
        self.assertIsNone(candidate["candidate_name"])
        self.assertEqual(candidate["overall_score"], 0.0)
        self.assertTrue(candidate["review_recommended"])

    def test_matching_service_errors_are_handled_safely(self) -> None:
        with patch(
            "app.api.v1.endpoints.matching.rank_candidates",
            side_effect=RuntimeError("Internal failure at /secret/path"),
        ):
            response = self.client.post(
                "/api/v1/matching/analyze",
                json={
                    "resumes": [_strong_resume()],
                    "job_description": _sample_jd(),
                },
            )
        self.assertEqual(response.status_code, 500)
        detail = response.json()["detail"]
        self.assertEqual(
            detail, "An unexpected error occurred while matching candidates."
        )
        self.assertNotIn("/secret/path", detail)
        self.assertNotIn("RuntimeError", detail)

        with patch(
            "app.api.v1.endpoints.matching.rank_candidates",
            side_effect=ValueError("Internal weight key detail"),
        ):
            val_response = self.client.post(
                "/api/v1/matching/analyze",
                json={
                    "resumes": [_strong_resume()],
                    "job_description": _sample_jd(),
                },
            )
        self.assertEqual(val_response.status_code, 422)
        self.assertEqual(
            val_response.json()["detail"], "Invalid matching request parameters."
        )

    def test_openapi_and_existing_endpoints_remain_registered(self) -> None:
        docs_response = self.client.get("/docs")
        self.assertEqual(docs_response.status_code, 200)

        schema_response = self.client.get("/openapi.json")
        self.assertEqual(schema_response.status_code, 200)
        schema = schema_response.json()

        self.assertEqual(schema["openapi"], "3.0.3")
        self.assertIn("/api/v1/matching/analyze", schema["paths"])
        self.assertEqual(
            schema["paths"]["/api/v1/matching/analyze"]["post"]["tags"], ["Matching"]
        )
        self.assertIn("/api/v1/jobs/analyze", schema["paths"])
        self.assertIn("/api/v1/resumes/upload", schema["paths"])

        files_schema = schema["components"]["schemas"][
            "Body_upload_resumes_api_v1_resumes_upload_post"
        ]["properties"]["files"]
        self.assertEqual(files_schema["items"], {"type": "string", "format": "binary"})


if __name__ == "__main__":
    unittest.main()
