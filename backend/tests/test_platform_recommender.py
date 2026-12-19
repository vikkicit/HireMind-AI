"""Unit and API tests for Phase 7.5 Recruitment Platform Recommendation."""

import unittest

from fastapi.testclient import TestClient

from app.main import app
from app.schemas.job_description import PlatformRecommendationRequest
from app.services.platform_recommender import recommend_platforms


class TestPlatformRecommenderService(unittest.TestCase):
    def test_ranked_recommendations_for_tech_india_role(self) -> None:
        req = PlatformRecommendationRequest(
            job_title="Senior AI/ML Engineer",
            location="Bengaluru, India (Remote)",
            employment_type="Full-time",
            experience_level="Senior",
            required_skills=["Python", "PyTorch", "NLP"],
            preferred_skills=["FastAPI"],
        )
        res = recommend_platforms(req)
        self.assertEqual(res.total_platforms, len(res.recommendations))
        self.assertGreaterEqual(res.total_platforms, 3)

        scores = [r.recommendation_score for r in res.recommendations]
        self.assertEqual(scores, sorted(scores, reverse=True))
        for rec in res.recommendations:
            self.assertGreaterEqual(rec.recommendation_score, 0.0)
            self.assertLessEqual(rec.recommendation_score, 100.0)
            self.assertGreater(len(rec.reasons), 0)
            self.assertGreater(len(rec.potential_limitations), 0)
            self.assertTrue(rec.suitable_audience)

        names = {r.platform_name for r in res.recommendations}
        self.assertTrue({"LinkedIn", "Naukri", "Indeed", "Wellfound"}.issubset(names))
        self.assertIn("do not reflect real-time", res.disclaimer.lower())

    def test_internship_and_contract_recommendations(self) -> None:
        intern_res = recommend_platforms(
            PlatformRecommendationRequest(
                job_title="Data Science Intern",
                location="Hyderabad, India",
                employment_type="Internship",
                experience_level="Entry-level",
                required_skills=["Python"],
            )
        )
        intern_names = {r.platform_name for r in intern_res.recommendations}
        self.assertIn("Internshala", intern_names)

        contract_res = recommend_platforms(
            PlatformRecommendationRequest(
                job_title="Backend Developer",
                location="Remote",
                employment_type="Contract",
                required_skills=["FastAPI"],
            )
        )
        contract_names = {r.platform_name for r in contract_res.recommendations}
        self.assertIn("Upwork", contract_names)


class TestPlatformRecommendationAPI(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_recommend_platforms_endpoint_success(self) -> None:
        resp = self.client.post(
            "/api/v1/jobs/recommend-platforms",
            json={
                "job_title": "AI/ML Engineer",
                "location": "India",
                "employment_type": "Full-time",
                "required_skills": ["Python"],
            },
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["job_title"], "AI/ML Engineer")
        self.assertGreaterEqual(body["total_platforms"], 3)
        self.assertIn("recommendations", body)

    def test_missing_job_title_returns_422(self) -> None:
        resp = self.client.post(
            "/api/v1/jobs/recommend-platforms",
            json={"location": "Remote"},
        )
        self.assertEqual(resp.status_code, 422)


if __name__ == "__main__":
    unittest.main()
