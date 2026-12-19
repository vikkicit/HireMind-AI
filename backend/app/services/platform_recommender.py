"""Deterministic, explainable recruitment platform recommendation service.

Design notes:
- Evaluates job title, seniority/experience level, location, skills, and employment type.
- Does NOT claim real-time platform performance, reach, traffic, or hiring statistics.
- Does NOT perform automatic publishing or connect to external accounts.
"""

from typing import List, Set

from app.schemas.job_description import (
    PlatformRecommendation,
    PlatformRecommendationRequest,
    PlatformRecommendationResponse,
)

_TECH_KEYWORDS: Set[str] = {
    "python", "java", "javascript", "typescript", "react", "angular", "node",
    "fastapi", "django", "flask", "sql", "postgresql", "mysql", "mongodb",
    "docker", "kubernetes", "aws", "gcp", "azure", "machine learning", "ml",
    "deep learning", "ai", "pytorch", "tensorflow", "nlp", "llm", "llms",
    "rag", "opencv", "data science", "data engineer", "software", "engineer",
    "developer", "devops", "backend", "frontend", "full stack", "fullstack",
}

_INDIA_LOCATION_KEYWORDS: Set[str] = {
    "india", "bengaluru", "bangalore", "hyderabad", "chennai", "mumbai",
    "pune", "delhi", "noida", "gurgaon", "gurugram", "kolkata", "kochi",
}


def _has_any(text: str, keywords: Set[str]) -> bool:
    lowered = text.lower()
    return any(kw in lowered for kw in keywords)


def recommend_platforms(
    payload: PlatformRecommendationRequest,
) -> PlatformRecommendationResponse:
    """Return ranked, explainable recruitment platform recommendations."""
    title = payload.job_title.strip()
    location = (payload.location or "").strip()
    employment_type = (payload.employment_type or "").strip()
    experience_level = (payload.experience_level or "").strip()
    all_skills = [s.strip() for s in (*payload.required_skills, *payload.preferred_skills) if s.strip()]

    combined_text = " ".join([title, *all_skills]).lower()
    is_tech = _has_any(combined_text, _TECH_KEYWORDS)
    is_remote = "remote" in location.lower()
    is_india = _has_any(location, _INDIA_LOCATION_KEYWORDS)
    is_intern = "intern" in employment_type.lower() or "intern" in title.lower()
    is_contract = any(
        term in employment_type.lower() for term in ("contract", "freelance", "part-time")
    )
    is_entry = any(
        term in experience_level.lower()
        for term in ("entry", "fresher", "junior", "0-", "0–", "graduate")
    )
    is_senior = any(
        term in experience_level.lower()
        for term in ("senior", "lead", "staff", "principal", "manager", "director")
    )

    recommendations: List[PlatformRecommendation] = []

    # 1. LinkedIn
    li_score = 72.0
    li_reasons = ["Broadly suited for professional roles and structured recruiter outreach."]
    if is_tech:
        li_score += 8.0
        li_reasons.append("Strong fit for roles listing technical skills and portfolio-driven profiles.")
    if is_senior:
        li_score += 10.0
        li_reasons.append("Particularly useful for experienced, lead, or senior hiring.")
    if is_remote:
        li_score += 4.0
        li_reasons.append("Supports location-flexible and remote role discovery.")
    recommendations.append(
        PlatformRecommendation(
            platform_name="LinkedIn",
            recommendation_score=min(li_score, 96.0),
            reasons=li_reasons,
            suitable_audience="Mid-to-senior professionals, technical specialists, and corporate roles.",
            potential_limitations=[
                "Higher competition for visibility on sponsored job slots.",
                "May yield lower response rates for short-term or entry-level gigs.",
            ],
        )
    )

    # 2. Naukri
    naukri_score = 52.0
    naukri_reasons = ["Commonly used for general white-collar and IT hiring."]
    if is_india:
        naukri_score += 32.0
        naukri_reasons.append(f"Location '{location}' aligns with Naukri's core regional focus in India.")
    elif not location:
        naukri_score += 10.0
        naukri_reasons.append("No location specified; consider Naukri if hiring within India.")
    if is_tech:
        naukri_score += 6.0
        naukri_reasons.append("Supports filtering by specific technical skills and experience bands.")
    recommendations.append(
        PlatformRecommendation(
            platform_name="Naukri",
            recommendation_score=min(naukri_score, 94.0),
            reasons=naukri_reasons,
            suitable_audience="Active job seekers in India across IT, engineering, and business functions.",
            potential_limitations=[
                "Less effective for candidates located outside India.",
                "High application volume may require careful screening.",
            ],
        )
    )

    # 3. Indeed
    indeed_score = 68.0
    indeed_reasons = ["General-purpose job board supporting a wide range of industries and employment types."]
    if is_entry or is_intern:
        indeed_score += 10.0
        indeed_reasons.append("Practical for entry-level, early-career, and general hiring.")
    if location:
        indeed_score += 6.0
        indeed_reasons.append(f"Supports location-based filtering for '{location}'.")
    recommendations.append(
        PlatformRecommendation(
            platform_name="Indeed",
            recommendation_score=min(indeed_score, 90.0),
            reasons=indeed_reasons,
            suitable_audience="Broad mix of active applicants across entry-level, mid-level, and operational roles.",
            potential_limitations=[
                "Less specialized for niche technical or senior leadership searches.",
                "Listings often attract a high ratio of unqualified applications.",
            ],
        )
    )

    # 4. Wellfound (startup / tech)
    if is_tech or is_remote or is_entry:
        wf_score = 60.0
        wf_reasons = ["Focused on startup and technology roles."]
        if is_tech:
            wf_score += 12.0
            wf_reasons.append("Aligns well with roles specifying software, data, or AI/ML skills.")
        if is_remote:
            wf_score += 8.0
            wf_reasons.append("Frequently used by candidates seeking remote startup roles.")
        recommendations.append(
            PlatformRecommendation(
                platform_name="Wellfound",
                recommendation_score=min(wf_score, 88.0),
                reasons=wf_reasons,
                suitable_audience="Engineers, designers, and early-to-mid-career candidates interested in startups.",
                potential_limitations=[
                    "Narrower audience for large enterprise or non-tech roles.",
                    "Candidates typically expect clear role scope and company details.",
                ],
            )
        )

    # 5. Internshala (internships / entry-level in India)
    if is_intern or (is_entry and is_india):
        in_score = 78.0 if is_intern else 66.0
        in_reasons = [
            "Dedicated to internships, student hiring, and fresher/entry-level roles."
        ]
        if is_india:
            in_score += 10.0
            in_reasons.append(f"Location '{location}' aligns with its primary student/graduate market in India.")
        recommendations.append(
            PlatformRecommendation(
                platform_name="Internshala",
                recommendation_score=min(in_score, 92.0),
                reasons=in_reasons,
                suitable_audience="University students, recent graduates, and early-career applicants.",
                potential_limitations=[
                    "Not suitable for mid-to-senior or specialized leadership roles.",
                    "Primarily focused on India.",
                ],
            )
        )

    # 6. Contract / freelance boards
    if is_contract:
        up_score = 74.0
        up_reasons = [
            f"Employment type '{employment_type}' fits project-based and contract marketplaces."
        ]
        if is_remote:
            up_score += 8.0
            up_reasons.append("Well suited for remote contract engagements.")
        recommendations.append(
            PlatformRecommendation(
                platform_name="Upwork",
                recommendation_score=min(up_score, 86.0),
                reasons=up_reasons,
                suitable_audience="Independent contractors, freelancers, and part-time specialists.",
                potential_limitations=[
                    "Less suitable for long-term full-time employment.",
                    "Requires clear project scope and milestone definitions.",
                ],
            )
        )

    recommendations.sort(key=lambda r: r.recommendation_score, reverse=True)

    return PlatformRecommendationResponse(
        job_title=title,
        total_platforms=len(recommendations),
        recommendations=recommendations,
    )
