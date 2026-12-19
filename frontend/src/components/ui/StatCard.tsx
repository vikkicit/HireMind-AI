import type { LucideIcon } from "lucide-react";

interface StatCardProps {
  label: string;
  value: number;
  icon: LucideIcon;
  hint?: string;
}

export function StatCard({ label, value, icon: Icon, hint }: StatCardProps) {
  return (
    <article className="group rounded-2xl border border-slate-200/90 bg-white p-5 shadow-[0_1px_2px_rgba(15,23,42,0.04)] transition-all duration-150 hover:border-indigo-200/80 hover:shadow-[0_4px_12px_rgba(15,23,42,0.06)]">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            {label}
          </p>
          <p className="mt-2.5 text-3xl font-semibold tracking-tight text-slate-950 tabular-nums">
            {value}
          </p>
        </div>
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-indigo-100 bg-indigo-50/80 text-indigo-600 transition-colors group-hover:bg-indigo-600 group-hover:text-white">
          <Icon className="h-[18px] w-[18px]" aria-hidden="true" />
        </div>
      </div>
      {hint ? (
        <p className="mt-3 text-xs font-medium text-slate-500">{hint}</p>
      ) : null}
    </article>
  );
}
