# HireMind AI – Intelligent AI Recruitment Agent

HireMind AI is a full-stack AI recruitment assistant designed to help HR teams parse candidate resumes, analyze job descriptions, rank candidates with explainable scoring, manage hiring decisions, generate professional job descriptions, and recommend suitable job-posting platforms.

## Planned Capabilities

1. Bulk resume upload in PDF and DOCX formats.
2. Universal job description (JD) input across roles and industries.
3. Structured extraction of candidate details and skills from resumes.
4. JD analysis to identify required skills and qualifications.
5. Hybrid candidate-to-JD comparison using exact skill matching and semantic similarity.
6. Explainable candidate scoring and ranking with matched, partially matched, and missing skills plus resume evidence.
7. Manual HR workflow actions to shortlist, hold, or reject candidates.
8. AI-assisted job description generation from HR inputs.
9. Job-posting platform recommendations (e.g., LinkedIn, Naukri, Indeed).

## Planned Technology Stack

| Layer | Technology |
| --- | --- |
| Frontend | Next.js, TypeScript, Tailwind CSS |
| Backend | Python, FastAPI |
| AI | Gemini API |
| Resume Parsing | PyMuPDF, python-docx |
| Semantic Matching | Sentence Transformers |
| Database | Supabase PostgreSQL |
| File Storage | Supabase Storage |

## Repository Structure

- `frontend/` – Next.js application (UI, routing, API client, types, hooks).
- `backend/` – FastAPI service (API endpoints, core config, schemas, models, AI/parsing services, tests).
- `docs/` – Architecture notes, API contracts, and database schema documentation.
- `.gitignore` – Excludes secrets, dependencies, build artifacts, caches, and local files from Git.

## Current Status

Initial project scaffolding only. No dependencies have been installed and no application logic has been implemented yet.
