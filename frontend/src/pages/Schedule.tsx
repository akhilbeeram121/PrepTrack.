import clsx from "clsx";
import {
  AlertOctagon,
  CalendarClock,
  CheckCircle2,
  Gauge,
  History,
  Hourglass,
  Inbox,
  PauseCircle,
  RefreshCw,
  ShieldAlert,
  TimerReset,
  TrendingUp,
  Zap,
} from "lucide-react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";

import { LoadChart } from "../components/charts";
import { useTaskActions } from "../components/TaskActions";
import { BudgetMeter, TaskItem } from "../components/tasks";
import { WEEKLY_COLOR } from "../components/TrackIcon";
import { Badge, Button, Card, CardHeader, EmptyState, ErrorState, FadeIn, PageHeader, PageSkeleton } from "../components/ui";
import { api } from "../lib/api";
import { fmtDate, fmtHours, fmtMinutes, relativeDay } from "../lib/format";
import { errorMessage, invalidatePlan, useMeta, useSchedule } from "../lib/queries";
import type { ScheduleOverview, TaskEvent } from "../lib/types";

const HEALTH = {
  on_track: { label: "On track", tone: "sage" as const, icon: CheckCircle2, text: "Everything fits before your deadline with room to spare." },
  tight: { label: "Tight", tone: "amber" as const, icon: Gauge, text: "Everything fits, but the buffer is thin or your recent pace is below what the plan needs." },
  at_risk: { label: "At risk", tone: "brick" as const, icon: ShieldAlert, text: "Some low-priority work can't fit before the deadline. Add time or skip optional tasks." },
};

function describe(event: TaskEvent, today: string): string {
  const from = event.from_date ? relativeDay(event.from_date, today) : "";
  const to = event.to_date ? relativeDay(event.to_date, today) : "";
  switch (event.type) {
    case "missed":
      return `Missed on ${from}, rescheduled automatically`;
    case "rescheduled":
      return `Moved from ${from} to ${to}`;
    case "pulled":
      return `Pulled into ${to}${from ? ` (was ${from})` : ""}`;
    case "postponed":
      return `You postponed it to ${to} or later`;
    case "returned":
      return `Not done after pulling forward, returned to ${to}`;
    case "overflow":
      return "Won't fit before the deadline";
    case "restored":
      return `Back in the schedule on ${to}`;
    case "completed":
      return "Completed";
    case "skipped":
      return "Skipped by you";
    case "unskipped":
      return "Restored from skipped";
    case "reopened":
      return "Marked as not done";
    default:
      return event.type_label;
  }
}

const EVENT_DOT: Record<string, string> = {
  missed: "bg-brick",
  rescheduled: "bg-amber",
  pulled: "bg-slate",
  postponed: "bg-plum",
  returned: "bg-sand-400",
  overflow: "bg-brick",
  restored: "bg-sage",
  completed: "bg-sage",
  skipped: "bg-ink-400",
  unskipped: "bg-ink-400",
  reopened: "bg-ink-400",
};

function HealthCard({ data }: { data: ScheduleOverview }) {
  const h = data.health;
  const info = HEALTH[h.status];
  const late = h.projected_finish && h.projected_finish > h.deadline;
  const metrics = [
    { label: "Work remaining", value: fmtHours(h.remaining_minutes), hint: `${h.days_left} days left` },
    { label: "Time available", value: fmtHours(h.available_minutes), hint: "within daily budgets" },
    { label: "Buffer", value: fmtHours(Math.max(h.buffer_minutes, 0)), hint: h.buffer_minutes < 0 ? "over capacity" : "spare before deadline" },
    { label: "Needed per day", value: fmtMinutes(h.required_daily_minutes, true), hint: `your pace: ${fmtMinutes(h.pace_daily_minutes, true)}/day` },
    { label: "Projected finish", value: h.projected_finish ? fmtDate(h.projected_finish, "MMM d") : "—", hint: late ? "after deadline at current pace" : "at your 14-day pace" },
    { label: "Schedule ends", value: h.scheduled_finish ? fmtDate(h.scheduled_finish, "MMM d") : "—", hint: `deadline ${fmtDate(h.deadline, "MMM d")}` },
  ];
  return (
    <Card className="overflow-hidden">
      <div className="flex flex-col gap-4 border-b border-sand-100 p-5 sm:flex-row sm:items-center sm:justify-between sm:p-6">
        <div className="flex items-center gap-3.5">
          <span
            className={clsx(
              "grid size-11 place-items-center rounded-2xl",
              info.tone === "sage" && "bg-sage-soft text-sage",
              info.tone === "amber" && "bg-amber-soft text-amber",
              info.tone === "brick" && "bg-brick-soft text-brick",
            )}
          >
            <info.icon className="size-5" />
          </span>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="font-display text-[22px] font-medium tracking-tight">Deadline health</h2>
              <Badge tone={info.tone}>{info.label}</Badge>
            </div>
            <p className="mt-0.5 text-[13px] text-ink-600">{info.text}</p>
          </div>
        </div>
        {h.overflow_count > 0 && <Badge tone="brick">{h.overflow_count} tasks · {fmtMinutes(h.overflow_minutes)} postponed past deadline</Badge>}
      </div>
      <div className="grid grid-cols-2 divide-sand-100 sm:grid-cols-3 lg:grid-cols-6 lg:divide-x">
        {metrics.map((m) => (
          <div key={m.label} className="border-sand-100 p-4 sm:p-5 [&:not(:last-child)]:border-b lg:[&:not(:last-child)]:border-b-0">
            <div className="label-caps">{m.label}</div>
            <div className="mt-2 font-display text-[22px] leading-none font-medium tabular">{m.value}</div>
            <div className="mt-1.5 text-[11.5px] text-ink-500">{m.hint}</div>
          </div>
        ))}
      </div>
    </Card>
  );
}

export default function Schedule() {
  const { data, isLoading, error, refetch } = useSchedule();
  const { data: meta } = useMeta();
  const actions = useTaskActions();
  const client = useQueryClient();
  const replan = useMutation({
    mutationFn: () => api.post<{ result: { moved: number; overflow: number; restored: number } }>("/schedule/replan/"),
    onSuccess: ({ result }) => {
      invalidatePlan(client);
      toast.success("Schedule re-optimized", {
        description: result.moved || result.restored || result.overflow ? `${result.moved} moved · ${result.restored} restored · ${result.overflow} postponed` : "Everything was already in its best slot.",
      });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  if (isLoading) return <PageSkeleton />;
  if (error || !data) return <ErrorState error={error} onRetry={() => refetch()} />;

  const today = data.today;
  const byDay = data.events.reduce<Record<string, TaskEvent[]>>((acc, event) => {
    (acc[event.occurred_on] ??= []).push(event);
    return acc;
  }, {});

  return (
    <div className="space-y-5 lg:space-y-6">
      <PageHeader
        eyebrow={
          <>
            <CalendarClock className="size-3.5" /> Smart rescheduling
          </>
        }
        title="Your schedule, self-healing"
        subtitle={`Missed work moves to your next free slots automatically, most important first. No day goes over ${fmtMinutes(data.budget.default_limit)} unless you extend today, and your ${fmtDate(data.plan.deadline, "MMM d")} deadline never moves.`}
        actions={
          <>
            <Button variant="secondary" icon={<RefreshCw className="size-4" />} loading={replan.isPending} onClick={() => replan.mutate()}>
              Re-optimize now
            </Button>
            <Button variant="primary" icon={<Zap className="size-4" />} onClick={() => actions.openBudget("more")}>
              Study more today
            </Button>
          </>
        }
      />

      <FadeIn>
        <HealthCard data={data} />
      </FadeIn>

      <div className="grid gap-5 lg:grid-cols-12 lg:gap-6">
        <FadeIn delay={0.05} className="lg:col-span-8">
          <Card className="h-full p-5 sm:p-6">
            <CardHeader title="Next 3 weeks of load" subtitle="Stacked minutes per track. The dashed line is each day's budget." icon={<TrendingUp className="size-4" />} />
            <div className="mt-4">
              <LoadChart days={data.days} tracks={meta?.tracks ?? []} limit={data.budget.default_limit} height={300} />
            </div>
            <div className="mt-3 flex flex-wrap gap-3 text-[11.5px] text-ink-500">
              {(meta?.tracks ?? []).map((t) => (
                <span key={t.slug} className="flex items-center gap-1.5">
                  <span className="size-2 rounded-full" style={{ background: t.color }} /> {t.short_name}
                </span>
              ))}
              <span className="flex items-center gap-1.5">
                <span className="size-2 rounded-full" style={{ background: WEEKLY_COLOR }} /> Weekly review & quiz
              </span>
            </div>
          </Card>
        </FadeIn>
        <FadeIn delay={0.08} className="lg:col-span-4">
          <Card className="h-full p-5 sm:p-6">
            <CardHeader
              title="Today's budget"
              subtitle={data.budget.is_extended ? "Extended at your request (today only)" : `Default ${fmtMinutes(data.budget.default_limit)}`}
              icon={<TimerReset className="size-4" />}
            />
            <div className="mt-4 flex items-baseline justify-between">
              <span className="font-display text-[32px] leading-none font-medium tabular">{fmtMinutes(data.budget.capacity, true)}</span>
              <span className="text-[12.5px] text-ink-500">{fmtMinutes(data.budget.free_minutes)} free</span>
            </div>
            <BudgetMeter className="mt-4" capacity={data.budget.capacity} used={data.budget.used_minutes} scheduled={data.budget.scheduled_minutes} defaultLimit={data.budget.default_limit} />
            <div className="mt-5 grid grid-cols-2 gap-2">
              <Button variant="accent" icon={<Zap className="size-4" />} onClick={() => actions.openBudget("more")}>
                Add time
              </Button>
              <Button variant="secondary" onClick={() => actions.openBudget("lighter")}>
                Lighter day
              </Button>
            </div>
            <div className="mt-5 space-y-2 rounded-2xl bg-sand-50 p-4 text-[12.5px] leading-relaxed text-ink-600 ring-1 ring-sand-200">
              <p className="font-semibold text-ink-900">Rules the scheduler follows</p>
              <p>1. Every day stays within its budget ({fmtMinutes(data.budget.default_limit)} by default).</p>
              <p>2. Only you can raise a budget, and only for today.</p>
              <p>3. Missed and overdue tasks go first, by priority, then plan order.</p>
              <p>4. If work can't fit before the deadline, optional tasks are flagged instead of moving the deadline.</p>
            </div>
          </Card>
        </FadeIn>
      </div>

      <div className="grid gap-5 lg:grid-cols-3 lg:gap-6">
        <FadeIn delay={0.1}>
          <Card className="h-full p-5 sm:p-6">
            <CardHeader title="Rescheduled after a miss" subtitle={`${data.backlog.length} open`} icon={<Hourglass className="size-4" />} />
            <div className="-mx-2 mt-3 space-y-0.5">
              {data.backlog.length === 0 ? (
                <EmptyState icon={<CheckCircle2 className="size-5" />} title="No missed work" detail="Everything you missed has been completed." />
              ) : (
                data.backlog.map((task) => <TaskItem key={task.id} task={task} today={today} variant={task.scheduled_date === today ? "today" : "list"} showDate compact />)
              )}
            </div>
          </Card>
        </FadeIn>
        <FadeIn delay={0.12}>
          <Card className="h-full p-5 sm:p-6">
            <CardHeader title="Won't fit before deadline" subtitle="Lowest-priority work is postponed first" icon={<AlertOctagon className="size-4" />} />
            <div className="-mx-2 mt-3 space-y-0.5">
              {data.overflow.length === 0 ? (
                <EmptyState icon={<CheckCircle2 className="size-5" />} title="Everything fits" detail="All remaining work is scheduled before your deadline." />
              ) : (
                data.overflow.map((task) => <TaskItem key={task.id} task={task} today={today} variant="future" compact />)
              )}
            </div>
          </Card>
        </FadeIn>
        <FadeIn delay={0.14}>
          <Card className="h-full p-5 sm:p-6">
            <CardHeader title="Postponed by you" subtitle="Won't be scheduled before the date you chose" icon={<PauseCircle className="size-4" />} />
            <div className="-mx-2 mt-3 space-y-0.5">
              {data.postponed.length === 0 ? (
                <EmptyState icon={<Inbox className="size-5" />} title="Nothing postponed" detail="Use “Move” on any task to postpone it." />
              ) : (
                data.postponed.map((task) => <TaskItem key={task.id} task={task} today={today} variant="list" showDate compact />)
              )}
            </div>
          </Card>
        </FadeIn>
      </div>

      <FadeIn delay={0.16}>
        <Card className="p-5 sm:p-6">
          <CardHeader title="Rescheduling activity" subtitle="Misses, your moves and deadline overflow, newest first" icon={<History className="size-4" />} />
          {data.events.length === 0 ? (
            <div className="mt-4">
              <EmptyState icon={<History className="size-5" />} title="No activity yet" />
            </div>
          ) : (
            <div className="mt-5 grid gap-6 md:grid-cols-2">
              {Object.entries(byDay).map(([day, events]) => (
                <div key={day}>
                  <div className="label-caps mb-2.5">{relativeDay(day, today)} · {fmtDate(day, "MMM d")}</div>
                  <ul className="space-y-2">
                    {events.map((event) => (
                      <li key={event.id} className="flex items-start gap-3 rounded-xl px-1 py-1">
                        <span className={clsx("mt-1.5 size-2 shrink-0 rounded-full", EVENT_DOT[event.type] ?? "bg-sand-400")} />
                        <button className="min-w-0 cursor-pointer text-left" onClick={() => actions.openTask(event.task.id)}>
                          <span className="block truncate text-[13px] font-medium text-ink-900 hover:underline">{event.task.title}</span>
                          <span className="text-[12px] text-ink-500">{describe(event, today)}</span>
                        </button>
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          )}
        </Card>
      </FadeIn>
    </div>
  );
}
