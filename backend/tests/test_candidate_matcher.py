"""Unit tests for the deterministic Candidate Matching and Scoring Engine."""

import unittest

from app.schemas.job_description import (
    JobDescriptionProfile,
    JobEducation,
    JobExperience,
    JobSkill,
)
from app.schemas.resume import (
    Certification,
    ContactInfo,
    Education,
    Experience,
    Project,
    ResumeProfile,
    Skill,
)
from app.services.candidate_matcher import match_candidate, rank_candidates


def _base_jd() -> JobDescriptionProfile:
    return JobDescriptionProfile(
        job_title="Backend Engineer",
        required_skills=[
            JobSkill(name="Python", importance="required"),
            JobSkill(name="PostgreSQL", importance="required"),
        ],
        preferred_skills=[
            JobSkill(name="scikit-learn", importance="preferred"),
        ],
        education=[
            JobEducation(
                qualification="Bachelor's degree",
                field_of_study="Computer Science",
            )
        ],
        experience=JobExperience(minimum_years=2.0),
        certifications=["AWS Certified Developer"],
    )


class TestCandidateMatcher(unittest.TestCase):
    """Test skill matching, category scoring, missing-info fairness, and ranking."""

    def test_exact_alias_related_and_missing_skill_matching(self) -> None:
        jd = JobDescriptionProfile(
            job_title="Data Engineer",
            required_skills=[
                JobSkill(name="Python", importance="required"),
                JobSkill(name="PostgreSQL", importance="required"),
                JobSkill(name="Docker", importance="required"),
            ],
            preferred_skills=[
                JobSkill(name="scikit-learn", importance="preferred"),
                JobSkill(name="Kubernetes", importance="preferred"),
            ],
        )
        resume = ResumeProfile(
            contact_info=ContactInfo(name="Alex"),
            skills=[
                Skill(name="python", evidence="Skills: python"),
                Skill(name="postgres", evidence="Built APIs with postgres"),
                Skill(name="sklearn", evidence="Trained model using sklearn"),
                Skill(name="Java", evidence="Skills: Java"),
            ],
        )

        # Explicitly configure related skill: Docker <-> Podman, NOT Java
        result = match_candidate(
            resume,
            jd,
            related_skills={"Docker": ["Podman"]},
            related_match_score=60.0,
        )
        by_req = {sm.required_skill: sm for sm in result.skill_matches}

        self.assertEqual(by_req["Python"].match_type, "exact")
        self.assertEqual(by_req["Python"].match_score, 100.0)
        self.assertEqual(by_req["PostgreSQL"].match_type, "exact")
        self.assertEqual(by_req["PostgreSQL"].candidate_skill, "postgres")
        self.assertEqual(by_req["scikit-learn"].match_type, "exact")
        self.assertEqual(by_req["scikit-learn"].candidate_skill, "sklearn")
        self.assertEqual(by_req["Docker"].match_type, "missing")
        self.assertEqual(by_req["Kubernetes"].match_type, "missing")
        self.assertTrue(result.review_recommended)

    def test_explicit_related_skill_and_unrelated_rejection(self) -> None:
        jd = JobDescriptionProfile(
            required_skills=[
                JobSkill(name="PostgreSQL", importance="required"),
                JobSkill(name="JavaScript", importance="required"),
            ]
        )
        resume = ResumeProfile(
            skills=[
                Skill(name="MySQL", evidence="Used MySQL"),
                Skill(name="Java", evidence="Used Java"),  # Similar prefix, NOT related!
            ]
        )

        result = match_candidate(
            resume,
            jd,
            related_skills={"PostgreSQL": ["MySQL"]},
            related_match_score=50.0,
        )
        by_req = {sm.required_skill: sm for sm in result.skill_matches}

        self.assertEqual(by_req["PostgreSQL"].match_type, "related")
        self.assertEqual(by_req["PostgreSQL"].match_score, 50.0)
        # Weak string similarity ('Java' vs 'JavaScript') must NOT be treated as related
        self.assertEqual(by_req["JavaScript"].match_type, "missing")
        self.assertEqual(by_req["JavaScript"].match_score, 0.0)

    def test_required_vs_preferred_skill_weighting(self) -> None:
        jd = JobDescriptionProfile(
            required_skills=[JobSkill(name="Python", importance="required")],
            preferred_skills=[JobSkill(name="Docker", importance="preferred")],
        )
        resume = ResumeProfile(skills=[Skill(name="Python")])

        result = match_candidate(resume, jd, required_skill_share=0.75)
        skills_cat = next(c for c in result.category_scores if c.category == "skills")
        # 100 * 0.75 + 0 * 0.25 = 75.0
        self.assertEqual(skills_cat.score, 75.0)
        self.assertEqual(result.overall_score, 75.0)

    def test_project_experience_education_and_certification_scoring(self) -> None:
        jd = _base_jd()
        resume = ResumeProfile(
            contact_info=ContactInfo(name="Jordan"),
            skills=[
                Skill(name="Python", evidence="Skills: Python"),
                Skill(name="PostgreSQL", evidence="Skills: PostgreSQL"),
                Skill(name="scikit-learn", evidence="Skills: scikit-learn"),
            ],
            projects=[
                Project(
                    name="ML API",
                    description="Built service with Python, PostgreSQL, and scikit-learn.",
                    technologies=["Python", "PostgreSQL", "scikit-learn"],
                    evidence="Built service with Python, PostgreSQL, and scikit-learn.",
                )
            ],
            experience=[
                Experience(
                    company="Acme",
                    job_title="Backend Dev",
                    technologies=["Python"],
                )
            ],
            total_years_of_experience=3.0,
            education=[
                Education(
                    institution="State Univ",
                    degree="B.Tech",
                    field_of_study="Computer Science",
                )
            ],
            certifications=[
                Certification(name="AWS Certified Developer")
            ],
        )

        result = match_candidate(resume, jd)
        self.assertEqual(result.overall_score, 100.0)
        self.assertFalse(result.review_recommended)
        self.assertGreater(len(result.strengths), 0)
        self.assertEqual(result.gaps, [])
        cats = {c.category: c for c in result.category_scores}
        self.assertEqual(cats["skills"].score, 100.0)
        self.assertEqual(cats["projects"].score, 100.0)
        self.assertEqual(cats["experience"].score, 100.0)
        self.assertEqual(cats["education"].score, 100.0)
        self.assertEqual(cats["certifications"].score, 100.0)

    def test_experience_scoring_known_years_below_minimum(self) -> None:
        jd = JobDescriptionProfile(experience=JobExperience(minimum_years=4.0))
        resume = ResumeProfile(total_years_of_experience=2.0)

        result = match_candidate(resume, jd)
        exp_cat = next(c for c in result.category_scores if c.category == "experience")
        self.assertEqual(exp_cat.score, 50.0)
        self.assertEqual(result.overall_score, 50.0)
        self.assertTrue(result.review_recommended)

    def test_missing_information_normalizes_weights_and_flags_review(self) -> None:
        jd = _base_jd()
        # Only skills documented; no projects, unknown experience years, no education/certs
        resume = ResumeProfile(
            contact_info=ContactInfo(name="Sam"),
            skills=[
                Skill(name="Python"),
                Skill(name="PostgreSQL"),
                Skill(name="scikit-learn"),
            ],
            total_years_of_experience=None,
        )

        result = match_candidate(resume, jd)
        cats = {c.category: c for c in result.category_scores}
        self.assertEqual(cats["skills"].score, 100.0)
        self.assertEqual(cats["skills"].weighted_score, 100.0)
        for missing_cat in ("projects", "experience", "education", "certifications"):
            self.assertEqual(cats[missing_cat].score, 0.0)
            self.assertEqual(cats[missing_cat].weighted_score, 0.0)
            self.assertIn("unavailable", cats[missing_cat].explanation.lower())

        # Overall score is normalized over assessed categories only (100.0, not 40.0)
        self.assertEqual(result.overall_score, 100.0)
        self.assertTrue(result.review_recommended)
        self.assertIn("Unassessed categories excluded", result.explanation)

    def test_ranking_multiple_candidates_and_empty_list(self) -> None:
        jd = JobDescriptionProfile(
            job_title="Backend Engineer",
            required_skills=[
                JobSkill(name="Python", importance="required"),
                JobSkill(name="PostgreSQL", importance="required"),
            ],
        )
        strong = ResumeProfile(
            contact_info=ContactInfo(name="Strong Candidate"),
            skills=[Skill(name="Python"), Skill(name="PostgreSQL")],
        )
        partial = ResumeProfile(
            contact_info=ContactInfo(name="Partial Candidate"),
            skills=[Skill(name="Python"), Skill(name="Go")],
        )

        ranking = rank_candidates([partial, strong], jd)
        self.assertEqual(ranking.job_title, "Backend Engineer")
        self.assertEqual(ranking.total_candidates, 2)
        self.assertEqual(
            [c.candidate_name for c in ranking.ranked_candidates],
            ["Strong Candidate", "Partial Candidate"],
        )
        self.assertGreater(
            ranking.ranked_candidates[0].overall_score,
            ranking.ranked_candidates[1].overall_score,
        )

        empty_ranking = rank_candidates([], jd)
        self.assertEqual(empty_ranking.total_candidates, 0)
        self.assertEqual(empty_ranking.ranked_candidates, [])

    def test_contact_info_and_extra_protected_fields_do_not_influence_scores(self) -> None:
        jd = JobDescriptionProfile(
            required_skills=[JobSkill(name="Python", importance="required")],
            experience=JobExperience(minimum_years=2.0),
        )
        resume_a = ResumeProfile.model_validate(
            {
                "contact_info": {
                    "name": "Candidate A",
                    "email": "a@example.com",
                    "phone": "+1-111-111-1111",
                    "location": "City A",
                    "linkedin_url": "https://linkedin.com/in/a",
                    "github_url": "https://github.com/a",
                },
                "skills": [{"name": "Python"}],
                "total_years_of_experience": 3.0,
                "age": 22,
                "gender": "X",
            }
        )
        resume_b = ResumeProfile.model_validate(
            {
                "contact_info": {
                    "name": "Completely Different Name",
                    "email": "different@domain.org",
                    "phone": "+91-9999999999",
                    "location": "City B",
                },
                "skills": [{"name": "Python"}],
                "total_years_of_experience": 3.0,
                "age": 55,
                "gender": "Y",
            }
        )

        res_a = match_candidate(resume_a, jd)
        res_b = match_candidate(resume_b, jd)

        self.assertEqual(res_a.overall_score, res_b.overall_score)
        self.assertEqual(res_a.category_scores, res_b.category_scores)
        self.assertEqual(res_a.skill_matches, res_b.skill_matches)

    def test_or_requirement_first_alternative_matches(self) -> None:
        jd = JobDescriptionProfile(
            required_skills=[JobSkill(name="TensorFlow or PyTorch", importance="required")]
        )
        resume = ResumeProfile(
            skills=[Skill(name="TensorFlow", evidence="Built models with TensorFlow")]
        )

        result = match_candidate(resume, jd)
        sm = result.skill_matches[0]
        self.assertEqual(sm.required_skill, "TensorFlow or PyTorch")
        self.assertEqual(sm.candidate_skill, "TensorFlow")
        self.assertEqual(sm.match_type, "exact")
        self.assertEqual(sm.match_score, 100.0)
        self.assertEqual(sm.evidence, "Built models with TensorFlow")
        self.assertIn("TensorFlow or PyTorch", sm.explanation)
        self.assertIn("TensorFlow", sm.explanation)

    def test_or_requirement_second_alternative_matches(self) -> None:
        jd = JobDescriptionProfile(
            required_skills=[JobSkill(name="TensorFlow or PyTorch", importance="required")]
        )
        resume = ResumeProfile(
            skills=[Skill(name="PyTorch", evidence="Trained neural networks in PyTorch")]
        )

        result = match_candidate(resume, jd)
        sm = result.skill_matches[0]
        self.assertEqual(sm.required_skill, "TensorFlow or PyTorch")
        self.assertEqual(sm.candidate_skill, "PyTorch")
        self.assertEqual(sm.match_type, "exact")
        self.assertEqual(sm.match_score, 100.0)
        self.assertEqual(sm.evidence, "Trained neural networks in PyTorch")

    def test_or_requirement_neither_alternative_missing(self) -> None:
        jd = JobDescriptionProfile(
            required_skills=[JobSkill(name="TensorFlow or PyTorch", importance="required")]
        )
        resume = ResumeProfile(
            skills=[Skill(name="Flask", evidence="Built web APIs with Flask")]
        )

        result = match_candidate(resume, jd)
        sm = result.skill_matches[0]
        self.assertEqual(sm.required_skill, "TensorFlow or PyTorch")
        self.assertIsNone(sm.candidate_skill)
        self.assertEqual(sm.match_type, "missing")
        self.assertEqual(sm.match_score, 0.0)
        self.assertIsNone(sm.evidence)

    def test_or_requirement_both_alternatives_present(self) -> None:
        jd = JobDescriptionProfile(
            required_skills=[JobSkill(name="TensorFlow or PyTorch", importance="required")]
        )
        resume = ResumeProfile(
            skills=[
                Skill(name="TensorFlow", evidence="Used TensorFlow in prod"),
                Skill(name="PyTorch", evidence="Used PyTorch for research"),
            ]
        )

        result = match_candidate(resume, jd)
        sm = result.skill_matches[0]
        self.assertEqual(sm.required_skill, "TensorFlow or PyTorch")
        self.assertEqual(sm.candidate_skill, "TensorFlow, PyTorch")
        self.assertEqual(sm.match_type, "exact")
        self.assertEqual(sm.match_score, 100.0)
        self.assertIn("Used TensorFlow in prod", sm.evidence)
        self.assertIn("Used PyTorch for research", sm.evidence)

    def test_default_related_skills_partial_credit_and_evidence(self) -> None:
        jd = JobDescriptionProfile(
            required_skills=[
                JobSkill(name="Machine Learning", importance="required"),
                JobSkill(name="Deep Learning", importance="required"),
                JobSkill(name="REST API development", importance="required"),
                JobSkill(name="Computer Vision", importance="required"),
                JobSkill(name="Rust", importance="required"),
            ]
        )
        resume = ResumeProfile(
            skills=[
                Skill(name="Scikit-learn", evidence="Built classifiers with Scikit-learn"),
                Skill(name="CNN", evidence="Implemented CNN image models"),
                Skill(name="FastAPI", evidence="Created backend services with FastAPI"),
                Skill(name="OpenCV", evidence="Processed video streams with OpenCV"),
            ]
        )

        result = match_candidate(resume, jd, related_match_score=50.0)
        by_req = {sm.required_skill: sm for sm in result.skill_matches}

        self.assertEqual(by_req["Machine Learning"].match_type, "related")
        self.assertEqual(by_req["Machine Learning"].candidate_skill, "Scikit-learn")
        self.assertEqual(by_req["Machine Learning"].match_score, 50.0)
        self.assertEqual(
            by_req["Machine Learning"].evidence, "Built classifiers with Scikit-learn"
        )

        self.assertEqual(by_req["Deep Learning"].match_type, "related")
        self.assertEqual(by_req["Deep Learning"].candidate_skill, "CNN")
        self.assertEqual(by_req["Deep Learning"].match_score, 50.0)

        self.assertEqual(by_req["REST API development"].match_type, "related")
        self.assertEqual(by_req["REST API development"].candidate_skill, "FastAPI")
        self.assertEqual(by_req["REST API development"].match_score, 50.0)

        self.assertEqual(by_req["Computer Vision"].match_type, "related")
        self.assertEqual(by_req["Computer Vision"].candidate_skill, "OpenCV")
        self.assertEqual(by_req["Computer Vision"].match_score, 50.0)

        self.assertEqual(by_req["Rust"].match_type, "missing")
        self.assertEqual(by_req["Rust"].match_score, 0.0)

    def test_project_scoring_direct_alias_or_and_related_evidence(self) -> None:
        jd = JobDescriptionProfile(
            required_skills=[
                JobSkill(name="PostgreSQL", importance="required"),
                JobSkill(name="TensorFlow or PyTorch", importance="required"),
                JobSkill(name="Computer Vision", importance="required"),
                JobSkill(name="REST API development", importance="required"),
                JobSkill(name="Docker", importance="required"),
                JobSkill(name="Kubernetes", importance="required"),
            ]
        )
        resume = ResumeProfile(
            # General skills list includes Docker & Kubernetes, which must NOT
            # count as project evidence unless documented in a project.
            skills=[
                Skill(name="Docker", evidence="Skills: Docker"),
                Skill(name="Kubernetes", evidence="Skills: Kubernetes"),
            ],
            projects=[
                Project(
                    name="Backend Service",
                    description="Built APIs with postgres and FastAPI.",
                    technologies=[],
                    evidence="Deployed FastAPI service backed by postgres.",
                ),
                Project(
                    name="Vision Model",
                    description="Image classification pipeline using PyTorch and OpenCV.",
                    technologies=[],
                    evidence="Trained PyTorch model with OpenCV preprocessing.",
                ),
            ],
        )

        result = match_candidate(resume, jd, related_match_score=50.0)
        proj_cat = next(c for c in result.category_scores if c.category == "projects")
        # Direct (2): PostgreSQL (alias 'postgres' in Project 1), TensorFlow or PyTorch ('PyTorch' in Project 2)
        # Related (2): Computer Vision ('OpenCV' in Project 2), REST API development ('FastAPI' in Project 1)
        # Unmatched (2): Docker, Kubernetes (only in resume.skills, not in any project)
        # Expected score: (100 + 100 + 50 + 50) / 6 = 50.0
        self.assertEqual(proj_cat.score, 50.0)
        self.assertIn("2 JD skill(s) had direct evidence", proj_cat.explanation)
        self.assertIn("2 had related evidence", proj_cat.explanation)
        self.assertIn("6 unique JD skills", proj_cat.explanation)

    def test_project_scoring_does_not_count_general_skills_without_project_evidence(self) -> None:
        jd = JobDescriptionProfile(
            required_skills=[
                JobSkill(name="Python", importance="required"),
                JobSkill(name="React", importance="required"),
            ]
        )
        resume = ResumeProfile(
            skills=[
                Skill(name="Python", evidence="Skills: Python"),
                Skill(name="React", evidence="Skills: React"),
            ],
            projects=[
                Project(
                    name="Static Site",
                    description="Built a static brochure page with HTML and CSS.",
                    technologies=["HTML", "CSS"],
                    evidence="Static brochure page using HTML and CSS.",
                )
            ],
        )

        result = match_candidate(resume, jd)
        proj_cat = next(c for c in result.category_scores if c.category == "projects")
        self.assertEqual(proj_cat.score, 0.0)
        self.assertIn("0 JD skill(s) had direct evidence", proj_cat.explanation)
        self.assertIn("0 had related evidence", proj_cat.explanation)

    def test_education_compound_field_matching_and_unrelated_rejection(self) -> None:
        jd = JobDescriptionProfile(
            education=[
                JobEducation(
                    qualification="Bachelor's degree",
                    field_of_study=(
                        "Computer Science, Artificial Intelligence, "
                        "Information Technology, or a related engineering field."
                    ),
                )
            ]
        )

        # Matching B.E. CS & Engineering (AI & ML) -> 50% qual + 50% field = 100.0
        matching_resume = ResumeProfile(
            education=[
                Education(
                    institution="Tech University",
                    degree="B.E Computer Science & Engineering (AI & ML)",
                    field_of_study="Computer Science & Engineering (AI & ML)",
                )
            ]
        )
        res_match = match_candidate(matching_resume, jd)
        edu_match = next(c for c in res_match.category_scores if c.category == "education")
        self.assertEqual(edu_match.score, 100.0)

        # Unrelated B.A. in History -> 50% qual + 0% field = 50.0
        unrelated_resume = ResumeProfile(
            education=[
                Education(
                    institution="Arts College",
                    degree="B.A",
                    field_of_study="History",
                )
            ]
        )
        res_unrelated = match_candidate(unrelated_resume, jd)
        edu_unrelated = next(c for c in res_unrelated.category_scores if c.category == "education")
        self.assertEqual(edu_unrelated.score, 50.0)

    def test_generative_ai_project_related_partial_credit_only(self) -> None:
        jd = JobDescriptionProfile(
            required_skills=[JobSkill(name="Generative AI", importance="required")]
        )
        with_llm_rag = ResumeProfile(
            projects=[
                Project(
                    name="AI Academic & Career Assistant",
                    description="Built a semantic search assistant using RAG, Ollama, FAISS, and LLMs.",
                    technologies=["RAG", "Ollama", "FAISS", "LLMs"],
                    evidence="Implemented RAG assistant with LLMs and Ollama.",
                )
            ]
        )
        res_with = match_candidate(with_llm_rag, jd, related_match_score=50.0)
        proj_with = next(c for c in res_with.category_scores if c.category == "projects")
        self.assertEqual(proj_with.score, 50.0)
        self.assertIn("0 JD skill(s) had direct evidence", proj_with.explanation)
        self.assertIn("1 had related evidence", proj_with.explanation)

        # Absent from project evidence (only in resume.skills) -> 0.0 project score
        only_general_skills = ResumeProfile(
            skills=[Skill(name="RAG", evidence="Skills: RAG")],
            projects=[
                Project(
                    name="Calculator App",
                    description="Simple desktop calculator.",
                    technologies=["Tkinter"],
                    evidence="Desktop calculator in Tkinter.",
                )
            ],
        )
        res_without = match_candidate(only_general_skills, jd, related_match_score=50.0)
        proj_without = next(c for c in res_without.category_scores if c.category == "projects")
        self.assertEqual(proj_without.score, 0.0)

    def test_python_programming_and_llm_applications_matching(self) -> None:
        jd = JobDescriptionProfile(
            required_skills=[
                JobSkill(name="Python programming", importance="required"),
                JobSkill(name="Large Language Models (LLMs)", importance="required"),
                JobSkill(name="Scala", importance="required"),
            ]
        )
        resume = ResumeProfile(
            skills=[
                Skill(name="Python", evidence="Used Python for ML pipelines"),
                Skill(name="LLM Applications", evidence="Built LLM Applications with RAG"),
            ]
        )

        result = match_candidate(resume, jd, related_match_score=50.0)
        by_req = {sm.required_skill: sm for sm in result.skill_matches}

        # Python satisfies Python programming via explicit alias
        self.assertEqual(by_req["Python programming"].match_type, "exact")
        self.assertEqual(by_req["Python programming"].candidate_skill, "Python")
        self.assertEqual(by_req["Python programming"].match_score, 100.0)

        # LLM Applications receives partial related credit for Large Language Models (LLMs)
        self.assertEqual(by_req["Large Language Models (LLMs)"].match_type, "related")
        self.assertEqual(by_req["Large Language Models (LLMs)"].candidate_skill, "LLM Applications")
        self.assertEqual(by_req["Large Language Models (LLMs)"].match_score, 50.0)
        self.assertEqual(
            by_req["Large Language Models (LLMs)"].evidence,
            "Built LLM Applications with RAG",
        )

        # Unrelated skill remains missing
        self.assertEqual(by_req["Scala"].match_type, "missing")
        self.assertEqual(by_req["Scala"].match_score, 0.0)


if __name__ == "__main__":
    unittest.main()
