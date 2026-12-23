import { ChevronDown } from "lucide-react";
import type { ReactNode } from "react";
import { Badge } from "./ui";

type Props = {
  month: number;
  title: string;
  dates: string;
  current: boolean;
  percent: number;
  caption: string;
  children: ReactNode;
};

export function MonthBlock({ month, title, dates, current, percent, caption, children }: Props) {
  return (
    <details className={`card group/month min-w-0 scroll-mt-32 ${current ? "ring-2 ring-accent/40" : ""}`} id={`month-${month}`}>
      <summary className="flex items-center gap-3 p-3 sm:gap-4 sm:p-4">
        <span className={`grid size-10 shrink-0 place-items-center rounded-xl font-display text-xl font-medium sm:size-12 ${current ? "bg-accent-soft text-accent-strong" : "bg-sand-100 text-ink-700"}`} aria-hidden>
          {String(month).padStart(2, "0")}
        </span>
        <span className="min-w-0 flex-1">
          <span className="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-ink-600">
            <span>Month {month} · {dates}</span>
            {current && <Badge tone="accent">Current</Badge>}
          </span>
          <span className="mt-1 block text-sm leading-tight font-semibold sm:text-base">{title}</span>
          <span className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-ink-600">
            <span className="max-w-44 min-w-14 flex-1">
              <span className="block h-1 overflow-hidden rounded-full bg-sand-200">
                <span className="block h-full rounded-full bg-accent transition-[width]" style={{width: `${percent}%`}} />
              </span>
            </span>
            <span>{caption}</span>
          </span>
        </span>
        <ChevronDown aria-hidden className="size-4 shrink-0 text-ink-600 transition-transform group-open/month:rotate-180" />
      </summary>
      <div className="border-t border-sand-200 px-3 pb-2 sm:px-5">{children}</div>
    </details>
  );
}
