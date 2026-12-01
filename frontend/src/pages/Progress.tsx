import clsx from "clsx";
import {
  ArrowDownUp,
  CalendarRange,
  CheckCircle2,
  Clock3,
  Crosshair,
  Flame,
  Hourglass,
  ListTodo,
  Radar as RadarIcon,
  Repeat,
  TrendingDown,
  TrendingUp,
  XCircle,
} from "lucide-react";
import { useMemo, useState } from "react";
import { Link } from "react-router";

import { BurndownChart, Heatmap, MonthlyChart, TrackRadar, WeekdayChart, WeeklyTrendChart } from "../components/charts";
import { TaskItem } from "../components/tasks";
import { TrackChip, TrackIcon } from "../components/TrackIcon";
import { Badge, Card, CardHeader, EmptyState, ErrorState, FadeIn, PageHeader, PageSkeleton, ProgressBar, Segmented, Stat, inputClass } from "../components/ui";
import { fmtDate, fmtHours, fmtMinutes } from "../lib/format";
import { useMeta, useProgress } from "../lib/queries";
import type { TopicProgress } from "../lib/types";
import { InsightList } from "./Dashboard";

const TOPIC_STATUS: Record<TopicProgress["status"], { label: string; tone: "sage" | "amber" | "accent" | "neutral" | "slate" }> = {
  done: { label: "Done", tone: "sage" },
  behind: { label: "Behind", tone: "amber" },
  in_progress: { label: "In progress", tone: "slate" },
  upcoming: { label: "Upcoming", tone: "neutral" },
  not_started: { label: "Not started", tone: "neutral" },
};

type SortKey = "week" | "percent" | "lag" | "quiz" | "missed";

function TopicTable({ topics }: { topics: TopicProgress[] }) {
  const { data: meta } = useMeta();
  const [track, setTrack] = useState("all");
  const [status, setStatus] = useState("all");
  const [sort, setSort] = useState<SortKey>("week");
  const rows = useMemo(() => {
    const filtered = topics.filter((t) => (track === "all" || t.track.slug === track) && (status === "all" || t.status === status));
    const sorters: Record<SortKey, (a: TopicProgress, b: TopicProgress) => number> = {
      week: (a, b) => a.week - b.week,
      percent: (a, b) => b.percent - a.percent,
      lag: (a, b) => b.lag_minutes - a.lag_minutes,
      quiz: (a, b) => (a.quiz_accuracy ?? 101) - (b.quiz_accuracy ?? 101),
      missed: (a, b) => b.missed_events - a.missed_events,
    };
    return [...filtered].sort(sorters[sort]);
  }, [topics, track, status, sort]);

  return (
    <Card className="p-5 sm:p-6">
      <CardHeader
        title="Topic-wise progress"
        subtitle={`${topics.length} topics · lag = planned-by-today minus done`}
        icon={<CalendarRange className="size-4" />}
        action={
          <div className="hidden items-center gap-2 md:flex">
            <select aria-label="Filter by track" className={clsx(inputClass, "!w-auto !py-1.5 !text-[12.5px]")} value={track} onChange={(e) => setTrack(e.target.value)}>
              <option value="all">All tracks</option>
              {meta?.tracks.map((t) => (
                <option key={t.slug} value={t.slug}>
                  {t.short_name}
                </option>
              ))}
            </select>
            <select aria-label="Filter by status" className={clsx(inputClass, "!w-auto !py-1.5 !text-[12.5px]")} value={status} onChange={(e) => setStatus(e.target.value)}>
              <option value="all">Any status</option>
              {Object.entries(TOPIC_STATUS).map(([key, value]) => (
                <option key={key} value={key}>
                  {value.label}
                </option>
              ))}
            </select>
          </div>
        }
      />
      <div className="mt-3 flex gap-2 md:hidden">
        <select aria-label="Filter by track" className={clsx(inputClass, "!py-1.5 !text-[12.5px]")} value={track} onChange={(e) => setTrack(e.target.value)}>
          <option value="all">All tracks</option>
          {meta?.tracks.map((t) => (
            <option key={t.slug} value={t.slug}>
              {t.short_name}
            </option>
          ))}
        </select>
        <select aria-label="Filter by status" className={clsx(inputClass, "!py-1.5 !text-[12.5px]")} value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="all">Any status</option>
          {Object.entries(TOPIC_STATUS).map(([key, value]) => (
            <option key={key} value={key}>
              {value.label}
            </option>
          ))}
        </select>
      </div>
      <div className="-mx-5 mt-4 overflow-x-auto px-5 scrollbar-thin sm:-mx-6 sm:px-6">
        <table className="w-full min-w-[760px] text-left text-[13px]">
          <thead>
            <tr className="border-b border-sand-200 text-[11.5px] text-ink-500">
              {(
                [
                  ["Topic", null],
                  ["Week", "week"],
                  ["Progress", "percent"],
                  ["Tasks", null],
                  ["Lag", "lag"],
                  ["Missed", "missed"],
                  ["Quiz", "quiz"],
                  ["Status", null],
                ] as [string, SortKey | null][]
              ).map(([label, key]) => (
                <th key={label} className="py-2.5 pr-3 font-medium">
                  {key ? (
                    <button onClick={() => setSort(key)} className={clsx("inline-flex cursor-pointer items-center gap-1 hover:text-ink-900", sort === key && "text-ink-900")}>
                      {label} <ArrowDownUp className="size-3" />
                    </button>
                  ) : (
                    label
                  )}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((topic) => (
              <tr key={topic.id} className="border-b border-sand-100 last:border-0 hover:bg-sand-50/70">
                <td className="py-3 pr-3">
                  <div className="flex items-center gap-2.5">
                    <span className="grid size-7 shrink-0 place-items-center rounded-lg" style={{ background: `${topic.track.color}18`, color: topic.track.color }}>
                      <TrackIcon track={topic.track} className="size-3.5" />
                    </span>
                    <span className="font-medium text-ink-900">{topic.name}</span>
                  </div>
                </td>
                <td className="py-3 pr-3 text-ink-600 tabular">W{topic.week}</td>
                <td className="w-[180px] py-3 pr-3">
                  <div className="flex items-center gap-2">
                    <ProgressBar value={topic.percent} color={topic.track.color} height={6} animated={false} />
                    <span className="w-10 text-right text-[12px] font-semibold tabular">{Math.round(topic.percent)}%</span>
                  </div>
                </td>
                <td className="py-3 pr-3 text-ink-600 tabular">
                  {topic.completed_tasks}/{topic.total_tasks}
                </td>
                <td className={clsx("py-3 pr-3 tabular", topic.lag_minutes ? "font-medium text-amber" : "text-ink-400")}>{topic.lag_minutes ? fmtMinutes(topic.lag_minutes, true) : "—"}</td>
                <td className={clsx("py-3 pr-3 tabular", topic.missed_events ? "font-medium text-brick" : "text-ink-400")}>{topic.missed_events || "—"}</td>
                <td className="py-3 pr-3">
                  {topic.quiz_accuracy === null ? (
                    <span className="text-ink-400">—</span>
                  ) : (
                    <Badge tone={topic.quiz_accuracy < 60 ? "brick" : topic.quiz_accuracy < 80 ? "amber" : "sage"}>{topic.quiz_accuracy}%</Badge>
                  )}
                </td>
                <td className="py-3 pr-3">
                  <Badge tone={TOPIC_STATUS[topic.status].tone}>{TOPIC_STATUS[topic.status].label}</Badge>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {rows.length === 0 && <p className="py-8 text-center text-[13px] text-ink-500">No topics match these filters.</p>}
      </div>
    </Card>
  );
}

export default function Progress() {
  const { data, isLoading, error, refetch } = useProgress();
  const { data: meta } = useMeta();
  const [period, setPeriod] = useState<"weekly" | "monthly">("weekly");

  if (isLoading) return <PageSkeleton />;
  if (error || !data) return <ErrorState error={error} onRetry={() => refetch()} />;

  const { counts, projection } = data;
  const current = data.weekly[data.weekly.length - 1];
  const previous = data.weekly[data.weekly.length - 2];
  const delta = current && previous ? current.studied_minutes - previous.studied_minutes : 0;

  return (
    <div className="space-y-5 lg:space-y-6">
      <PageHeader
        eyebrow={
          <>
            <TrendingUp className="size-3.5" /> Progress tracker
          </>
        }
        title="Where you stand, and where to push"
        subtitle={`Completed, pending and missed work across all ${data.topics.length} topics, with weekly and monthly performance and recommendations based on your leftover and postponed tasks.`}
      />

      <FadeIn>
        <div className="grid grid-cols-2 gap-3 sm:gap-4 md:grid-cols-3 xl:grid-cols-5">
          <Stat label="Completed" tone="sage" icon={<CheckCircle2 className="size-4" />} value={counts.completed} hint={`${data.completion.percent.toFixed(1)}% of all work`} />
          <Stat label="Pending" tone="amber" icon={<ListTodo className="size-4" />} value={counts.pending} hint={`${fmtHours(projection.remaining_minutes)} of work left`} />
          <Stat label="Missed" tone="brick" icon={<XCircle className="size-4" />} value={counts.missed} hint={`${counts.missed_open} still open · ${counts.missed_events} misses total`} />
          <Stat label="Postponed" tone="slate" icon={<Hourglass className="size-4" />} value={counts.postponed + counts.postponed_by_you} hint={`${counts.postponed} past deadline · ${counts.postponed_by_you} by you`} />
          <Stat label="Rescheduled" icon={<Repeat className="size-4" />} value={counts.rescheduled} hint="tasks moved by the scheduler" className="col-span-2 md:col-span-1" />
        </div>
      </FadeIn>

      <FadeIn delay={0.04}>
        <Card className="p-5 sm:p-6">
          <CardHeader
            title={period === "weekly" ? "Weekly performance" : "Monthly performance"}
            subtitle={period === "weekly" ? "Planned vs studied minutes, curriculum coverage and quiz score per week" : "Studied minutes by track and coverage per month"}
            action={
              <Segmented
                size="sm"
                value={period}
                onChange={setPeriod}
                options={[
                  { value: "weekly", label: "Weekly" },
                  { value: "monthly", label: "Monthly" },
                ]}
              />
            }
          />
          <div className="mt-4">{period === "weekly" ? <WeeklyTrendChart weeks={data.weekly} height={300} /> : <MonthlyChart months={data.monthly} tracks={meta?.tracks ?? []} height={300} />}</div>
          {current && (
            <div className="mt-4 grid grid-cols-2 gap-3 border-t border-sand-100 pt-4 sm:grid-cols-4">
              <div>
                <div className="label-caps">This week studied</div>
                <div className="mt-1 flex items-center gap-2 font-display text-xl font-medium tabular">
                  {fmtHours(current.studied_minutes)}
                  {previous && (
                    <span className={clsx("flex items-center text-[12px] font-sans font-semibold", delta >= 0 ? "text-sage" : "text-brick")}>
                      {delta >= 0 ? <TrendingUp className="size-3.5" /> : <TrendingDown className="size-3.5" />} {fmtMinutes(Math.abs(delta), true)}
                    </span>
                  )}
                </div>
              </div>
              <div>
                <div className="label-caps">Coverage</div>
                <div className="mt-1 font-display text-xl font-medium tabular">{current.coverage_percent}%</div>
              </div>
              <div>
                <div className="label-caps">On-time rate (last full week)</div>
                <div className="mt-1 font-display text-xl font-medium tabular">{previous?.adherence_percent ?? current.adherence_percent ?? "—"}%</div>
              </div>
              <div>
                <div className="label-caps">Average quiz</div>
                <div className="mt-1 font-display text-xl font-medium tabular">
                  {data.quiz_history.length ? `${Math.round(data.quiz_history.reduce((s, q) => s + q.score_percent, 0) / data.quiz_history.length)}%` : "—"}
                </div>
              </div>
            </div>
          )}
        </Card>
      </FadeIn>

      <div className="grid gap-5 lg:grid-cols-12 lg:gap-6">
        <FadeIn delay={0.06} className="lg:col-span-7">
          <Card className="h-full p-5 sm:p-6">
            <CardHeader title="Where to put more effort" subtitle="Ranked by lag, open misses, postponed work and quiz accuracy" icon={<Crosshair className="size-4" />} />
            {data.focus.length === 0 ? (
              <div className="mt-4">
                <EmptyState icon={<Flame className="size-5" />} title="Nothing needs extra attention" detail="You're on plan everywhere. Keep the streak going." />
              </div>
            ) : (
              <ol className="mt-4 space-y-3">
                {data.focus.map((area, index) => (
                  <li key={area.topic_id} className="rounded-2xl bg-sand-50/70 p-4 ring-1 ring-sand-200/80">
                    <div className="flex items-start justify-between gap-3">
                      <div className="flex min-w-0 items-start gap-3">
                        <span className="grid size-7 shrink-0 place-items-center rounded-lg bg-ink-900 text-[12px] font-semibold text-sand-50">{index + 1}</span>
                        <div className="min-w-0">
                          <p className="text-[14px] font-semibold text-ink-900">{area.topic}</p>
                          <div className="mt-1 flex flex-wrap items-center gap-1.5">
                            <TrackChip track={area.track} size="sm" />
                            {area.reasons.map((reason) => (
                              <span key={reason} className="text-[11.5px] text-ink-500">
                                · {reason}
                              </span>
                            ))}
                          </div>
                        </div>
                      </div>
                      <span className="text-[11px] font-semibold text-ink-500 tabular">{area.severity}</span>
                    </div>
                    <ProgressBar value={area.severity} color={area.severity > 66 ? "var(--color-brick)" : area.severity > 33 ? "var(--color-amber)" : "var(--color-slate)"} height={4} className="mt-3" />
                    <p className="mt-2.5 text-[12.5px] text-ink-700">
                      <span className="font-semibold">Next step:</span> {area.suggestion}
                    </p>
                  </li>
                ))}
              </ol>
            )}
          </Card>
        </FadeIn>
        <FadeIn delay={0.08} className="lg:col-span-5">
          <Card className="h-full p-5 sm:p-6">
            <CardHeader title="Track balance" subtitle="Completed vs expected by today" icon={<RadarIcon className="size-4" />} />
            <TrackRadar tracks={data.tracks} height={300} />
            <ul className="mt-2 grid grid-cols-2 gap-2 text-[12px]">
              {data.tracks.map((t) => (
                <li key={t.slug} className="flex items-center justify-between rounded-xl bg-sand-50 px-3 py-2 ring-1 ring-sand-200">
                  <span className="flex items-center gap-1.5 text-ink-700">
                    <span className="size-2 rounded-full" style={{ background: t.color }} /> {t.short_name}
                  </span>
                  <span className={clsx("font-semibold tabular", t.lag_minutes >= 30 ? "text-amber" : "text-ink-900")}>{t.percent.toFixed(0)}%</span>
                </li>
              ))}
            </ul>
          </Card>
        </FadeIn>
      </div>

      <FadeIn delay={0.1}>
        <Card className="p-5 sm:p-6">
          <CardHeader title="Study heatmap" subtitle={`Minutes studied each day of your plan · ${fmtDate(data.plan.start_date, "MMM d")} – ${fmtDate(data.plan.deadline, "MMM d, yyyy")}`} icon={<Flame className="size-4" />} />
          <div className="mt-5">
            <Heatmap cells={data.heatmap} today={data.today} />
          </div>
        </Card>
      </FadeIn>

      <div className="grid gap-5 lg:grid-cols-12 lg:gap-6">
        <FadeIn delay={0.12} className="lg:col-span-7">
          <Card className="h-full p-5 sm:p-6">
            <CardHeader
              title="Burndown to your deadline"
              subtitle={`Remaining work vs the ideal pace · projected finish ${projection.projected_finish ? fmtDate(projection.projected_finish, "MMM d, yyyy") : "—"}`}
              icon={<Clock3 className="size-4" />}
            />
            <div className="mt-4">
              <BurndownChart points={data.burndown} deadline={data.plan.deadline} height={280} />
            </div>
          </Card>
        </FadeIn>
        <FadeIn delay={0.14} className="lg:col-span-5">
          <Card className="h-full p-5 sm:p-6">
            <CardHeader title="Consistency by weekday" subtitle="Share of planned minutes done on the day" icon={<CalendarRange className="size-4" />} />
            <div className="mt-4">
              <WeekdayChart rows={data.weekday} height={240} />
            </div>
          </Card>
        </FadeIn>
      </div>

      <FadeIn delay={0.16}>
        <TopicTable topics={data.topics} />
      </FadeIn>

      <div className="grid gap-5 lg:grid-cols-12 lg:gap-6">
        <FadeIn delay={0.18} className="lg:col-span-7">
          <Card className="h-full p-5 sm:p-6">
            <CardHeader title="Leftover & postponed tasks" subtitle="Missed, postponed or past-deadline work that still needs you" icon={<Hourglass className="size-4" />} />
            <div className="-mx-2 mt-3 max-h-[440px] space-y-0.5 overflow-y-auto scrollbar-thin">
              {data.leftover_tasks.length === 0 ? (
                <EmptyState icon={<CheckCircle2 className="size-5" />} title="No leftovers" detail="Nothing missed or postponed right now." />
              ) : (
                data.leftover_tasks.map((task) => <TaskItem key={task.id} task={task} today={data.today} variant={task.scheduled_date === data.today ? "today" : "list"} showDate compact />)
              )}
            </div>
          </Card>
        </FadeIn>
        <FadeIn delay={0.2} className="lg:col-span-5">
          <Card className="h-full p-5 sm:p-6">
            <CardHeader title="Insights" subtitle="Generated from your history" icon={<TrendingUp className="size-4" />} />
            <div className="mt-4">
              <InsightList items={data.insights} />
            </div>
            {data.quiz_history.length > 0 && (
              <div className="mt-5">
                <div className="label-caps mb-2">Quiz history</div>
                <ul className="space-y-2">
                  {data.quiz_history.map((q) => (
                    <li key={q.attempt_id}>
                      <Link to={`/assessments/${q.week}`} className="flex items-center gap-3 rounded-xl px-1 py-1 text-[12.5px] hover:bg-sand-50">
                        <span className="w-14 shrink-0 font-medium text-ink-700">Week {q.week}</span>
                        <ProgressBar value={q.score_percent} color={q.score_percent < 60 ? "var(--color-brick)" : q.score_percent < 80 ? "var(--color-amber)" : "var(--color-sage)"} height={6} animated={false} />
                        <span className="w-11 shrink-0 text-right font-semibold tabular">{Math.round(q.score_percent)}%</span>
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </Card>
        </FadeIn>
      </div>
    </div>
  );
}
