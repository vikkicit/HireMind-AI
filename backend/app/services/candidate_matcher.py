"""Deterministic, explainable candidate-to-job-description matching and scoring engine.

Design principles:
- Strictly role- and industry-agnostic: no hardcoded job titles or closed skill taxonomies.
- Uses exact normalized matching (with small common alias normalization) and ONLY
  explicitly supplied related-skill mappings — never weak fuzzy string similarity.
- Never fabricates candidate experience, qualifications, or certifications.
- Missing/unknown candidate information marks categories unassessed (excluded from
  the overall-score denominator) and sets review_recommended=True instead of
  penalizing candidates as unqualified.
- Never uses contact information (email, phone, links, location) or protected
  characteristics in scoring or ranking.
"""

import re
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from app.schemas.job_description import JobDescriptionProfile, JobSkill
from app.schemas.matching import (
    CandidateMatchResult,
    CandidateRankingResult,
    CategoryScore,
    SkillMatch,
)
from app.schemas.resume import ResumeProfile

DEFAULT_CATEGORY_WEIGHTS: Dict[str, float] = {
    "skills": 0.40,
    "projects": 0.25,
    "experience": 0.20,
    "education": 0.10,
    "certifications": 0.05,
}

# Small, extensible alias map normalizing common abbreviations/spellings.
DEFAULT_SKILL_ALIASES: Dict[str, str] = {
    "sklearn": "scikit learn",
    "scikit-learn": "scikit learn",
    "postgres": "postgresql",
    "psql": "postgresql",
    "js": "javascript",
    "ts": "typescript",
    "py": "python",
    "python programming": "python",
    "large language models (llms)": "llms",
    "large language model": "llm",
    "k8s": "kubernetes",
    "tf": "tensorflow",
    "node": "node.js",
    "nodejs": "node.js",
    "reactjs": "react",
    "react.js": "react",
    "nextjs": "next.js",
    "fast api": "fastapi",
    "aws": "amazon web services",
    "gcp": "google cloud platform",
    "google cloud": "google cloud platform",
    "ms excel": "excel",
    "microsoft excel": "excel",
    "powerbi": "power bi",
}

# Conservative, bidirectional related-skill relationships awarded partial credit.
# Extensible via the caller-supplied `related_skills` parameter.
DEFAULT_RELATED_SKILLS: Dict[str, Tuple[str, ...]] = {
    "machine learning": ("scikit-learn",),
    "deep learning": ("cnn",),
    "rest api development": ("fastapi",),
    "computer vision": ("opencv",),
    "generative ai": ("llm", "llms", "llm applications", "rag", "retrieval augmented generation", "ollama"),
    "llms": ("llm", "llm applications"),
}

_DEGREE_GROUPS: Tuple[Tuple[str, ...], ...] = (
    ("bachelor", "bachelors", "b.tech", "btech", "b.e", "be", "b.sc", "bsc", "bs", "b.a", "ba", "bca", "bba"),
    ("master", "masters", "m.tech", "mtech", "m.e", "me", "m.sc", "msc", "ms", "m.a", "ma", "mca", "mba"),
    ("phd", "ph.d", "doctorate", "doctoral"),
    ("diploma",),
    ("associate", "associates"),
)

_WHITESPACE_PATTERN = re.compile(r"\s+")
_SEPARATOR_PATTERN = re.compile(r"[-_/]+")
_NON_SKILL_PUNCT_PATTERN = re.compile(r"[^\w\s+#.]+")
_OR_SPLIT_PATTERN = re.compile(r"\s+\bor\b\s+", re.IGNORECASE)
_FIELD_SPLIT_PATTERN = re.compile(r"[,;]|\s+\bor\b\s+", re.IGNORECASE)

# Explicit, narrow field-of-study equivalences (no fuzzy matching).
_FIELD_EQUIVALENCES: Dict[str, Tuple[str, ...]] = {
    "computer science": ("computer science", "cse", "cs"),
    "artificial intelligence": ("artificial intelligence", "ai", "ai ml", "aiml"),
    "information technology": ("information technology", "it"),
}
_ENGINEERING_FIELD_TERMS: Tuple[str, ...] = (
    "engineering",
    "b.e",
    "b.tech",
    "btech",
    "m.e",
    "m.tech",
    "mtech",
)


def _normalize_text(text: str) -> str:
    """Lowercase and collapse separators/whitespace while keeping +, #, and dots."""
    lowered = text.strip().lower()
    cleaned = _SEPARATOR_PATTERN.sub(" ", lowered)
    cleaned = _NON_SKILL_PUNCT_PATTERN.sub(" ", cleaned)
    cleaned = re.sub(r"\.(?!\w)", " ", cleaned)
    return _WHITESPACE_PATTERN.sub(" ", cleaned).strip()


def _build_alias_map(extra_aliases: Optional[Mapping[str, str]]) -> Dict[str, str]:
    """Combine default aliases with any caller-supplied alias overrides."""
    merged: Dict[str, str] = {}
    for raw_key, raw_val in DEFAULT_SKILL_ALIASES.items():
        merged[_normalize_text(raw_key)] = _normalize_text(raw_val)
    if extra_aliases:
        for raw_key, raw_val in extra_aliases.items():
            merged[_normalize_text(raw_key)] = _normalize_text(raw_val)
    return merged


def _canonicalize(term: str, alias_map: Mapping[str, str]) -> str:
    """Normalize a skill/term and resolve any configured canonical alias."""
    norm = _normalize_text(term)
    return alias_map.get(norm, norm)


def _build_related_map(
    related_skills: Optional[Mapping[str, Iterable[str]]],
    alias_map: Mapping[str, str],
) -> Dict[str, set[str]]:
    """Build a canonicalized, bidirectional related-skill lookup."""
    mapping: Dict[str, set[str]] = {}

    def _add_pairs(pairs: Mapping[str, Iterable[str]]) -> None:
        for source, targets in pairs.items():
            src_canon = _canonicalize(source, alias_map)
            if not src_canon:
                continue
            for target in targets:
                tgt_canon = _canonicalize(target, alias_map)
                if not tgt_canon or tgt_canon == src_canon:
                    continue
                mapping.setdefault(src_canon, set()).add(tgt_canon)
                mapping.setdefault(tgt_canon, set()).add(src_canon)

    _add_pairs(DEFAULT_RELATED_SKILLS)
    if related_skills:
        _add_pairs(related_skills)
    return mapping


def _split_or_alternatives(skill_name: str) -> List[str]:
    """Split compound OR skill requirements (e.g., 'TensorFlow or PyTorch') into alternatives."""
    parts = [part.strip(" ,;") for part in _OR_SPLIT_PATTERN.split(skill_name.strip())]
    alternatives = [part for part in parts if part]
    return alternatives if len(alternatives) >= 2 else [skill_name.strip()]


def _term_in_text(term: str, text: str) -> bool:
    """Bounded case-insensitive match for a normalized term inside text."""
    norm_term = _normalize_text(term)
    norm_text = _normalize_text(text)
    if not norm_term or not norm_text:
        return False
    pattern = r"(?<![a-z0-9+#])" + re.escape(norm_term) + r"(?![a-z0-9+#])"
    return re.search(pattern, norm_text) is not None


def _collect_candidate_skills(
    resume: ResumeProfile,
    alias_map: Mapping[str, str],
) -> Dict[str, Tuple[str, Optional[str]]]:
    """Collect candidate skills from skills, projects, and experience (no contact/PII).

    Returns mapping of canonical_skill -> (display_name, evidence).
    """
    pool: Dict[str, Tuple[str, Optional[str]]] = {}

    for skill in resume.skills:
        canon = _canonicalize(skill.name, alias_map)
        if canon and canon not in pool:
            evidence = skill.evidence or f"Listed in skills: {skill.name}"
            pool[canon] = (skill.name, evidence)

    for proj in resume.projects:
        for tech in proj.technologies:
            canon = _canonicalize(tech, alias_map)
            if canon and canon not in pool:
                evidence = proj.evidence or (
                    f"Listed in project: {proj.name}" if proj.name else None
                )
                pool[canon] = (tech, evidence)

    for exp in resume.experience:
        for tech in exp.technologies:
            canon = _canonicalize(tech, alias_map)
            if canon and canon not in pool:
                label = exp.job_title or exp.company
                evidence = exp.evidence or (
                    f"Listed in experience: {label}" if label else None
                )
                pool[canon] = (tech, evidence)

    return pool


def _match_single_skill(
    jd_skill: JobSkill,
    candidate_pool: Mapping[str, Tuple[str, Optional[str]]],
    alias_map: Mapping[str, str],
    related_map: Mapping[str, set[str]],
    related_match_score: float,
) -> SkillMatch:
    """Match a JD skill (including OR alternatives) using exact or explicit related rules."""
    alternatives = _split_or_alternatives(jd_skill.name)
    is_compound_or = len(alternatives) > 1

    # 1. Exact / alias matches across alternatives
    exact_hits: List[Tuple[str, str, Optional[str]]] = []
    seen_exact: set[str] = set()
    for alt in alternatives:
        alt_canon = _canonicalize(alt, alias_map)
        if alt_canon in candidate_pool and alt_canon not in seen_exact:
            cand_name, evidence = candidate_pool[alt_canon]
            exact_hits.append((alt, cand_name, evidence))
            seen_exact.add(alt_canon)

    if exact_hits:
        matched_names = [cand_name for _, cand_name, _ in exact_hits]
        evidences = list(
            dict.fromkeys(ev for _, _, ev in exact_hits if ev and ev.strip())
        )
        candidate_skill_label = ", ".join(matched_names)
        combined_evidence = " | ".join(evidences) if evidences else None

        if is_compound_or:
            explanation = (
                f"Exact match for {jd_skill.importance} OR requirement '{jd_skill.name}' "
                f"satisfied by candidate skill(s): '{candidate_skill_label}'."
            )
        elif _normalize_text(matched_names[0]) == _normalize_text(jd_skill.name):
            explanation = (
                f"Exact match for {jd_skill.importance} skill '{jd_skill.name}'."
            )
        else:
            explanation = (
                f"Exact alias match for {jd_skill.importance} skill '{jd_skill.name}' "
                f"via '{matched_names[0]}'."
            )

        return SkillMatch(
            required_skill=jd_skill.name,
            candidate_skill=candidate_skill_label,
            match_type="exact",
            match_score=100.0,
            evidence=combined_evidence,
            explanation=explanation,
        )

    # 2. Explicit bidirectional related-skill matches (partial credit, requires evidence)
    for alt in alternatives:
        alt_canon = _canonicalize(alt, alias_map)
        related_targets = related_map.get(alt_canon, set())
        for cand_canon in sorted(related_targets):
            if cand_canon in candidate_pool:
                cand_name, evidence = candidate_pool[cand_canon]
                if not evidence or not evidence.strip():
                    continue
                if is_compound_or:
                    explanation = (
                        f"Related match for {jd_skill.importance} OR requirement '{jd_skill.name}' "
                        f"via explicitly related candidate skill '{cand_name}' (alternative: '{alt}')."
                    )
                else:
                    explanation = (
                        f"Related match for {jd_skill.importance} skill '{jd_skill.name}' "
                        f"via explicitly related skill '{cand_name}'."
                    )
                return SkillMatch(
                    required_skill=jd_skill.name,
                    candidate_skill=cand_name,
                    match_type="related",
                    match_score=related_match_score,
                    evidence=evidence,
                    explanation=explanation,
                )

    return SkillMatch(
        required_skill=jd_skill.name,
        candidate_skill=None,
        match_type="missing",
        match_score=0.0,
        evidence=None,
        explanation=(
            f"No exact or configured related match found for "
            f"{jd_skill.importance} skill '{jd_skill.name}'."
        ),
    )


def _score_skills_category(
    resume: ResumeProfile,
    jd: JobDescriptionProfile,
    alias_map: Mapping[str, str],
    related_map: Mapping[str, set[str]],
    related_match_score: float,
    required_skill_share: float,
) -> Tuple[List[SkillMatch], float, bool, str, bool]:
    """Evaluate required and preferred skills separately.

    Returns: (skill_matches, score, assessed, explanation, review_flag)
    """
    required = jd.required_skills
    preferred = jd.preferred_skills
    if not required and not preferred:
        return (
            [],
            0.0,
            False,
            "No skills were specified in the job description; category not assessed.",
            False,
        )

    candidate_pool = _collect_candidate_skills(resume, alias_map)
    if not candidate_pool:
        empty_matches = [
            SkillMatch(
                required_skill=skill.name,
                candidate_skill=None,
                match_type="missing",
                match_score=0.0,
                evidence=None,
                explanation="Candidate skill evidence is unavailable in the extracted resume.",
            )
            for skill in (*required, *preferred)
        ]
        return (
            empty_matches,
            0.0,
            False,
            "Candidate skills evidence is unavailable; category excluded from score normalization.",
            True,
        )

    req_matches = [
        _match_single_skill(s, candidate_pool, alias_map, related_map, related_match_score)
        for s in required
    ]
    pref_matches = [
        _match_single_skill(s, candidate_pool, alias_map, related_map, related_match_score)
        for s in preferred
    ]
    all_matches = req_matches + pref_matches

    req_avg = (
        sum(m.match_score for m in req_matches) / len(req_matches)
        if req_matches
        else 0.0
    )
    pref_avg = (
        sum(m.match_score for m in pref_matches) / len(pref_matches)
        if pref_matches
        else 0.0
    )

    if req_matches and pref_matches:
        score = req_avg * required_skill_share + pref_avg * (1.0 - required_skill_share)
    elif req_matches:
        score = req_avg
    else:
        score = pref_avg

    exact_count = sum(1 for m in all_matches if m.match_type == "exact")
    related_count = sum(1 for m in all_matches if m.match_type == "related")
    missing_req = sum(1 for m in req_matches if m.match_type == "missing")

    explanation = (
        f"Matched {exact_count} exact and {related_count} related skill(s) across "
        f"{len(req_matches)} required (avg {req_avg:.1f}) and "
        f"{len(pref_matches)} preferred (avg {pref_avg:.1f}) JD skills."
    )
    return all_matches, round(score, 2), True, explanation, missing_req > 0


def _score_projects_category(
    resume: ResumeProfile,
    jd: JobDescriptionProfile,
    alias_map: Mapping[str, str],
    related_map: Mapping[str, set[str]],
    related_match_score: float,
) -> Tuple[float, bool, str, bool]:
    """Evaluate documented project technologies and descriptions against JD skills."""
    jd_skills = list(jd.required_skills) + list(jd.preferred_skills)
    if not jd_skills:
        return (
            0.0,
            False,
            "No JD skill targets available to evaluate projects; category not assessed.",
            False,
        )

    if not resume.projects:
        return (
            0.0,
            False,
            "Project evidence is unavailable in the extracted resume; category excluded from overall score.",
            True,
        )

    # Build reverse alias lookup: canonical_term -> set of normalized terms/aliases
    reverse_aliases: Dict[str, set[str]] = {}
    for alias_key, alias_val in alias_map.items():
        reverse_aliases.setdefault(alias_val, set()).add(alias_key)

    def _project_has_term(
        canon_term: str,
        proj_techs: set[str],
        proj_text: str,
    ) -> bool:
        if canon_term in proj_techs:
            return True
        if not proj_text:
            return False
        if _term_in_text(canon_term, proj_text):
            return True
        for alt_alias in reverse_aliases.get(canon_term, ()):
            if _term_in_text(alt_alias, proj_text):
                return True
        return False

    # Keep each project's evidence scoped individually (never pull from resume.skills)
    project_records: List[Tuple[set[str], str]] = []
    for proj in resume.projects:
        proj_techs = {
            _canonicalize(tech, alias_map)
            for tech in proj.technologies
            if _canonicalize(tech, alias_map)
        }
        parts = [
            part
            for part in (proj.name, proj.description, proj.evidence)
            if part and part.strip()
        ]
        project_records.append((proj_techs, " ".join(parts)))

    # Deduplicate JD skills by canonicalized requirement text
    seen_jd: set[str] = set()
    unique_jd_skills: List[str] = []
    for s in jd_skills:
        canon = _canonicalize(s.name, alias_map)
        if canon and canon not in seen_jd:
            seen_jd.add(canon)
            unique_jd_skills.append(s.name)

    if not unique_jd_skills:
        return (
            0.0,
            False,
            "No JD skill targets available to evaluate projects; category not assessed.",
            False,
        )

    total_points = 0.0
    exact_hits = 0
    related_hits = 0
    for jd_skill_name in unique_jd_skills:
        alternatives = [
            _canonicalize(alt, alias_map)
            for alt in _split_or_alternatives(jd_skill_name)
        ]
        alternatives = [alt for alt in alternatives if alt]

        direct_match = any(
            _project_has_term(alt_canon, proj_techs, proj_text)
            for alt_canon in alternatives
            for proj_techs, proj_text in project_records
        )
        if direct_match:
            total_points += 100.0
            exact_hits += 1
            continue

        related_match = any(
            _project_has_term(rel_canon, proj_techs, proj_text)
            for alt_canon in alternatives
            for rel_canon in related_map.get(alt_canon, ())
            for proj_techs, proj_text in project_records
        )
        if related_match:
            total_points += related_match_score
            related_hits += 1

    score = round(total_points / len(unique_jd_skills), 2)
    explanation = (
        f"Across {len(resume.projects)} documented project(s), "
        f"{exact_hits} JD skill(s) had direct evidence and {related_hits} had related evidence "
        f"out of {len(unique_jd_skills)} unique JD skills."
    )
    return score, True, explanation, False


def _score_experience_category(
    resume: ResumeProfile,
    jd: JobDescriptionProfile,
    alias_map: Mapping[str, str],
) -> Tuple[float, bool, str, bool]:
    """Evaluate documented experience and numeric minimum years when explicitly available."""
    min_years = jd.experience.minimum_years
    has_jd_exp_desc = bool(jd.experience.description and jd.experience.description.strip())

    if min_years is not None:
        if resume.total_years_of_experience is None:
            return (
                0.0,
                False,
                "Candidate total years of experience is unavailable; unknown experience is not treated as zero.",
                True,
            )
        if min_years <= 0:
            return (
                100.0,
                True,
                f"Job specifies {min_years:g} minimum year(s); candidate documents {resume.total_years_of_experience:g} year(s).",
                False,
            )
        ratio = min(resume.total_years_of_experience / min_years, 1.0)
        score = round(ratio * 100.0, 2)
        if resume.total_years_of_experience >= min_years:
            explanation = (
                f"Candidate documents {resume.total_years_of_experience:g} year(s) of experience, "
                f"meeting the {min_years:g}-year minimum."
            )
            return score, True, explanation, False
        explanation = (
            f"Candidate documents {resume.total_years_of_experience:g} year(s) of experience "
            f"versus {min_years:g} year(s) minimum."
        )
        return score, True, explanation, True

    if not has_jd_exp_desc:
        return (
            0.0,
            False,
            "No experience requirement specified in the job description; category not assessed.",
            False,
        )

    if not resume.experience and resume.total_years_of_experience is None:
        return (
            0.0,
            False,
            "Experience evidence is unavailable in the extracted resume; category excluded from overall score.",
            True,
        )

    jd_skills = [
        _canonicalize(s.name, alias_map)
        for s in (*jd.required_skills, *jd.preferred_skills)
    ]
    exp_techs = {
        _canonicalize(tech, alias_map)
        for exp in resume.experience
        for tech in exp.technologies
    }
    exp_text = " ".join(
        part
        for exp in resume.experience
        for part in (exp.description, exp.evidence, exp.job_title)
        if part
    )
    if jd_skills:
        unique_jd = list(dict.fromkeys(jd_skills))
        matched = sum(
            1
            for s in unique_jd
            if s in exp_techs or (exp_text and _term_in_text(s, exp_text))
        )
        score = round((matched / len(unique_jd)) * 100.0, 2)
        explanation = (
            f"JD specifies qualitative experience without numeric minimum years; "
            f"{matched} of {len(unique_jd)} JD skill(s) appear in documented experience."
        )
        return score, True, explanation, True

    explanation = (
        f"Candidate documents {len(resume.experience)} experience entry(ies); "
        "JD specifies qualitative experience without numeric minimum years."
    )
    return 100.0, True, explanation, True


def _degree_group(text: Optional[str]) -> Optional[int]:
    """Map a degree/qualification string to a broad canonical degree level group."""
    if not text:
        return None
    norm = _normalize_text(text)
    for idx, group in enumerate(_DEGREE_GROUPS):
        for term in group:
            if _term_in_text(term, norm):
                return idx
    return None


def _split_field_alternatives(field_text: str) -> List[str]:
    """Split compound field-of-study requirements on commas, semicolons, and 'or'."""
    parts = [
        re.sub(r"^(?:a\s+|an\s+|or\s+|and\s+)+", "", part.strip(" ."))
        for part in _FIELD_SPLIT_PATTERN.split(field_text.strip())
    ]
    alternatives = [part for part in parts if part]
    return alternatives if alternatives else [field_text.strip()]


def _field_requirement_matches(req_field: str, cand_field_text: str) -> bool:
    """Match a JD field-of-study requirement (including compound alternatives) without fuzzy matching."""
    if not req_field or not cand_field_text:
        return False

    for alt in _split_field_alternatives(req_field):
        norm_alt = _normalize_text(alt)
        if not norm_alt:
            continue
        if _term_in_text(norm_alt, cand_field_text):
            return True
        for equiv_key, equiv_terms in _FIELD_EQUIVALENCES.items():
            if _term_in_text(equiv_key, norm_alt) or norm_alt in equiv_terms:
                if any(_term_in_text(term, cand_field_text) for term in equiv_terms):
                    return True
        if "related engineering" in norm_alt or "engineering field" in norm_alt:
            if any(_term_in_text(term, cand_field_text) for term in _ENGINEERING_FIELD_TERMS):
                return True
    return False


def _score_education_category(
    resume: ResumeProfile,
    jd: JobDescriptionProfile,
) -> Tuple[float, bool, str, bool]:
    """Evaluate documented education qualifications and fields against JD requirements."""
    if not jd.education:
        return (
            0.0,
            False,
            "No education requirements specified in the job description; category not assessed.",
            False,
        )

    if not resume.education:
        return (
            0.0,
            False,
            "Education evidence is unavailable in the extracted resume; category excluded from overall score.",
            True,
        )

    entry_scores: List[float] = []
    matched_count = 0

    for req in jd.education:
        need_qual = bool(req.qualification and req.qualification.strip())
        need_field = bool(req.field_of_study and req.field_of_study.strip())
        if not need_qual and not need_field:
            continue

        best = 0.0
        for edu in resume.education:
            qual_ok = False
            field_ok = False

            if need_qual:
                req_group = _degree_group(req.qualification)
                cand_group = _degree_group(edu.degree)
                if req_group is not None and cand_group is not None:
                    qual_ok = req_group == cand_group
                elif edu.degree and _term_in_text(req.qualification or "", edu.degree):
                    qual_ok = True

            if need_field:
                cand_field_text = " ".join(
                    p for p in (edu.field_of_study, edu.degree) if p
                )
                field_ok = _field_requirement_matches(
                    req.field_of_study or "", cand_field_text
                )

            if need_qual and need_field:
                candidate_score = (100.0 if qual_ok else 0.0) * 0.5 + (
                    100.0 if field_ok else 0.0
                ) * 0.5
            elif need_qual:
                candidate_score = 100.0 if qual_ok else 0.0
            else:
                candidate_score = 100.0 if field_ok else 0.0

            if candidate_score > best:
                best = candidate_score

        entry_scores.append(best)
        if best == 100.0:
            matched_count += 1

    if not entry_scores:
        return (
            0.0,
            False,
            "Education entries in JD lack specific qualification or field criteria; category not assessed.",
            False,
        )

    score = round(sum(entry_scores) / len(entry_scores), 2)
    explanation = (
        f"Matched {matched_count} of {len(entry_scores)} JD education requirement(s) "
        f"fully against {len(resume.education)} documented education entry(ies)."
    )
    return score, True, explanation, matched_count < len(entry_scores)


def _score_certifications_category(
    resume: ResumeProfile,
    jd: JobDescriptionProfile,
) -> Tuple[float, bool, str, bool]:
    """Compare documented certifications against JD certification requirements."""
    if not jd.certifications:
        return (
            0.0,
            False,
            "No certification requirements specified in the job description; category not assessed.",
            False,
        )

    if not resume.certifications:
        return (
            0.0,
            False,
            "Certification evidence is unavailable in the extracted resume; category excluded from overall score.",
            True,
        )

    cand_cert_names = [
        _normalize_text(cert.name) for cert in resume.certifications if cert.name
    ]
    matched = 0
    for req_cert in jd.certifications:
        norm_req = _normalize_text(req_cert)
        if not norm_req:
            continue
        if any(norm_req == cname or _term_in_text(norm_req, cname) for cname in cand_cert_names):
            matched += 1

    score = round((matched / len(jd.certifications)) * 100.0, 2)
    explanation = (
        f"Matched {matched} of {len(jd.certifications)} JD certification requirement(s) "
        f"against documented candidate certifications."
    )
    return score, True, explanation, matched < len(jd.certifications)


def _validate_weights(weights: Optional[Mapping[str, float]]) -> Dict[str, float]:
    """Return validated category weights containing all standard categories."""
    resolved = dict(DEFAULT_CATEGORY_WEIGHTS)
    if weights:
        for key, value in weights.items():
            if key not in DEFAULT_CATEGORY_WEIGHTS:
                raise ValueError(f"Unknown scoring category weight: '{key}'.")
            if value < 0 or value > 1:
                raise ValueError(f"Weight for '{key}' must be between 0 and 1.")
            resolved[key] = float(value)
    return resolved


def match_candidate(
    resume: ResumeProfile,
    job_description: JobDescriptionProfile,
    *,
    weights: Optional[Mapping[str, float]] = None,
    related_skills: Optional[Mapping[str, Iterable[str]]] = None,
    aliases: Optional[Mapping[str, str]] = None,
    related_match_score: float = 50.0,
    required_skill_share: float = 0.75,
) -> CandidateMatchResult:
    """Evaluate a single ResumeProfile against a JobDescriptionProfile with full explanations."""
    if not (0.0 <= related_match_score <= 100.0):
        raise ValueError("related_match_score must be between 0 and 100.")
    if not (0.0 <= required_skill_share <= 1.0):
        raise ValueError("required_skill_share must be between 0 and 1.")

    resolved_weights = _validate_weights(weights)
    alias_map = _build_alias_map(aliases)
    related_map = _build_related_map(related_skills, alias_map)

    (
        skill_matches,
        skills_score,
        skills_assessed,
        skills_expl,
        skills_review,
    ) = _score_skills_category(
        resume,
        job_description,
        alias_map,
        related_map,
        related_match_score,
        required_skill_share,
    )
    proj_score, proj_assessed, proj_expl, proj_review = _score_projects_category(
        resume, job_description, alias_map, related_map, related_match_score
    )
    exp_score, exp_assessed, exp_expl, exp_review = _score_experience_category(
        resume, job_description, alias_map
    )
    edu_score, edu_assessed, edu_expl, edu_review = _score_education_category(
        resume, job_description
    )
    cert_score, cert_assessed, cert_expl, cert_review = _score_certifications_category(
        resume, job_description
    )

    raw_categories = [
        ("skills", skills_score, skills_assessed, skills_expl, skills_review),
        ("projects", proj_score, proj_assessed, proj_expl, proj_review),
        ("experience", exp_score, exp_assessed, exp_expl, exp_review),
        ("education", edu_score, edu_assessed, edu_expl, edu_review),
        ("certifications", cert_score, cert_assessed, cert_expl, cert_review),
    ]

    assessed_weight = sum(
        resolved_weights[name] for name, _, assessed, _, _ in raw_categories if assessed
    )

    category_scores: List[CategoryScore] = []
    overall_score = 0.0
    for name, score, assessed, explanation, _ in raw_categories:
        weight = resolved_weights[name]
        if assessed and assessed_weight > 0:
            weighted_contribution = round(score * (weight / assessed_weight), 2)
            overall_score += score * (weight / assessed_weight)
        else:
            weighted_contribution = 0.0
        category_scores.append(
            CategoryScore(
                category=name,
                weight=weight,
                score=score,
                weighted_score=weighted_contribution,
                explanation=explanation,
            )
        )

    overall_score = round(min(max(overall_score, 0.0), 100.0), 2)

    strengths: List[str] = []
    gaps: List[str] = []

    for sm in skill_matches:
        if sm.match_type == "exact":
            strengths.append(f"Exact skill match: {sm.required_skill}")
        elif sm.match_type == "related":
            strengths.append(
                f"Related skill match: {sm.required_skill} (via {sm.candidate_skill})"
            )
        else:
            if skills_assessed:
                gaps.append(f"Missing skill: {sm.required_skill}")

    if exp_assessed and exp_score == 100.0 and job_description.experience.minimum_years is not None:
        strengths.append("Meets documented minimum years of experience.")
    elif not exp_assessed and job_description.experience.minimum_years is not None:
        gaps.append("Experience years unavailable; manual review needed.")
    elif exp_assessed and exp_score < 100.0 and job_description.experience.minimum_years is not None:
        gaps.append("Documented experience years below JD minimum.")

    if not edu_assessed and job_description.education:
        gaps.append("Education evidence unavailable; manual review needed.")
    elif edu_assessed and edu_score == 100.0:
        strengths.append("Meets documented education requirement(s).")

    if not cert_assessed and job_description.certifications:
        gaps.append("Certification evidence unavailable; manual review needed.")
    elif cert_assessed and cert_score == 100.0:
        strengths.append("Meets documented certification requirement(s).")

    assessed_names = [name for name, _, assessed, _, _ in raw_categories if assessed]
    unassessed_names = [name for name, _, assessed, _, _ in raw_categories if not assessed]

    review_recommended = (
        assessed_weight == 0
        or any(review_flag for _, _, _, _, review_flag in raw_categories)
    )

    if assessed_weight == 0:
        overall_explanation = (
            "No categories could be reliably assessed from the available resume and JD data; "
            "human review is required."
        )
    else:
        overall_explanation = (
            f"Overall score {overall_score:.2f}/100 calculated across assessed categories "
            f"({', '.join(assessed_names)}) with weights normalized to 100%."
        )
        if unassessed_names:
            overall_explanation += (
                f" Unassessed categories excluded from denominator: "
                f"{', '.join(unassessed_names)}."
            )

    # contact_info.name is copied solely for display and never used in scoring
    return CandidateMatchResult(
        candidate_name=resume.contact_info.name,
        overall_score=overall_score,
        skill_matches=skill_matches,
        category_scores=category_scores,
        strengths=strengths,
        gaps=gaps,
        explanation=overall_explanation,
        review_recommended=review_recommended,
    )


def rank_candidates(
    resumes: Sequence[ResumeProfile],
    job_description: JobDescriptionProfile,
    *,
    weights: Optional[Mapping[str, float]] = None,
    related_skills: Optional[Mapping[str, Iterable[str]]] = None,
    aliases: Optional[Mapping[str, str]] = None,
    related_match_score: float = 50.0,
    required_skill_share: float = 0.75,
) -> CandidateRankingResult:
    """Match and rank multiple ResumeProfiles against a JobDescriptionProfile, highest score first."""
    results = [
        match_candidate(
            resume,
            job_description,
            weights=weights,
            related_skills=related_skills,
            aliases=aliases,
            related_match_score=related_match_score,
            required_skill_share=required_skill_share,
        )
        for resume in resumes
    ]
    results.sort(key=lambda item: item.overall_score, reverse=True)

    return CandidateRankingResult(
        job_title=job_description.job_title,
        total_candidates=len(results),
        ranked_candidates=results,
    )
