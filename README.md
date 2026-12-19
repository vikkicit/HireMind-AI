# HireMind AI – Intelligent AI Recruitment Agent

HireMind AI is a full-stack AI recruitment assistant built with **Next.js (TypeScript, Tailwind CSS)** and **FastAPI (Python)** powered by the **Google Gemini API**. It parses candidate resumes, analyzes job descriptions, matches and ranks candidates with explainable scoring, generates grounded job postings, and recommends suitable recruitment platforms.

---

## Implemented Features

1. **Bulk Resume Upload & Grounded Extraction**
   - Upload one or more PDF/DOCX resumes (up to 20 files per batch).
   - Parses text locally with `PyMuPDF` and `python-docx`.
   - Extracts structured `ResumeProfile` JSON via Gemini with strict grounding checks and per-file error reporting.
2. **Job Description Analyzer**
   - Accepts free-text job descriptions (up to 30,000 characters) across any role or industry.
   - Extracts structured `JobDescriptionProfile` data (`required_skills`, `preferred_skills`, `responsibilities`, `education`, `experience`, `certifications`, and metadata) via Gemini.
3. **Explainable Candidate Matching & Ranking**
   - Deterministic, role-agnostic matching engine (`candidate_matcher.py`) with no hardcoded job titles.
   - Supports exact normalized matching, alias normalization (e.g., `Python` ↔ `Python programming`, `postgres` ↔ `PostgreSQL`, `sklearn` ↔ `scikit-learn`), compound `OR` requirements (e.g., `TensorFlow or PyTorch`), and configurable bidirectional related-skill partial credit (e.g., `Machine Learning ↔ Scikit-learn`, `Deep Learning ↔ CNN`, `REST API development ↔ FastAPI`, `Computer Vision ↔ OpenCV`, `Generative AI ↔ LLM/LLMs/LLM Applications/RAG/Ollama`).
   - Education matching splits compound `field_of_study` lists on commas and `or` with narrow explicit equivalences (preserving 50% qualification + 50% field scoring).
   - Project scoring evaluates each project's own `name`, `technologies`, `description`, and `evidence` (never counting general `resume.skills` as project evidence).
   - Normalizes overall scores over assessed categories only and flags `review_recommended` when candidate data is missing.
4. **AI Job Posting Generator (Phase 7.4)**
   - Generates structured, editable job postings strictly from HR-provided inputs (`job_title`, `company`, `location`, `employment_type`, `experience_level`, `required_skills`, `preferred_skills`, `responsibilities`, `additional_details`).
   - Prohibits inventing salary, benefits, company details, or unprovided requirements.
   - Includes validation, loading/error states, editable output, and copy-to-clipboard support in the frontend.
5. **Recruitment Platform Recommendation (Phase 7.5)**
   - Heuristic, explainable ranking of recruitment platforms (`LinkedIn`, `Naukri`, `Indeed`, `Wellfound`, `Internshala`, `Upwork`) based on role title, seniority/experience level, location, skills, and employment type.
   - Automatically displayed after job posting generation with reasons, suitable audience, potential limitations, and an explicit disclaimer (no real-time reach or hiring statistics claimed).

---

## Verified Technology Stack

| Layer | Technology |
| --- | --- |
| Frontend | Next.js `^15.3.0`, React `^19.0.0`, TypeScript `^5.7.0`, Tailwind CSS `^4.0.0`, `lucide-react` |
| Backend | Python, FastAPI `>=0.115.0`, Uvicorn, Pydantic Settings, `python-dotenv`, `python-multipart` |
| AI | Google Gemini API via `google-genai >=1.0.0` |
| Resume Parsing | `PyMuPDF >=1.24.0`, `python-docx >=1.1.0` |
| Testing | Python `unittest` (80 backend tests), Next.js `build` / ESLint / TypeScript check |

---

## API Endpoints

Base URL (local development): `http://127.0.0.1:8000` (OpenAPI 3.0.3 Swagger UI at `/docs`).

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/` | API root message and link to `/docs`. |
| `GET` | `/health` | Service health check. |
| `POST` | `/api/v1/resumes/upload` | Upload PDF/DOCX resumes and extract structured `ResumeProfile` objects. |
| `POST` | `/api/v1/jobs/analyze` | Analyze raw job description text into a structured `JobDescriptionProfile`. |
| `POST` | `/api/v1/jobs/generate` | Generate a grounded, validated `GeneratedJobPosting` from HR inputs. |
| `POST` | `/api/v1/jobs/recommend-platforms` | Return ranked, explainable recruitment platform recommendations. |
| `POST` | `/api/v1/matching/analyze` | Match and rank structured candidate resumes against a `JobDescriptionProfile`. |

---

## Repository Structure

```text
HireMind-AI/
├── backend/
│   ├── app/
│   │   ├── api/v1/endpoints/   # FastAPI routers (resumes, jobs, matching)
│   │   ├── core/               # Environment configuration (config.py)
│   │   ├── schemas/            # Pydantic v2 schemas
│   │   ├── services/           # Parsers, Gemini extractors/generator, matcher, recommender
│   │   └── main.py             # FastAPI app & OpenAPI 3.0.3 customization
│   ├── tests/                  # unittest suite (80 tests)
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/                # Next.js App Router pages & styles
│   │   ├── components/         # Dashboard, JD Analyzer/Generator, Resume Upload, Ranking UI
│   │   ├── lib/                # API client utilities
│   │   └── types/              # TypeScript interfaces mirroring backend schemas
│   └── package.json
├── .gitignore
└── README.md
```

---

## Windows Setup Instructions

### 1. Environment Variables
Create `backend/.env` (never commit this file — it is ignored by `.gitignore`):

```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
GEMINI_TIMEOUT_SECONDS=30.0
ENVIRONMENT=development
DEBUG=true
```

Optional placeholders already defined in `backend/app/core/config.py` for future work (not currently connected):
- `SUPABASE_URL`
- `SUPABASE_KEY`

### 2. Backend Setup (PowerShell)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```
The backend will run at `http://127.0.0.1:8000` (Swagger UI: `http://127.0.0.1:8000/docs`).

### 3. Frontend Setup (PowerShell)
```powershell
cd frontend
npm install
npm run dev
```
The frontend will run at `http://localhost:3000`.

---

## Running Tests & Checks

### Backend Test Suite
```powershell
cd backend
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
Latest verified result: **`Ran 80 tests — OK`**.

### Frontend Build, Lint & Type Check
```powershell
cd frontend
npm run build
```
Latest verified result: **Compiled successfully, lint and types valid**.

---

## Current Limitations

- **No database or file persistence:** Uploaded resumes, extracted profiles, and generated postings are processed in memory per request. Supabase (`SUPABASE_URL` / `SUPABASE_KEY`) is configured only as placeholder settings and is **not** implemented.
- **No Sentence Transformers / vector search:** Candidate matching is deterministic (normalized exact, alias, OR-alternative, and explicit bidirectional related-skill matching), not embedding-based semantic search.
- **No automatic external publishing:** Recruitment platform recommendations are advisory only; the app does not connect to or auto-publish to LinkedIn, Naukri, Indeed, or other job boards.
- **Extraction dependency:** Match quality depends on the structured fields extracted by Gemini from the uploaded resume; if a skill is omitted during extraction, the matcher will treat it as missing.
- **No authentication / user accounts:** Intended for local development and evaluation.
