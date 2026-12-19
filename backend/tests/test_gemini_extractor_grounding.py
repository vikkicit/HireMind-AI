"""Offline unit tests for factual grounding and evidence validation in gemini_extractor."""

import json
import unittest
from types import SimpleNamespace

from app.schemas.resume import ResumeProfile
from app.services.gemini_extractor import extract_resume_profile


class _FakeModels:
    def __init__(self, payload: dict):
        self._payload = payload

    async def generate_content(self, *, model, contents, config):
        return SimpleNamespace(text=json.dumps(self._payload))


class _FakeClient:
    def __init__(self, payload: dict):
        self.aio = SimpleNamespace(models=_FakeModels(payload))


class TestGeminiExtractorGrounding(unittest.IsolatedAsyncioTestCase):
    """Verify unsupported claims, metrics, and non-verbatim evidence are rejected."""

    async def test_unsupported_internship_claims_from_heading_are_cleared(self) -> None:
        resume_text = (
            "Jordan Lee\n"
            "Software Engineering Intern, Acme Corp | May 2024 - Aug 2024\n"
            "Skills: Python"
        )
        hallucinated_payload = {
            "contact_info": {"name": "Jordan Lee"},
            "experience": [
                {
                    "company": "Acme Corp",
                    "job_title": "Software Engineering Intern",
                    "start_date": "May 2024",
                    "end_date": "Aug 2024",
                    "description": "Designed scalable microservices and led database migrations using Kubernetes.",
                    "technologies": ["Python", "Kubernetes", "Redis"],
                    "evidence": "Software Engineering Intern, Acme Corp | May 2024 - Aug 2024",
                }
            ],
            "skills": [
                {"name": "Python", "evidence": "Skills: Python"},
                {"name": "Kubernetes", "evidence": "Led Kubernetes deployments."},
            ],
        }

        profile = await extract_resume_profile(
            resume_text, client=_FakeClient(hallucinated_payload)
        )

        self.assertEqual(len(profile.experience), 1)
        exp = profile.experience[0]
        # Heading facts and verbatim heading evidence stay intact
        self.assertEqual(exp.company, "Acme Corp")
        self.assertEqual(exp.job_title, "Software Engineering Intern")
        self.assertEqual(
            exp.evidence, "Software Engineering Intern, Acme Corp | May 2024 - Aug 2024"
        )
        # Fabricated description and technologies not in this entry's evidence are stripped
        self.assertIsNone(exp.description)
        self.assertEqual(exp.technologies, [])
        # Hallucinated skill not in source text is removed
        self.assertEqual([s.name for s in profile.skills], ["Python"])

    async def test_unsupported_numerical_achievements_are_rejected(self) -> None:
        resume_text = (
            "Samira Patel\n"
            "Project: Resume Screener\n"
            "Built a web app to parse PDF resumes using Python and FastAPI.\n"
            "Achievements:\n"
            "- Winner, Campus Hackathon 2024"
        )
        payload = {
            "contact_info": {"name": "Samira Patel"},
            "projects": [
                {
                    "name": "Resume Screener",
                    "description": "Built a web app to parse PDF resumes using Python and FastAPI.",
                    "technologies": ["Python", "FastAPI"],
                    "achievements": [
                        "Reduced screening time by 65% across 10,000 applicants."
                    ],
                    "evidence": "Built a web app to parse PDF resumes using Python and FastAPI.",
                }
            ],
            "achievements": [
                "Winner, Campus Hackathon 2024",
                "Improved system throughput by 3x.",
            ],
        }

        profile = await extract_resume_profile(
            resume_text, client=_FakeClient(payload)
        )

        self.assertEqual(len(profile.projects), 1)
        self.assertEqual(profile.projects[0].achievements, [])
        self.assertEqual(profile.achievements, ["Winner, Campus Hackathon 2024"])

    async def test_non_verbatim_evidence_is_cleared_and_missing_stays_empty(self) -> None:
        resume_text = (
            "Morgan Ray\n"
            "Education: B.Sc. Computer Science, State University\n"
            "Skills: SQL"
        )
        payload = {
            "contact_info": {"name": "Morgan Ray"},
            "education": [
                {
                    "institution": "State University",
                    "degree": "B.Sc. Computer Science",
                    "evidence": "Graduated with honors from State University in CS",
                }
            ],
            "skills": [
                {"name": "SQL", "evidence": "Expert in complex SQL queries"}
            ],
            "certifications": [
                {"name": "AWS Solutions Architect", "evidence": "Certified AWS Architect"}
            ],
            "age": 25,
            "gender": "ignored",
        }

        profile = await extract_resume_profile(
            resume_text, client=_FakeClient(payload)
        )

        self.assertIsNone(profile.professional_summary)
        self.assertEqual(profile.experience, [])
        self.assertEqual(profile.projects, [])
        self.assertEqual(profile.certifications, [])
        self.assertIsNone(profile.education[0].evidence)
        self.assertIsNone(profile.skills[0].evidence)
        self.assertEqual(profile.skills[0].name, "SQL")
        dumped = profile.model_dump()
        self.assertNotIn("age", dumped)
        self.assertNotIn("gender", dumped)

    async def test_grounded_resume_extraction_succeeds_and_logs_safely(self) -> None:
        resume_text = (
            "PRIVATE_NAME Taylor Brooks\n"
            "taylor.brooks@example.com | +91-9876543210\n"
            "Experience:\n"
            "Backend Developer, Example Labs (2023 - Present)\n"
            "Built REST APIs with Python and FastAPI, reducing response latency by 20%.\n"
            "Project: Invoice Reader\n"
            "Extracted invoice line items using Python and PyMuPDF.\n"
            "Skills: Python, FastAPI, PyMuPDF\n"
            "Education: B.Tech, Tech Institute (2019 - 2023)"
        )
        payload = {
            "contact_info": {
                "name": "Taylor Brooks",
                "email": "taylor.brooks@example.com",
                "phone": "+91-9876543210",
            },
            "experience": [
                {
                    "company": "Example Labs",
                    "job_title": "Backend Developer",
                    "start_date": "2023",
                    "end_date": "Present",
                    "description": "Built REST APIs with Python and FastAPI, reducing response latency by 20%.",
                    "technologies": ["Python", "FastAPI"],
                    "evidence": "Built REST APIs with Python and FastAPI, reducing response latency by 20%.",
                }
            ],
            "projects": [
                {
                    "name": "Invoice Reader",
                    "description": "Extracted invoice line items using Python and PyMuPDF.",
                    "technologies": ["Python", "PyMuPDF"],
                    "evidence": "Extracted invoice line items using Python and PyMuPDF.",
                }
            ],
            "skills": [
                {"name": "Python", "evidence": "Skills: Python, FastAPI, PyMuPDF"},
                {"name": "FastAPI", "evidence": "Built REST APIs with Python and FastAPI"},
            ],
            "education": [
                {
                    "institution": "Tech Institute",
                    "degree": "B.Tech",
                    "start_date": "2019",
                    "end_date": "2023",
                    "evidence": "B.Tech, Tech Institute (2019 - 2023)",
                }
            ],
        }

        with self.assertLogs("app.services.gemini_extractor", level="INFO") as captured:
            profile = await extract_resume_profile(
                resume_text, client=_FakeClient(payload)
            )

        self.assertIsInstance(profile, ResumeProfile)
        self.assertEqual(
            profile.experience[0].description,
            "Built REST APIs with Python and FastAPI, reducing response latency by 20%.",
        )
        self.assertEqual(profile.projects[0].technologies, ["Python", "PyMuPDF"])
        self.assertEqual(len(profile.skills), 2)
        self.assertEqual(profile.education[0].evidence, "B.Tech, Tech Institute (2019 - 2023)")

        logs = "\n".join(captured.output)
        self.assertNotIn("PRIVATE_NAME", logs)
        self.assertNotIn("taylor.brooks@example.com", logs)
        self.assertNotIn("+91-9876543210", logs)
        self.assertIn("grounding_adjustments=0", logs)

    async def test_fabricated_description_with_valid_unrelated_evidence_is_cleared(self) -> None:
        resume_text = (
            "Avery Kim\n"
            "Software Intern, Northwind Labs (2024)\n"
            "Assisted with manual QA checklists.\n"
            "Coursework: Distributed Systems, Cloud Security"
        )
        payload = {
            "contact_info": {"name": "Avery Kim"},
            "experience": [
                {
                    "company": "Northwind Labs",
                    "job_title": "Software Intern",
                    "start_date": "2024",
                    "description": "Implemented distributed systems and cloud security automation.",
                    "technologies": ["Cloud Security"],
                    "evidence": "Assisted with manual QA checklists.",
                }
            ],
        }

        profile = await extract_resume_profile(resume_text, client=_FakeClient(payload))
        self.assertEqual(len(profile.experience), 1)
        self.assertIsNone(profile.experience[0].description)
        self.assertEqual(profile.experience[0].technologies, [])

    async def test_metric_from_elsewhere_in_resume_does_not_validate_claim(self) -> None:
        resume_text = (
            "Riya Verma\n"
            "Phone: +91-9000012345\n"
            "Education: B.Tech, Metro University, 90% in High School, 8.5 CGPA\n"
            "Project: Task Board\n"
            "Built a web app for tracking team tasks using React."
        )
        payload = {
            "contact_info": {"name": "Riya Verma"},
            "projects": [
                {
                    "name": "Task Board",
                    "description": "Built a web app for tracking team tasks using React, improving speed by 90%.",
                    "technologies": ["React"],
                    "achievements": ["Increased adoption by 8.5x."],
                    "evidence": "Built a web app for tracking team tasks using React.",
                }
            ],
            "achievements": ["Achieved 90% reduction in task delays."],
        }

        profile = await extract_resume_profile(resume_text, client=_FakeClient(payload))
        proj = profile.projects[0]
        self.assertIsNone(proj.description)
        self.assertEqual(proj.achievements, [])
        self.assertEqual(proj.technologies, ["React"])
        self.assertEqual(profile.achievements, [])

    async def test_achievement_with_invented_explanatory_wording_is_rejected(self) -> None:
        resume_text = (
            "Chris Lin\n"
            "Project: Log Analyzer\n"
            "Built a Python log parser.\n"
            "Achievements:\n"
            "- Winner, Campus Hackathon 2024"
        )
        payload = {
            "contact_info": {"name": "Chris Lin"},
            "projects": [
                {
                    "name": "Log Analyzer",
                    "description": "Built a Python log parser.",
                    "achievements": [
                        "Built a Python log parser, recognized for outstanding work."
                    ],
                    "evidence": "Built a Python log parser.",
                }
            ],
            "achievements": [
                "Winner, Campus Hackathon 2024, recognized for outstanding work.",
                "Winner, Campus Hackathon 2024",
            ],
        }

        profile = await extract_resume_profile(resume_text, client=_FakeClient(payload))
        self.assertEqual(profile.projects[0].achievements, [])
        self.assertEqual(profile.achievements, ["Winner, Campus Hackathon 2024"])

    async def test_technology_from_other_section_not_attached_to_project(self) -> None:
        resume_text = (
            "Dev Nair\n"
            "Project: Notes App\n"
            "Created a minimal markdown notes editor using React and TypeScript.\n"
            "Skills: React, TypeScript, Docker, Kubernetes, PostgreSQL"
        )
        payload = {
            "contact_info": {"name": "Dev Nair"},
            "projects": [
                {
                    "name": "Notes App",
                    "description": "Created a minimal markdown notes editor using React and TypeScript.",
                    "technologies": ["React", "TypeScript", "Docker", "Kubernetes"],
                    "evidence": "Created a minimal markdown notes editor using React and TypeScript.",
                }
            ],
        }

        profile = await extract_resume_profile(resume_text, client=_FakeClient(payload))
        self.assertEqual(profile.projects[0].technologies, ["React", "TypeScript"])

    async def test_long_evidence_paragraph_still_rejects_partial_hallucination(self) -> None:
        long_para = (
            "Developed an internal reporting portal for the finance team using Python and SQL. "
            "Coordinated weekly data validation checks with analysts and documented schema changes. "
            "Maintained automated backup scripts on Linux servers and monitored daily job completion logs."
        )
        resume_text = f"Jamie Cole\nData Engineer, Bright Co (2023 - 2024)\n{long_para}"
        payload = {
            "contact_info": {"name": "Jamie Cole"},
            "experience": [
                {
                    "company": "Bright Co",
                    "job_title": "Data Engineer",
                    "start_date": "2023",
                    "end_date": "2024",
                    "description": (
                        "Developed an internal reporting portal for the finance team using Python and SQL. "
                        "Migrated the entire data warehouse to Snowflake."
                    ),
                    "technologies": ["Python", "SQL", "Snowflake"],
                    "evidence": long_para,
                }
            ],
        }

        profile = await extract_resume_profile(resume_text, client=_FakeClient(payload))
        exp = profile.experience[0]
        self.assertIsNone(exp.description)
        self.assertEqual(exp.technologies, ["Python", "SQL"])

    async def test_missing_evidence_and_unsupported_structured_fields_cleared(self) -> None:
        resume_text = (
            "Neha Rao\n"
            "Education: B.Tech Computer Science, National Institute (2020 - 2024)\n"
            "Certifications: Cloud Practitioner\n"
            "Project: Budget Tracker\n"
            "Skills: Python"
        )
        payload = {
            "contact_info": {"name": "Neha Rao"},
            "education": [
                {
                    "institution": "National Institute",
                    "degree": "B.Tech Computer Science",
                    "start_date": "2020",
                    "end_date": "2025",  # Unsupported year
                    "cgpa_or_percentage": "9.1 CGPA",  # Unsupported CGPA
                    "evidence": "B.Tech Computer Science, National Institute (2020 - 2024)",
                }
            ],
            "certifications": [
                {
                    "name": "Cloud Practitioner",
                    "issuing_organization": "AWS",  # Unsupported issuer
                    "issue_date": "2024",  # Matches unrelated year in Education, NOT in cert evidence
                    "evidence": "Certifications: Cloud Practitioner",
                }
            ],
            "projects": [
                {
                    "name": "Budget Tracker",
                    "description": "Tracks monthly household expenses.",
                    "technologies": ["Python"],
                    "evidence": None,
                }
            ],
            "skills": [
                {
                    "name": "Python",
                    "proficiency": "Expert",  # Unsupported proficiency
                    "evidence": "Skills: Python",
                }
            ],
        }

        profile = await extract_resume_profile(resume_text, client=_FakeClient(payload))
        edu = profile.education[0]
        self.assertEqual(edu.start_date, "2020")
        self.assertIsNone(edu.end_date)
        self.assertIsNone(edu.cgpa_or_percentage)

        cert = profile.certifications[0]
        self.assertEqual(cert.name, "Cloud Practitioner")
        self.assertIsNone(cert.issuing_organization)
        self.assertIsNone(cert.issue_date)
        self.assertIsNone(profile.projects[0].description)
        self.assertEqual(profile.projects[0].technologies, [])
        self.assertIsNone(profile.skills[0].proficiency)

    async def test_percentage_and_decimal_metric_matching(self) -> None:
        resume_text = (
            "Omar Hassan\n"
            "Project: Cache Engine\n"
            "Reduced read latency by 20.5% and kept error rate under 2% with 8.5 GB memory limit."
        )
        # Exact metric match should pass (including space before %)
        valid_payload = {
            "contact_info": {"name": "Omar Hassan"},
            "projects": [
                {
                    "name": "Cache Engine",
                    "description": "Reduced read latency by 20.5 % and kept error rate under 2% with 8.5 GB memory limit.",
                    "evidence": "Reduced read latency by 20.5% and kept error rate under 2% with 8.5 GB memory limit.",
                }
            ],
        }
        valid_profile = await extract_resume_profile(
            resume_text, client=_FakeClient(valid_payload)
        )
        self.assertIsNotNone(valid_profile.projects[0].description)

        # Wrong decimal or missing % should be rejected
        bad_decimal_payload = {
            "contact_info": {"name": "Omar Hassan"},
            "projects": [
                {
                    "name": "Cache Engine",
                    "description": "Reduced read latency by 20% and kept error rate under 2% with 8 GB memory limit.",
                    "evidence": "Reduced read latency by 20.5% and kept error rate under 2% with 8.5 GB memory limit.",
                }
            ],
        }
        bad_profile = await extract_resume_profile(
            resume_text, client=_FakeClient(bad_decimal_payload)
        )
        self.assertIsNone(bad_profile.projects[0].description)

    async def test_top_level_achievements_reject_invented_explanations_and_stitching(self) -> None:
        resume_text = (
            "Priya Menon\n"
            "Achievements:\n"
            "- Best Technical Project Award 2024\n"
            "- NASA Space Apps Challenge Participant\n"
            "Research:\n"
            "- Assisted with AI/ML image labeling dataset.\n"
            "Skills: Computer Vision, Neural Networks"
        )
        payload = {
            "contact_info": {"name": "Priya Menon"},
            "achievements": [
                # Award title + invented explanatory wording -> rejected
                "Best Technical Project Award 2024, recognized for building an innovative and well-executed technical solution",
                # Hackathon participation + invented claims -> rejected
                "NASA Space Apps Challenge Participant, demonstrating commitment to solving real-world space and technology problems",
                # Research contribution + invented explanatory wording -> rejected
                "Participated in multiple AI/ML research projects with focus on computer vision and neural network applications",
                # Cross-section clause stitching -> rejected
                "Best Technical Project Award 2024. NASA Space Apps Challenge Participant. Computer Vision.",
                # Fully supported verbatim achievement -> kept
                "Best Technical Project Award 2024",
            ],
        }

        profile = await extract_resume_profile(resume_text, client=_FakeClient(payload))
        self.assertEqual(profile.achievements, ["Best Technical Project Award 2024"])

    async def test_experience_description_rejects_invented_explanatory_wording(self) -> None:
        resume_text = (
            "Liam Grant\n"
            "Software Intern, Orbit Labs (2024)\n"
            "Built a REST endpoint for status checks using FastAPI."
        )
        payload = {
            "contact_info": {"name": "Liam Grant"},
            "experience": [
                {
                    "company": "Orbit Labs",
                    "job_title": "Software Intern",
                    "start_date": "2024",
                    "description": (
                        "Built a REST endpoint for status checks using FastAPI, "
                        "demonstrating commitment to reliable backend engineering."
                    ),
                    "technologies": ["FastAPI"],
                    "evidence": "Built a REST endpoint for status checks using FastAPI.",
                }
            ],
        }

        profile = await extract_resume_profile(resume_text, client=_FakeClient(payload))
        self.assertIsNone(profile.experience[0].description)
        self.assertEqual(profile.experience[0].technologies, ["FastAPI"])


if __name__ == "__main__":
    unittest.main()
