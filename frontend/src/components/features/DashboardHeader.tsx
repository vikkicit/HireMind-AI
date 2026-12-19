"use client";

import { useEffect, useState } from "react";
import { Bell, Calendar, Menu } from "lucide-react";

interface DashboardHeaderProps {
  title: string;
  description: string;
  onOpenMenu?: () => void;
}

export function DashboardHeader({
  title,
  description,
  onOpenMenu,
}: DashboardHeaderProps) {
  const [formattedDate, setFormattedDate] = useState<string>("");

  useEffect(() => {
    setFormattedDate(
      new Intl.DateTimeFormat("en-US", {
        weekday: "short",
        month: "short",
        day: "numeric",
        year: "numeric",
      }).format(new Date())
    );
  }, []);

  return (
    <header className="sticky top-0 z-20 flex min-h-16 items-center justify-between gap-4 border-b border-slate-200/80 bg-white/90 px-4 py-3 backdrop-blur-md sm:px-6 lg:px-8">
      <div className="flex min-w-0 items-center gap-3">
        <button
          type="button"
          onClick={onOpenMenu}
          aria-label="Open navigation menu"
          className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 transition-colors hover:bg-slate-50 hover:text-slate-900 lg:hidden"
        >
          <Menu className="h-4 w-4" aria-hidden="true" />
        </button>

        <div className="min-w-0">
          <h1 className="truncate text-base font-semibold tracking-tight text-slate-950 sm:text-lg">
            {title}
          </h1>
          <p className="truncate text-xs text-slate-500">
            {description}
          </p>
        </div>
      </div>

      <div className="flex shrink-0 items-center gap-2 sm:gap-2.5">
        {formattedDate ? (
          <div className="hidden items-center gap-1.5 rounded-lg border border-slate-200/90 bg-slate-50/80 px-3 py-1.5 text-xs font-medium text-slate-600 md:flex">
            <Calendar className="h-3.5 w-3.5 text-slate-400" aria-hidden="true" />
            <span>{formattedDate}</span>
          </div>
        ) : null}

        <button
          type="button"
          aria-label="Notifications"
          className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200/90 bg-white text-slate-500 transition-colors hover:border-slate-300 hover:bg-slate-50 hover:text-slate-900"
        >
          <Bell className="h-4 w-4" aria-hidden="true" />
        </button>

        <div
          aria-label="HR user profile"
          className="flex h-9 w-9 items-center justify-center rounded-full bg-gradient-to-br from-indigo-600 to-slate-900 text-xs font-semibold tracking-wide text-white shadow-xs ring-2 ring-indigo-100"
        >
          HR
        </div>
      </div>
    </header>
  );
}
