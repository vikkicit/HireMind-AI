"""Unit tests for explainable candidate matching Pydantic schemas."""

import unittest

from pydantic import ValidationError

from app.schemas.matching import (
    CandidateMatchResult,
    CandidateRankingResult,
    CategoryScore,
    SkillMatch,
)


class TestMatchingSchemas(unittest.TestCase):
    """Validate structure, bounds, literals, and default isolation for matching models."""

    def test_valid_matching_objects(self) -> None:
        exact_match = SkillMatch(
            required_skill="  Python  ",
            candidate_skill="Python",
            match_type="exact",
            match_score=100.0,
            evidence="Built REST APIs using Python.",
            explanation="Exact case-insensitive match found in resume.",
        )
        related_match = SkillMatch(
            required_skill="PostgreSQL",
            candidate_skill="SQL",
            match_type="related",
            match_score=70.0,
            evidence="Skills: SQL",
            explanation="Related relational database skill identified.",
        )
        missing_match = SkillMatch(
            required_skill="Docker",
            candidate_skill=None,
            match_type="missing",
            match_score=0.0,
            evidence=None,
            explanation="No supporting evidence found in resume.",
        )

        cat = CategoryScore(
            category="required_skills",
            weight=0.5,
            score=75.0,
            weighted_score=37.5,
            explanation="Matched 1 exact and 1 related skill out of 3.",
        )

        result = CandidateMatchResult(
            candidate_name="Alex Rivera",
            overall_score=72.5,
            skill_matches=[exact_match, related_match, missing_match],
            category_scores=[cat],
            strengths=["Strong Python API experience"],
            gaps=["Missing Docker experience"],
            explanation="Meets core Python requirement with partial database match.",
            review_recommended=True,
        )

        ranking = CandidateRankingResult(
            job_title="Backend Engineer",
            total_candidates=1,
            ranked_candidates=[result],
        )

        self.assertEqual(exact_match.required_skill, "Python")
        self.assertEqual(ranking.total_candidates, 1)
        self.assertEqual(ranking.ranked_candidates[0].overall_score, 72.5)
        self.assertTrue(ranking.ranked_candidates[0].review_recommended)

    def test_invalid_match_type_is_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            SkillMatch(
                required_skill="Python",
                match_type="partial",  # type: ignore[arg-type]
                match_score=50.0,
                explanation="Invalid match type.",
            )

    def test_invalid_scores_and_weights_are_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            SkillMatch(
                required_skill="Python",
                match_type="exact",
                match_score=105.0,
                explanation="Score above 100.",
            )

        with self.assertRaises(ValidationError):
            SkillMatch(
                required_skill="Python",
                match_type="missing",
                match_score=-1.0,
                explanation="Negative score.",
            )

        with self.assertRaises(ValidationError):
            CategoryScore(
                category="skills",
                weight=1.5,
                score=80.0,
                weighted_score=120.0,
                explanation="Weight and weighted_score out of range.",
            )

        with self.assertRaises(ValidationError):
            CategoryScore(
                category="skills",
                weight=0.5,
                score=-10.0,
                weighted_score=0.0,
                explanation="Negative category score.",
            )

        with self.assertRaises(ValidationError):
            CandidateMatchResult(
                overall_score=101.0,
                explanation="Overall score above 100.",
            )

        with self.assertRaises(ValidationError):
            CandidateRankingResult(
                job_title="Analyst",
                total_candidates=-1,
            )

    def test_independent_list_defaults_and_optional_fields(self) -> None:
        one = CandidateMatchResult(overall_score=50.0, explanation="Initial result.")
        two = CandidateMatchResult(overall_score=60.0, explanation="Second result.")

        self.assertIsNone(one.candidate_name)
        self.assertEqual(one.skill_matches, [])
        self.assertEqual(one.category_scores, [])
        self.assertEqual(one.strengths, [])
        self.assertEqual(one.gaps, [])
        self.assertTrue(one.review_recommended)

        self.assertIsNot(one.skill_matches, two.skill_matches)
        self.assertIsNot(one.category_scores, two.category_scores)
        self.assertIsNot(one.strengths, two.strengths)
        self.assertIsNot(one.gaps, two.gaps)

        rank_one = CandidateRankingResult(job_title=None, total_candidates=0)
        rank_two = CandidateRankingResult(job_title=None, total_candidates=0)
        self.assertIsNone(rank_one.job_title)
        self.assertIsNot(rank_one.ranked_candidates, rank_two.ranked_candidates)

    def test_protected_characteristics_and_extra_fields_ignored(self) -> None:
        result = CandidateMatchResult.model_validate(
            {
                "overall_score": 80.0,
                "explanation": "Strong fit based on skills.",
                "age": 30,
                "gender": "ignored",
                "email": "ignored@example.com",
                "phone": "+91-0000000000",
            }
        )
        dumped = result.model_dump()
        for key in ("age", "gender", "email", "phone"):
            self.assertNotIn(key, dumped)


if __name__ == "__main__":
    unittest.main()
