import { Disclosure } from "../components/Disclosure";
import clsx from "clsx";
import {
  AlertOctagon,
  AlertTriangle,
  ArrowRight,
  ArrowUpRight,
  CalendarDays,
  CheckCircle2,
  CircleCheckBig,
  ClipboardCheck,
  Clock,
  Crosshair,
  Flame,
  Lightbulb,
  ListChecks,
  ListTodo,
  Target,
  Timer,
  Zap,
} from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";
import { toast } from "sonner";

import { DayBarsChart, WeeklyTrendChart } from "../components/charts";
import { StreakCalendar } from "../components/StreakCalendar";
import { useTaskActions } from "../components/TaskActions";
import { BudgetMeter, TaskItem } from "../components/tasks";
import { TrackIcon } from "../components/TrackIcon";
import {
  AnimatedNumber,
  Badge,
  Button,
  ButtonLink,
  Card,
  CardHeader,
  EmptyState,
  ErrorState,
  FadeIn,
  PageSkeleton,
  ProgressBar,
  ProgressRing,
  Segmented,
  Stat,
} from "../components/ui";
import { fmtDate, fmtHours, fmtMinutes, greeting, plural } from "../lib/format";
import { usePullNext, useDashboard } from "../lib/queries";
import type { Insight } from "../lib/types";

export function InsightList({ items }: { items: Insight[] }) {
  if (!items.length) return <EmptyState icon={<Lightbulb className="size-5" />} title="No insights yet" detail="Complete a few tasks and quizzes to unlock personalised advice." />;
  const style = {
    positive: { icon: CheckCircle2, cls: "bg-sage-soft text-sage" },
    warning: { icon: AlertTriangle, cls: "bg-amber-soft text-amber" },
    critical: { icon: AlertOctagon, cls: "bg-brick-soft text-brick" },
    info: { icon: Lightbulb, cls: "bg-slate-soft text-slate" },
  };
  return (
    <ul className="space-y-2.5">
      {items.map((item) => {
        const s = style[item.tone];
        return (
          <li key={item.id} className="flex gap-3 rounded-2xl bg-sand-50/70 p-3.5 ring-1 ring-sand-200/80">
            <span className={clsx("grid size-8 shrink-0 place-items-center rounded-xl", s.cls)}>
              <s.icon className="size-4" />
            </span>
            <div className="min-w-0 flex-1">
              <p className="text-[13.5px] leading-snug font-semibold text-ink-900">{item.title}</p>
              <p className="mt-1 text-[12.5px] leading-relaxed text-ink-600">{item.detail}</p>
              {item.action && (
                <Link to={item.action.to} className="mt-2 inline-flex items-center gap-1 text-[12.5px] font-medium text-accent-strong hover:underline">
                  {item.action.label} <ArrowRight className="size-3.5" />
                </Link>
              )}
            </div>
          </li>
        );
      })}
    </ul>
  );
}

export default function Dashboard() {
  const { data, isLoading, error, refetch } = useDashboard();
  const actions = useTaskActions();
  const pullNext = usePullNext();
  const [showBudget, setShowBudget] = useState(false);
  const [chart, setChart] = useState<"week" | "trend">("week");

  if (isLoading) return <PageSkeleton />;
  if (error || !data) return <ErrorState error={error} onRetry={() => refetch()} />;

  const { plan, completion, counts, today_summary: today, study } = data;
  const pendingToday = data.today_tasks.filter((t) => t.status === "pending");
  const doneToday = data.today_tasks.filter((t) => t.status === "completed");
  const studyRing = today.capacity ? (today.completed_minutes / today.capacity) * 100 : 0;
  const allDone = data.today_tasks.length > 0 && pendingToday.length === 0;

  const pull = () => {
    if (today.free_minutes < 15) {
      actions.openBudget("more");
      return;
    }
    pullNext.mutate(undefined, {
      onSuccess: (budget) =>
        budget.pulled?.length
          ? toast.success(`Pulled ${plural(budget.pulled.length, "task")} into today`, { description: budget.pulled.map((t) => t.title).join(" · ") })
          : toast.info("Nothing fits in today's free time. Add more time to work ahead."),
    });
  };

  return (
    <div className="space-y-3 lg:space-y-4">

      {/* Hero */}
      <div className="grid gap-3 lg:grid-cols-12 lg:gap-4">
        <FadeIn className="lg:col-span-7 xl:col-span-8">
          <Card className="grain relative h-full overflow-hidden p-4 sm:p-5">
            <div className="pointer-events-none absolute -top-24 -right-20 size-72 rounded-full bg-accent-soft/70 blur-3xl" />
            <div className="relative flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between lg:flex-col lg:items-start xl:flex-row xl:items-center">
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone="ink">Week {plan.current_week} of {plan.total_weeks}</Badge>
                  <Badge tone="accent">Month {plan.current_month} · {plan.month_title}</Badge>
                </div>
                <p className="mt-2 text-xs text-ink-500 lg:hidden">
                  {greeting()}, {plan.display_name}
                </p>
                <h1 className="mt-1 font-display text-[22px] leading-[1.12] font-medium tracking-[-0.02em] text-ink-900 sm:text-[28px]">
                  {plan.week_theme}
                </h1>
                <p className="mt-2 text-xs text-ink-600">
                  Day {plan.day_number}/{plan.total_days} · <span className="font-medium text-ink-800">{plan.days_left} days left</span> · {fmtDate(plan.deadline, "MMM d, yyyy")}
                </p>
                <div className="mt-3 hidden flex-wrap gap-2 sm:flex">
                  <div className="flex items-center gap-2 rounded-xl bg-white/80 px-3 py-2 ring-1 ring-sand-200">
                    <Flame className="size-4 text-accent" />
                    <span className="text-[12.5px] text-ink-600">
                      <span className="font-semibold text-ink-900">{study.streak_days}</span> day streak
                    </span>
                  </div>
                  <div className="flex items-center gap-2 rounded-xl bg-white/80 px-3 py-2 ring-1 ring-sand-200">
                    <Timer className="size-4 text-slate" />
                    <span className="text-[12.5px] text-ink-600">
                      <span className="font-semibold text-ink-900">{fmtMinutes(study.avg_7d)}</span> / day (7d)
                    </span>
                  </div>
                  <div className="flex items-center gap-2 rounded-xl bg-white/80 px-3 py-2 ring-1 ring-sand-200">
                    <Clock className="size-4 text-sage" />
                    <span className="text-[12.5px] text-ink-600">
                      <span className="font-semibold text-ink-900">{fmtHours(study.total_minutes)}</span> studied in total
                    </span>
                  </div>
                </div>
                {data.week_topics.length > 0 && (
                  <details className="mt-2">
                    <summary className="py-2 text-xs font-semibold text-accent-strong">This week's topics · {data.week_topics.length}</summary>
                    <div className="grid gap-2 sm:grid-cols-2">
                      {data.week_topics.map((topic) => (
                        <Link
                          key={topic.id}
                          to="/roadmap"
                          className="group rounded-xl bg-white/80 px-3 py-2.5 ring-1 ring-sand-200 transition hover:bg-white hover:shadow-[var(--shadow-soft)]"
                        >
                          <span className="flex items-center justify-between gap-2">
                            <span className="flex min-w-0 items-center gap-2">
                              <span className="size-2 shrink-0 rounded-full" style={{ background: topic.track.color }} />
                              <span className="truncate text-[12.5px] font-medium text-ink-800">{topic.name}</span>
                            </span>
                            <span className="text-[11.5px] font-semibold text-ink-600 tabular">{Math.round(topic.percent)}%</span>
                          </span>
                          <ProgressBar value={topic.percent} color={topic.track.color} height={4} className="mt-2" />
                        </Link>
                      ))}
                    </div>
                  </details>
                )}
              </div>
              <div className="w-full sm:hidden lg:block xl:hidden">
                <div className="mb-1.5 flex justify-between text-xs font-medium">
                  <span>Overall prep · {completion.percent.toFixed(1)}%</span>
                  <span>{study.streak_days} day streak</span>
                </div>
                <ProgressBar value={completion.percent} height={5} color="var(--color-accent)" />
              </div>
              <div className="hidden shrink-0 items-center gap-4 self-center sm:flex lg:hidden xl:flex">
                <ProgressRing value={completion.percent} size={118} stroke={9}>
                  <div>
                    <div className="font-display text-[26px] leading-none font-medium text-ink-900">
                      <AnimatedNumber value={completion.percent} decimals={1} suffix="%" />
                    </div>
                    <div className="mt-1 text-[11px] font-medium tracking-wide text-ink-500 uppercase">Overall prep</div>
                  </div>
                </ProgressRing>
              </div>
            </div>
          </Card>
        </FadeIn>

        <FadeIn delay={0.05} className="lg:col-span-5 xl:col-span-4">
          <Card className="flex h-full flex-col p-3 sm:p-5">
            <button className="flex min-h-11 items-center justify-between gap-2 text-left sm:hidden"
              aria-expanded={showBudget} aria-controls="study-time" onClick={() => setShowBudget(!showBudget)}>
              <span>
                <span className="block text-sm font-semibold">Today's study time</span>
                <span className="text-xs text-ink-600">{fmtMinutes(today.completed_minutes)} studied · {fmtMinutes(today.capacity)} {today.is_extended ? "extended limit" : "limit"}</span>
              </span>
              <span className="text-xs font-medium text-accent-strong">{plural(today.pending_tasks, "task")} left {showBudget ? "−" : "+"}</span>
            </button>
            <div id="study-time" className={showBudget ? "block" : "hidden sm:block"}>
            <div className="hidden sm:block">
            <CardHeader
              title="Today's study time"
              subtitle={today.is_extended ? `Extended to ${fmtMinutes(today.capacity)} by you` : `Daily limit ${fmtMinutes(today.default_limit)}`}
              icon={<Clock className="size-4" />}
            />
            </div>
            <div className="mt-3 flex items-center gap-4">
              <ProgressRing value={studyRing} size={80} stroke={10} color="var(--color-ink-900)">
                <div>
                  <div className="font-display text-[17px] leading-none font-medium">{fmtMinutes(today.completed_minutes, true)}</div>
                  <div className="mt-1 text-[10.5px] text-ink-500">studied</div>
                </div>
              </ProgressRing>
              <div className="min-w-0 text-[13px] text-ink-600">
                <p>
                  <span className="font-semibold text-ink-900">{plural(today.completed_tasks, "task")}</span> done,{" "}
                  <span className="font-semibold text-ink-900">{today.pending_tasks}</span> to go
                </p>
                <p className="mt-1">{fmtMinutes(today.scheduled_minutes)} still planned</p>
              </div>
            </div>
            <BudgetMeter
              className="mt-3"
              capacity={today.capacity}
              used={today.completed_planned_minutes}
              scheduled={today.scheduled_minutes}
              defaultLimit={today.default_limit}
            />
            </div>
            <div className="mt-auto grid grid-cols-2 gap-2 pt-2 sm:pt-3">
              <Button variant="primary" icon={<Zap className="size-4" />} onClick={() => actions.openBudget("more")}>
                Study more
              </Button>
              <ButtonLink to="/planner" variant="secondary" icon={<CalendarDays className="size-4" />}>
                Planner
              </ButtonLink>
            </div>
          </Card>
        </FadeIn>
      </div>

      <div className="grid items-start gap-3 lg:grid-cols-2 lg:gap-4">
        <div className="min-w-0 space-y-3">
          <Card className="h-full p-3 sm:p-5">
            <CardHeader
              title="Today's plan"
              subtitle={`${fmtDate(data.today, "EEEE, MMM d")} · ${fmtMinutes(today.completed_planned_minutes + today.scheduled_minutes)} planned`}
              icon={<ListChecks className="size-4" />}
              action={
                <Link to="/planner" className="inline-flex items-center gap-1 text-[12.5px] font-medium text-accent-strong hover:underline">
                  Open <ArrowUpRight className="size-3.5" />
                </Link>
              }
            />
            <div className="-mx-2 mt-3 space-y-0.5">
              {data.today_tasks.length === 0 && (
                <EmptyState icon={<CalendarDays className="size-5" />} title="Nothing scheduled today" detail="Enjoy the rest or pull tomorrow's work into today." action={<Button onClick={pull}>Pull next tasks</Button>} />
              )}
              {data.today_tasks.filter(task => task.status !== "completed").map(task => (
                <TaskItem key={task.id} task={task} today={data.today} compact />
              ))}
              {doneToday.length > 0 && (
                <details className="mt-1 border-t border-sand-100">
                  <summary className="px-2 py-3 text-xs font-medium text-ink-600">Completed today · {doneToday.length}</summary>
                  {doneToday.map(task => <TaskItem key={task.id} task={task} today={data.today} compact />)}
                </details>
              )}
            </div>
            {allDone && (
              <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-sage-soft/70 p-4 ring-1 ring-sage/15">
                <p className="text-[13px] text-ink-800">
                  <span className="font-semibold">Today's plan is done.</span> Want to work ahead?
                </p>
                <Button size="sm" variant="primary" loading={pullNext.isPending} onClick={pull}>
                  Pull tomorrow's tasks
                </Button>
              </div>
            )}
          </Card>
          <Disclosure title="Weekly report" detail={`Week ${plan.current_week}`}>
            <Card className="h-full p-3 sm:p-5">
            <CardHeader
              className="max-sm:flex-col"
              title={chart === "week" ? "Daily study time" : "Eight-week trend"}
              subtitle={chart === "week" ? `Week ${plan.current_week}: planned vs studied minutes per day` : "Planned vs studied minutes, coverage and quiz scores"}
              action={
                <Segmented
                  size="sm"
                  value={chart}
                  onChange={setChart}
                  options={[
                    { value: "week", label: "This week" },
                    { value: "trend", label: "8 weeks" },
                  ]}
                />
              }
            />
            <div className="mt-4">
              {chart === "week" ? <DayBarsChart days={data.this_week} limit={plan.daily_limit} height={262} /> : <WeeklyTrendChart weeks={data.weekly_trend} height={262} />}
            </div>
          </Card>
          </Disclosure>
          <Disclosure title="Upcoming days" detail={plural(data.upcoming.length, "day")}>
            <Card className="h-full p-3 sm:p-5">
            <CardHeader title="Coming up" subtitle="Your next days, never above the daily limit" icon={<CalendarDays className="size-4" />} />
            <div className="mt-4 grid grid-cols-2 gap-2.5 sm:grid-cols-3">
              {data.upcoming.map((day) => (
                <Link
                  key={day.date}
                  to={`/planner/${day.date}`}
                  className="group rounded-2xl bg-sand-50 p-3.5 ring-1 ring-sand-200 transition hover:bg-white hover:shadow-[var(--shadow-soft)]"
                >
                  <div className="flex items-baseline justify-between">
                    <span className="text-[13px] font-semibold text-ink-900">{fmtDate(day.date, "EEE")}</span>
                    <span className="text-[11.5px] text-ink-500">{fmtDate(day.date, "MMM d")}</span>
                  </div>
                  <div className="mt-2.5 font-display text-[20px] leading-none font-medium tabular">{fmtMinutes(day.planned, true)}</div>
                  <div className="mt-1 text-[11.5px] text-ink-500">{plural(day.scheduled_count, "task")}</div>
                  <ProgressBar value={(day.planned / Math.max(day.capacity, 1)) * 100} color="var(--color-ink-800)" height={5} className="mt-2.5" />
                </Link>
              ))}
            </div>
          </Card>
          </Disclosure>
          <Disclosure title={`Week ${data.assessment.week} assessment`} detail={data.assessment.best_score === null ? "Quiz & mock tests" : `Best ${Math.round(data.assessment.best_score)}%`}>
            <Card className="relative h-full overflow-hidden p-5 sm:p-6">
            <div className="pointer-events-none absolute -right-10 -bottom-16 size-56 rounded-full bg-sage-soft blur-3xl" />
            <CardHeader title={`Week ${data.assessment.week} assessment`} subtitle="Generated quiz + free mock tests on this week's topics" icon={<ClipboardCheck className="size-4" />} />
            <div className="relative mt-3 hidden items-center gap-4 sm:flex">
              <ProgressRing value={data.assessment.best_score ?? 0} size={92} stroke={9} color="var(--color-sage)">
                <span className="font-display text-xl font-medium">{data.assessment.best_score !== null ? `${Math.round(data.assessment.best_score)}%` : "—"}</span>
              </ProgressRing>
              <div className="text-[13px] text-ink-600">
                {data.assessment.status === "completed" ? (
                  <p>
                    <span className="font-semibold text-ink-900">Completed.</span> Retake with fresh questions any time.
                  </p>
                ) : (
                  <p>
                    <span className="font-semibold text-ink-900">Ready when you are.</span> Scheduled for {fmtDate(data.assessment.due_date)}.
                  </p>
                )}
                <p className="mt-1">Weak topics automatically get revision tasks.</p>
              </div>
            </div>
            <ButtonLink to={`/assessments/${data.assessment.week}`} variant="primary" className="relative mt-5 w-full" icon={<ClipboardCheck className="size-4" />}>
              {data.assessment.status === "completed" ? "View results & retake" : "Start this week's quiz"}
            </ButtonLink>
          </Card>
          </Disclosure>
        </div>
        <div className="min-w-0 space-y-3">
          <StreakCalendar dashboard={data} />
          <Disclosure title="Study statistics" detail={`${fmtHours(study.total_minutes)} studied`}>
            <div className="p-3">
              <p className="mb-3 text-xs text-ink-600">Daily average over 7 days · {fmtMinutes(study.avg_7d)}</p>
              <div className="grid grid-cols-2 gap-3 sm:gap-4">
          <Stat
            label="Completion"
            tone="accent"
            icon={<Target className="size-4" />}
            value={<AnimatedNumber value={completion.percent} decimals={1} suffix="%" />}
            hint={`${completion.completed_tasks} of ${completion.total_tasks} tasks · ${fmtHours(completion.completed_minutes)} of ${fmtHours(completion.total_minutes)}`}
          />
          <Stat
            label="Study hours today"
            tone="slate"
            icon={<Timer className="size-4" />}
            value={fmtMinutes(study.today_minutes, true)}
            hint={`Budget ${fmtMinutes(today.capacity)} · 7-day avg ${fmtMinutes(study.avg_7d, true)}`}
          />
          <Stat
            label="Completed tasks"
            tone="sage"
            icon={<CircleCheckBig className="size-4" />}
            value={<AnimatedNumber value={counts.completed} />}
            hint={`${doneToday.length} today · ${study.active_days} active days`}
          />
          <Stat
            label="Pending tasks"
            tone={counts.missed_open ? "brick" : "amber"}
            icon={<ListTodo className="size-4" />}
            value={<AnimatedNumber value={counts.pending} />}
            hint={`${counts.missed} missed so far · ${counts.missed_open} still open · auto-rescheduled`}
          />
        </div>
            </div>
          </Disclosure>
          <Disclosure title="Progress by track" detail={plural(data.tracks.length,"track")}>
            <Card className="h-full p-3 sm:p-5">
            <CardHeader
              title="Progress by track"
              subtitle="Bar = completed · tick = where the plan expects you today"
              action={
                <Link to="/progress" className="inline-flex items-center gap-1 text-[12.5px] font-medium text-accent-strong hover:underline">
                  Deep dive <ArrowUpRight className="size-3.5" />
                </Link>
              }
            />
            <ul className="mt-5 space-y-4">
              {data.tracks.map((track) => (
                <li key={track.slug}>
                  <div className="mb-2 flex items-center justify-between gap-3">
                    <span className="flex min-w-0 items-center gap-2.5">
                      <span className="grid size-7 place-items-center rounded-lg" style={{ background: `${track.color}18`, color: track.color }}>
                        <TrackIcon track={track} className="size-3.5" />
                      </span>
                      <span className="truncate text-[13.5px] font-medium text-ink-900">{track.name}</span>
                    </span>
                    <span className="flex shrink-0 items-center gap-2 text-[12px] text-ink-500">
                      {track.lag_minutes >= 30 && <Badge tone="amber">{fmtMinutes(track.lag_minutes)} behind</Badge>}
                      <span className="font-semibold text-ink-900 tabular">{track.percent.toFixed(1)}%</span>
                    </span>
                  </div>
                  <ProgressBar value={track.percent} marker={track.expected_percent} color={track.color} height={7} />
                </li>
              ))}
            </ul>
            {data.focus.length > 0 && (
              <div className="mt-6 border-t border-sand-100 pt-5">
                <div className="mb-3 flex items-center justify-between">
                  <span className="label-caps flex items-center gap-1.5">
                    <Crosshair className="size-3.5" /> Needs more effort
                  </span>
                  <Link to="/progress" className="text-[12px] font-medium text-accent-strong hover:underline">
                    All focus areas
                  </Link>
                </div>
                <ul className="space-y-2.5">
                  {data.focus.map((area) => (
                    <li key={area.topic_id} className="flex items-start gap-3 rounded-xl bg-sand-50/80 px-3.5 py-3 ring-1 ring-sand-200/80">
                      <span className="mt-1.5 size-2 shrink-0 rounded-full" style={{ background: area.track.color }} />
                      <div className="min-w-0">
                        <p className="text-[13px] font-semibold text-ink-900">
                          {area.topic} <span className="font-normal text-ink-500">· {area.reasons.join(" · ")}</span>
                        </p>
                        <p className="mt-0.5 text-[12px] text-ink-600">{area.suggestion}</p>
                      </div>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </Card>
          </Disclosure>
          <Disclosure title="Smart insights" detail={plural(data.insights.length,"insight")}>
            <Card className="h-full p-3 sm:p-5">
            <CardHeader title="Smart insights" subtitle="Where to put your effort next" icon={<Lightbulb className="size-4" />} />
            <div className="mt-4">
              <InsightList items={data.insights} />
            </div>
          </Card>
          </Disclosure>
        </div>
      </div>
    </div>
  );
}
