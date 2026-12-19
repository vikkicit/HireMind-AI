"use client";

import { useState } from "react";
import {
  ArrowRight,
  BarChart3,
  Briefcase,
  CheckCircle2,
  FileText,
  FileUp,
  Scale,
  Users,
} from "lucide-react";

import { type HrDecision } from "@/components/features/CandidateDetailPanel";
import { CandidateRankingPanel } from "@/components/features/CandidateRankingPanel";
import { DashboardHeader } from "@/components/features/DashboardHeader";
import { JobDescriptionPanel } from "@/components/features/JobDescriptionPanel";
import {
  ResumeUploadPanel,
  type UploadedResumeEntry,
} from "@/components/features/ResumeUploadPanel";
import { Sidebar } from "@/components/ui/Sidebar";
import { StatCard } from "@/components/ui/StatCard";
import type { JobDescriptionProfile } from "@/types/job";
import type { CandidateRankingResult } from "@/types/matching";

const OVERVIEW_STATS = [
  {
    label: "Total Resumes",
    value: 0,
    icon: FileText,
    hint: "Uploaded in this session",
  },
  {
    label: "Candidates Analyzed",
    value: 0,
    icon: Users,
    hint: "Parsed with structured profiles",
  },
  {
    label: "Shortlisted",
    value: 0,
    icon: CheckCircle2,
    hint: "Marked for HR follow-up",
  },
  {
    label: "Jobs Created",
    value: 0,
    icon: Briefcase,
    hint: "Analyzed job descriptions",
  },
];

const WORKFLOW_STEPS = [
  {
    step: "Step 1",
    title: "Analyze Job Description",
    description:
      "Paste any job description across roles or industries to extract required skills, preferred qualifications, and experience criteria.",
    icon: Briefcase,
  },
  {
    step: "Step 2",
    title: "Upload Resumes",
    description:
      "Upload PDF or DOCX candidate resumes in batches. Each file is parsed independently into evidence-grounded structured profiles.",
    icon: FileUp,
  },
  {
    step: "Step 3",
    title: "Match & Rank Candidates",
    description:
      "Compare candidates against the job description with explainable scores, skill matches, missing gaps, and review indicators.",
    icon: Scale,
  },
];

export function RecruitmentDashboard() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [jobProfile, setJobProfile] = useState<JobDescriptionProfile | null>(
    null
  );
  const [uploadedResumes, setUploadedResumes] = useState<UploadedResumeEntry[]>(
    []
  );
  const [rankingResult, setRankingResult] =
    useState<CandidateRankingResult | null>(null);
  const [rankingStale, setRankingStale] = useState(false);
  const [decisions, setDecisions] = useState<Record<string, HrDecision>>({});

  const handleJobAnalyzed = (profile: JobDescriptionProfile) => {
    setJobProfile(profile);
    if (rankingResult !== null) {
      setRankingStale(true);
    }
  };

  const handleResumesUploaded = (newEntries: UploadedResumeEntry[]) => {
    setUploadedResumes((prev) => {
      const existingIds = new Set(prev.map((entry) => entry.id));
      const uniqueNew = newEntries.filter((entry) => {
        if (existingIds.has(entry.id)) {
          return false;
        }
        existingIds.add(entry.id);
        return true;
      });
      if (uniqueNew.length > 0 && rankingResult !== null) {
        setRankingStale(true);
      }
      return uniqueNew.length > 0 ? [...prev, ...uniqueNew] : prev;
    });
  };

  const handleRankingComplete = (result: CandidateRankingResult) => {
    setRankingResult(result);
    setRankingStale(false);
  };

  const handleDecisionChange = (candidateKey: string, decision: HrDecision) => {
    setDecisions((prev) => ({
      ...prev,
      [candidateKey]: decision,
    }));
  };

  const shortlistedCount = Object.values(decisions).filter(
    (d) => d === "shortlist"
  ).length;

  const overviewStats = OVERVIEW_STATS.map((stat) => {
    if (stat.label === "Jobs Created") {
      return { ...stat, value: jobProfile ? 1 : 0 };
    }
    if (stat.label === "Total Resumes") {
      return {
        ...stat,
        value: uploadedResumes.length,
        hint: "Successful profiles in session",
      };
    }
    if (stat.label === "Candidates Analyzed") {
      return {
        ...stat,
        value: rankingResult ? rankingResult.total_candidates : 0,
        hint: rankingStale ? "Outdated — re-run matching" : "Matched against JD",
      };
    }
    if (stat.label === "Shortlisted") {
      return {
        ...stat,
        value: shortlistedCount,
        hint: "Session-only HR decisions",
      };
    }
    return stat;
  });

  const handleStartRecruitment = () => {
    const workspace = document.getElementById("recruitment-workspace");
    if (workspace) {
      workspace.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  };

  return (
    <div className="flex min-h-screen bg-[#f6f7f9] text-slate-900">
      <Sidebar
        activeItem="dashboard"
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <DashboardHeader
          title="Recruitment Dashboard"
          description="Evidence-based resume screening and candidate evaluation workspace."
          onOpenMenu={() => setSidebarOpen(true)}
        />

        <main className="mx-auto w-full max-w-6xl flex-1 space-y-6 px-4 py-6 sm:px-6 lg:px-8">
          {/* Overview stat cards */}
          <section id="overview" aria-label="Recruitment overview metrics">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
              {overviewStats.map((stat) => (
                <StatCard
                  key={stat.label}
                  label={stat.label}
                  value={stat.value}
                  icon={stat.icon}
                  hint={stat.hint}
                />
              ))}
            </div>
          </section>

          {/* Welcome & workflow introduction */}
          <section
            aria-labelledby="welcome-heading"
            className="rounded-2xl border border-slate-200/90 bg-white p-6 shadow-[0_1px_2px_rgba(15,23,42,0.04)] sm:p-8"
          >
            <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-center">
              <div className="max-w-2xl">
                <div className="inline-flex items-center gap-2 rounded-full border border-indigo-200/80 bg-indigo-50/80 px-3 py-1 text-[11px] font-semibold tracking-wide text-indigo-700">
                  <BarChart3 className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>Explainable AI Hiring Workflow</span>
                </div>
                <h2
                  id="welcome-heading"
                  className="mt-4 text-2xl font-semibold tracking-tight text-slate-950 sm:text-[26px]"
                >
                  Welcome to HireMind AI
                </h2>
                <p className="mt-2 text-sm leading-relaxed text-slate-600">
                  Streamline initial resume screening without sacrificing
                  transparency. Analyze any job description, extract verified
                  candidate details from PDF or DOCX resumes, and review ranked
                  matches backed by source evidence.
                </p>
              </div>

              <div className="shrink-0">
                <button
                  type="button"
                  onClick={handleStartRecruitment}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-slate-900 px-5 py-2.5 text-sm font-medium text-white shadow-xs transition-all hover:bg-indigo-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 sm:w-auto"
                >
                  <span>Start Recruitment</span>
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </button>
              </div>
            </div>

            {/* Three workflow steps */}
            <div className="mt-7 grid grid-cols-1 gap-4 md:grid-cols-3">
              {WORKFLOW_STEPS.map(({ step, title, description, icon: Icon }) => (
                <article
                  key={step}
                  className="flex flex-col rounded-xl border border-slate-200/80 bg-slate-50/60 p-5 transition-colors hover:border-indigo-200/80 hover:bg-white"
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200/90 bg-white text-indigo-600 shadow-[0_1px_2px_rgba(15,23,42,0.03)]">
                      <Icon className="h-[18px] w-[18px]" aria-hidden="true" />
                    </div>
                    <span className="rounded-md bg-white px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-slate-500 ring-1 ring-slate-200/90">
                      {step}
                    </span>
                  </div>
                  <h3 className="mt-4 text-sm font-semibold text-slate-950">
                    {title}
                  </h3>
                  <p className="mt-1.5 text-[13px] leading-relaxed text-slate-600">
                    {description}
                  </p>
                </article>
              ))}
            </div>
          </section>

          {/* Recruitment workspace */}
          <div id="recruitment-workspace" className="scroll-mt-24 space-y-6">
            <JobDescriptionPanel
              profile={jobProfile}
              onAnalyzed={handleJobAnalyzed}
            />
            <ResumeUploadPanel
              retainedResumes={uploadedResumes}
              onResumesUploaded={handleResumesUploaded}
            />
            <CandidateRankingPanel
              jobProfile={jobProfile}
              retainedResumes={uploadedResumes}
              rankingResult={rankingResult}
              isStale={rankingStale}
              decisions={decisions}
              onRankingComplete={handleRankingComplete}
              onDecisionChange={handleDecisionChange}
            />
          </div>

          {/* Anchor for sidebar settings link */}
          <div id="settings" className="scroll-mt-24" aria-hidden="true" />
        </main>
      </div>
    </div>
  );
}
