import clsx from "clsx";
import { addMonths, eachDayOfInterval, endOfMonth, format, isAfter, isBefore, startOfMonth } from "date-fns";
import { CalendarHeart, ChevronLeft, ChevronRight, Flame } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";

import { iso, toDate } from "../lib/format";
import { useMeta, useProgress } from "../lib/queries";
import type { Dashboard, HeatCell, ISODate } from "../lib/types";
import { Card, CardHeader, FadeIn } from "./ui";

/** One emoji per day, from the study heatmap. */
export type Mood = "fire" | "ok" | "sad" | "today" | "none";

export const MOODS: Record<Exclude<Mood, "today" | "none">, { glyph: string; label: string }> = {
  fire: { glyph: "🔥", label: "Every planned task done" },
  ok: { glyph: "👍", label: "At least one task done" },
  sad: { glyph: "😢", label: "Nothing done" },
};

export function dayMood(
  date: ISODate,
  today: ISODate,
  cell: HeatCell | undefined,
  todayWork: { completed: number; pending: number },
): Mood {
  if (date > today || !cell) return "none";
  if (date === today) {
    if (todayWork.completed > 0 && todayWork.pending === 0) return "fire";
    return todayWork.completed > 0 ? "ok" : "today";
  }
  if (cell.minutes === 0) return "sad";
  return cell.missed_count > 0 ? "ok" : "fire";
}

export function StreakCalendar({ dashboard }: { dashboard: Dashboard }) {
  const { data: meta } = useMeta();
  const progress = useProgress(!meta?.account.access.locked);
  const today = dashboard.today;
  const todayDate = toDate(today);
  const minMonth = startOfMonth(toDate(dashboard.plan.start_date));
  const maxMonth = startOfMonth(todayDate);
  const [month, setMonth] = useState(() => maxMonth);
  const cells = useMemo(() => new Map((progress.data?.heatmap ?? []).map((cell) => [cell.date, cell])), [progress.data]);
  const days = useMemo(() => eachDayOfInterval({ start: month, end: endOfMonth(month) }), [month]);
  const todayWork = { completed: dashboard.today_summary.completed_tasks, pending: dashboard.today_summary.pending_tasks };
  const strip = useRef<HTMLOListElement>(null);

  // Keep today in view when the month doesn't fit (phones).
  useEffect(() => {
    const list = strip.current;
    const cell = list?.querySelector<HTMLElement>("[data-today]");
    if (!list || !cell) return;
    list.scrollLeft = cell.offsetLeft - list.clientWidth / 2 + cell.clientWidth / 2;
  }, [month, progress.data]);


  const canPrev = isAfter(month, minMonth);
  const canNext = isBefore(month, maxMonth);
  const streak = dashboard.study.streak_days;
  const navButton = "grid size-8 cursor-pointer place-items-center rounded-lg text-ink-600 ring-1 ring-sand-200 transition hover:bg-white hover:text-ink-900 disabled:cursor-not-allowed disabled:opacity-35";

  return (
    <FadeIn>
    <Card className="p-3 sm:p-5" data-testid="streak-calendar">
      <CardHeader
        title="Study calendar"
        subtitle={
          <>
            {format(month, "MMMM yyyy")} · <Flame className="-mt-0.5 inline size-3.5 text-accent" /> {streak}-day streak
            {dashboard.study.best_streak > streak && ` · best ${dashboard.study.best_streak}`}
          </>
        }
        icon={<CalendarHeart className="size-4" />}
        action={
          <div className="flex items-center gap-2">
            <button type="button" className={navButton} aria-label="Previous month" disabled={!canPrev} onClick={() => setMonth((m) => addMonths(m, -1))}>
              <ChevronLeft className="size-4" />
            </button>
            <button type="button" className={navButton} aria-label="Next month" disabled={!canNext} onClick={() => setMonth((m) => addMonths(m, 1))}>
              <ChevronRight className="size-4" />
            </button>
          </div>
        }
      />
      {progress.isError && !meta?.account.access.locked && (
        <p role="status" className="mt-2 text-xs text-ink-600">
          Study history couldn't load.{" "}
          <button className="font-medium text-accent-strong underline" onClick={() => progress.refetch()}>Retry</button>
        </p>
      )}
      <ol ref={strip} className="relative mt-3 grid grid-flow-col auto-cols-[minmax(30px,1fr)] gap-1 overflow-x-auto pb-1 scrollbar-thin" aria-label="Days of the month">
        {days.map((day) => {
          const date = iso(day);
          const mood = dayMood(date, today, cells.get(date), todayWork);
          const isToday = date === today;
          const emoji = mood === "fire" || mood === "ok" || mood === "sad" ? MOODS[mood] : null;
          return (
            <li
              key={date}
              data-today={isToday || undefined}
              data-mood={mood}
              title={`${format(day, "EEEE, MMM d")}${emoji ? ` · ${emoji.label}` : isToday ? " · today" : ""}`}
              className={clsx(
                "flex flex-col items-center rounded-xl py-1.5",
                isToday ? "bg-accent-soft/70 ring-1 ring-accent/30" : mood === "none" && "opacity-40",
              )}
            >
              <span className="text-[10px] font-medium text-ink-500 uppercase">{format(day, "EEEEE")}</span>
              <span className={clsx("text-[12.5px] font-semibold tabular", isToday ? "text-accent-strong" : "text-ink-800")}>{format(day, "d")}</span>
              <span className="mt-0.5 h-5 text-[15px] leading-5" role={emoji ? "img" : undefined} aria-label={emoji?.label} aria-hidden={!emoji}>
                {emoji ? emoji.glyph : progress.isLoading && mood !== "none" ? "…" : "·"}
              </span>
            </li>
          );
        })}
      </ol>
      <p className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11.5px] text-ink-500">
        <span>{MOODS.fire.glyph} {MOODS.fire.label}</span>
        <span>{MOODS.ok.glyph} {MOODS.ok.label}</span>
        <span>{MOODS.sad.glyph} {MOODS.sad.label}</span>
      </p>
    </Card>
    </FadeIn>
  );
}
