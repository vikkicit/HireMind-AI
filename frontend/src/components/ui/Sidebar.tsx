"use client";

import {
  BrainCircuit,
  Briefcase,
  FileSearch,
  LayoutDashboard,
  Settings,
  Users,
  X,
} from "lucide-react";

export type NavItemId =
  | "dashboard"
  | "candidates"
  | "job-description"
  | "resume-screening"
  | "settings";

interface NavItem {
  id: NavItemId;
  label: string;
  href: string;
  icon: typeof LayoutDashboard;
}

const NAV_ITEMS: NavItem[] = [
  { id: "dashboard", label: "Dashboard", href: "#overview", icon: LayoutDashboard },
  { id: "candidates", label: "Candidates", href: "#candidates", icon: Users },
  {
    id: "job-description",
    label: "Job Description",
    href: "#recruitment-workspace",
    icon: Briefcase,
  },
  {
    id: "resume-screening",
    label: "Resume Screening",
    href: "#recruitment-workspace",
    icon: FileSearch,
  },
  { id: "settings", label: "Settings", href: "#settings", icon: Settings },
];

interface SidebarProps {
  activeItem?: NavItemId;
  isOpen?: boolean;
  onClose?: () => void;
}

export function Sidebar({
  activeItem = "dashboard",
  isOpen = false,
  onClose,
}: SidebarProps) {
  return (
    <>
      {/* Mobile backdrop */}
      {isOpen ? (
        <div
          className="fixed inset-0 z-30 bg-slate-900/30 backdrop-blur-[1px] lg:hidden"
          aria-hidden="true"
          onClick={onClose}
        />
      ) : null}

      <aside
        aria-label="Primary navigation"
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-slate-200 bg-white transition-transform duration-200 ease-out lg:static lg:translate-x-0 ${
          isOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        {/* Brand */}
        <div className="flex h-16 items-center justify-between border-b border-slate-200 px-5">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-600 text-white shadow-sm">
              <BrainCircuit className="h-5 w-5" aria-hidden="true" />
            </div>
            <div className="leading-tight">
              <span className="block text-sm font-semibold tracking-tight text-slate-900">
                HireMind AI
              </span>
              <span className="block text-[11px] font-medium text-slate-500">
                Recruitment Agent
              </span>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close navigation menu"
            className="inline-flex h-8 w-8 items-center justify-center rounded-lg text-slate-500 hover:bg-slate-100 hover:text-slate-900 lg:hidden"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>

        {/* Navigation links */}
        <nav className="flex-1 space-y-1 px-3 py-4">
          {NAV_ITEMS.map(({ id, label, href, icon: Icon }) => {
            const isActive = id === activeItem;
            return (
              <a
                key={id}
                href={href}
                onClick={onClose}
                aria-current={isActive ? "page" : undefined}
                className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-indigo-50 text-indigo-700"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`}
              >
                <Icon
                  className={`h-4 w-4 shrink-0 ${
                    isActive ? "text-indigo-600" : "text-slate-400"
                  }`}
                  aria-hidden="true"
                />
                <span>{label}</span>
              </a>
            );
          })}
        </nav>

        {/* Bottom status note */}
        <div className="border-t border-slate-200 p-4">
          <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5">
            <p className="text-xs font-medium text-slate-700">
              Session Workspace
            </p>
            <p className="mt-0.5 text-[11px] leading-relaxed text-slate-500">
              Data persistence is not connected yet. Metrics reset on refresh.
            </p>
          </div>
        </div>
      </aside>
    </>
  );
}
