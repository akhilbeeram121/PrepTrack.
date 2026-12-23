import {useEffect, useRef, useState as useFoldState, type ReactNode} from "react";
function Fold({label,summary,revealKey=0,children}:{label:string;summary:string;revealKey?:number;children:ReactNode}){
 const [mode,setMode]=useFoldState<"closed"|"hover"|"pinned">("closed");
 const timer=useRef<number>(0);
 const trigger=useRef<HTMLButtonElement>(null);
 const lastReveal=useRef(0);
 useEffect(()=>{
  if(revealKey && revealKey!==lastReveal.current){
   lastReveal.current=revealKey;
   setMode("pinned");
  }
 },[revealKey]);
 const expanded=mode!=="closed";
 return <section onPointerEnter={e=>{
   clearTimeout(timer.current);
   if(e.pointerType==="mouse" && matchMedia("(hover:hover)").matches && !expanded)setMode("hover");
 }} onPointerLeave={e=>{
   const el=e.currentTarget;
   timer.current=window.setTimeout(()=>{if(!el.matches(":focus-within"))setMode(m=>m==="hover"?"closed":m)},220)
 }} onBlur={e=>{if(!e.currentTarget.contains(e.relatedTarget)&&!e.currentTarget.matches(":hover"))setMode(m=>m==="hover"?"closed":m)}}
 onKeyDown={e=>{if(e.key==="Escape" && !e.defaultPrevented){setMode("closed");trigger.current?.focus()}}}>
  <button ref={trigger} className="flex w-full items-center justify-between rounded-2xl bg-white px-5 py-3 text-left ring-1 ring-sand-200 hover:ring-accent" aria-expanded={expanded} onClick={e=>setMode(mode==="pinned" || (expanded && !e.detail)?"closed":"pinned")}>
   <span className="text-sm font-semibold">{label}<span className="mt-1 block text-xs font-normal text-ink-600">{summary}</span></span><span aria-hidden>{expanded?"−":"+"}</span>
  </button>
  <div hidden={!expanded} className="pt-2">{children}</div>
 </section>
}

import clsx from "clsx";
import { motion } from "framer-motion";
import {
  ArrowRight,
  BookMarked,
  CalendarClock,
  CalendarDays,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Coffee,
  History,
  Info,
  Layers,
  ListChecks,
  Plus,
  RotateCcw,
  ShieldCheck,
  Sunrise,
  Target,
  Zap,
} from "lucide-react";
import { useNavigate, useParams } from "react-router";

import { AssignmentGroups } from "../components/questions";
import { useTaskActions } from "../components/TaskActions";
import { BudgetMeter, TaskItem } from "../components/tasks";
import { TrackChip } from "../components/TrackIcon";
import {
  Badge,
  Button,
  ButtonLink,
  Card,
  CardHeader,
  EmptyState,
  ErrorState,
  FadeIn,
  KeyValue,
  PageHeader,
  PageSkeleton,
  inputClass,
} from "../components/ui";
import { fmtDate, fmtMinutes, plural, relativeDay, shiftDay } from "../lib/format";
import { useDay, useMeta, useResetBudget } from "../lib/queries";

export default function Planner() {
  const { date: param } = useParams();
  const { data: meta } = useMeta();
  const today = meta?.today;
  const date = param && /^\d{4}-\d{2}-\d{2}$/.test(param) ? param : today;
  const navigate = useNavigate();
  const actions = useTaskActions();
  const resetBudget = useResetBudget();
  const { data: day, isLoading, error, refetch, isFetching } = useDay(date ?? "");

  if (!date || !today || isLoading) return <PageSkeleton />;
  if (error || !day) return <ErrorState error={error} onRetry={() => refetch()} />;

  const go = (value: string) => navigate(value === today ? "/planner" : `/planner/${value}`);
  const pending = day.tasks.filter((t) => t.status === "pending");
  const completed = day.tasks.filter((t) => t.status === "completed");
  const variant = day.is_today ? "today" : day.is_future ? "future" : "past";
  const totalPlanned = day.used_minutes + day.scheduled_minutes;

  return (
    <div>
      <PageHeader
        eyebrow={
          <>
            <CalendarDays className="size-3.5" /> Daily planner · Week {day.week}
          </>
        }
        title={
          <>
            {relativeDay(day.date, today)}
            <span className="text-ink-400"> · {fmtDate(day.date, "MMM d")}</span>
          </>
        }
        subtitle={day.in_plan ? day.week_theme : "This date is outside your 6-month plan."}
        actions={
          <>
            <div className="flex items-center gap-1 rounded-xl bg-white p-1 ring-1 ring-sand-200">
              <Button size="icon" variant="ghost" aria-label="Previous day" onClick={() => go(shiftDay(date, -1))}>
                <ChevronLeft className="size-4" />
              </Button>
              <input
                type="date"
                aria-label="Pick a day"
                className={clsx(inputClass, "!w-[150px] !border-0 !py-1.5 !shadow-none")}
                value={date}
                min={day.plan_start}
                max={day.deadline}
                onChange={(e) => e.target.value && go(e.target.value)}
              />
              <Button size="icon" variant="ghost" aria-label="Next day" onClick={() => go(shiftDay(date, 1))}>
                <ChevronRight className="size-4" />
              </Button>
            </div>
            {!day.is_today && (
              <Button variant="secondary" icon={<Sunrise className="size-4" />} onClick={() => go(today)}>
                Today
              </Button>
            )}
            <Button className="lg:hidden" variant="primary" aria-label="Add task" icon={<Plus className="size-4" />} onClick={() => actions.openAddTask(day.is_past ? today : day.date)}>
              <span className="hidden sm:inline">Add task</span>
            </Button>
          </>
        }
      />

      {/* Week strip */}
      <FadeIn>
        <div className="mb-6 grid grid-cols-7 gap-1.5 sm:gap-2.5">
          {day.week_strip.map((d) => {
            const selected = d.date === day.date;
            const load = Math.min(100, (d.planned / Math.max(d.capacity, 1)) * 100);
            const doneRatio = d.planned ? Math.min(100, (d.completed_planned / d.planned) * 100) : 0;
            return (
              <button
                key={d.date}
                onClick={() => go(d.date)}
                className={clsx(
                  "relative cursor-pointer rounded-2xl px-1.5 py-2.5 text-center ring-1 transition sm:px-3 sm:py-3",
                  selected ? "bg-ink-900 text-sand-50 ring-ink-900 shadow-[var(--shadow-lift)]" : "bg-white text-ink-800 ring-sand-200 hover:ring-sand-400",
                )}
              >
                <div className={clsx("text-[10.5px] font-semibold tracking-wide uppercase", selected ? "text-sand-300" : "text-ink-500")}>{d.weekday}</div>
                <div className="mt-0.5 font-display text-[19px] leading-tight font-medium sm:text-[22px]">{fmtDate(d.date, "d")}</div>
                <div className={clsx("mx-auto mt-2 h-1.5 w-full max-w-[64px] overflow-hidden rounded-full", selected ? "bg-white/15" : "bg-sand-100")}>
                  <div className={clsx("h-full rounded-full", selected ? "bg-accent" : "bg-ink-800")} style={{ width: `${load}%` }} />
                </div>
                <div className={clsx("mt-1.5 hidden text-[10.5px] sm:block", selected ? "text-sand-300" : "text-ink-500")}>
                  {d.is_future ? fmtMinutes(d.planned, true) : `${Math.round(doneRatio)}% done`}
                </div>
                {d.is_today && <span className="absolute top-1.5 right-1.5 size-1.5 rounded-full bg-accent" />}
                {d.missed_count > 0 && !d.is_future && <span className="absolute top-1.5 left-1.5 size-1.5 rounded-full bg-brick" title="Missed tasks" />}
              </button>
            );
          })}
        </div>
      </FadeIn>

      <div className="grid gap-5 lg:grid-cols-12 lg:gap-6">
        <div className="space-y-5 lg:col-span-8">
          <FadeIn delay={0.04}>
            <Fold
              key={day.date}
              revealKey={
                actions.lastAdded &&
                (actions.lastAdded.date === day.date || day.tasks.some((t) => t.id === actions.lastAdded!.id))
                  ? actions.lastAdded.seq
                  : 0
              }
              label={day.is_past ? "What you did" : day.is_today ? "Today’s tasks" : "Planned tasks"}
              summary={`${completed.length}/${day.tasks.length} done · ${fmtMinutes(day.scheduled_minutes)} remaining`}
            >
<Card className="p-5 sm:p-6">
              <CardHeader
                title={day.is_past ? "What you did" : day.is_today ? "Today's tasks" : "Planned tasks"}
                subtitle={
                  day.is_past
                    ? `${plural(completed.length, "task")} completed`
                    : `${plural(pending.length, "task")} left · ${fmtMinutes(day.scheduled_minutes)} planned${completed.length ? ` · ${completed.length} done` : ""}`
                }
                icon={<ListChecks className="size-4" />}
                action={isFetching ? <span className="text-[12px] text-ink-400">Syncing…</span> : null}
              />
              <div className={clsx("-mx-2 mt-3 space-y-0.5 transition-opacity", isFetching && "opacity-70")} data-testid="day-tasks">
                {day.tasks.length === 0 && (
                  <EmptyState
                    icon={<CalendarDays className="size-5" />}
                    title={day.is_past ? "No tasks were completed on this day" : "Nothing planned"}
                    detail={day.is_today ? "Free day! Pull your next tasks in or add your own." : day.is_future ? "This day has room for new work." : undefined}
                    action={day.is_today ? <Button onClick={() => actions.openBudget("more")}>Study more today</Button> : undefined}
                  />
                )}
                {pending.map((task) => (
                  <TaskItem key={task.id} task={task} today={today} variant={variant} />
                ))}
                {completed.length > 0 && pending.length > 0 && <div className="mx-3 my-2 border-t border-dashed border-sand-200" />}
                {completed.map((task) => (
                  <TaskItem key={task.id} task={task} today={today} variant={variant} />
                ))}
              </div>
              {day.is_today && pending.length === 0 && completed.length > 0 && (
                <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-sage-soft/70 p-4 ring-1 ring-sage/15">
                  <p className="flex items-center gap-2 text-[13px] text-ink-800">
                    <CheckCircle2 className="size-4 text-sage" />
                    <span>
                      <span className="font-semibold">All done for today.</span> Work ahead by pulling in tomorrow's tasks.
                    </span>
                  </p>
                  <Button size="sm" variant="primary" icon={<Zap className="size-3.5" />} onClick={() => actions.openBudget("more")}>
                    Study more
                  </Button>
                </motion.div>
              )}
            </Card>
            </Fold>
          </FadeIn>

          {day.assignments.length > 0 && (
            <FadeIn delay={0.05}>
              <Fold key={day.date} label={"Daily FAANG assignment"} summary={`${day.assignment_stats.solved}/${day.assignment_stats.total} solved · outside budget`}>
<Card className="p-5 sm:p-6" data-testid="daily-assignment">
                <CardHeader
                  title="Daily FAANG assignment"
                  subtitle={`${day.assignment_review ? "Review day: questions from this week's topics" : "Previously asked and highly expected questions for this day's topics"} · extra practice, outside your ${fmtMinutes(day.default_limit)} budget`}
                  icon={<Target className="size-4" />}
                  action={
                    <Badge tone={day.assignment_stats.solved === day.assignment_stats.total ? "sage" : "neutral"}>
                      {day.assignment_stats.solved}/{day.assignment_stats.total} solved
                    </Badge>
                  }
                />
                <div className="mt-4">
                  <AssignmentGroups groups={day.assignments} />
                </div>
                <ButtonLink to="/questions" size="sm" variant="ghost" className="mt-3 -ml-2" icon={<BookMarked className="size-3.5" />}>
                  Browse all previously asked questions
                </ButtonLink>
              </Card>
            </Fold>
            </FadeIn>
          )}

          {day.optional_lessons.length > 0 && (
            <FadeIn delay={0.055}>
              <Fold key={day.date} label={`Optional · ${day.optional_label}`} summary={`${day.optional_lessons.filter(t=>t.status==="completed").length}/${day.optional_lessons.length} lessons · ${day.optional_assignment_stats.solved}/${day.optional_assignment_stats.total} solved`}>
<Card className="border border-dashed border-sand-300 p-5 sm:p-6" data-testid="optional-track">
                <CardHeader
                  title={`Optional · ${day.optional_label}`}
                  subtitle={`${day.optional_reason}. Do them any day; they never count toward your budget or progress.`}
                  icon={day.optional_stack === "java" ? <Coffee className="size-4" /> : <Layers className="size-4" />}
                  action={
                    <Badge tone={day.optional_lessons.every((t) => t.status === "completed") ? "sage" : "neutral"}>
                      {day.optional_lessons.filter((t) => t.status === "completed").length}/{day.optional_lessons.length} done
                    </Badge>
                  }
                />
                <details className="mt-3"><summary className="py-3 text-sm font-medium">Lessons · {day.optional_lessons.length}</summary>
                  {day.optional_lessons.map((task) => (
                    <TaskItem key={task.id} task={task} today={today} variant="today" />
                  ))}
                </details>
                {day.optional_assignments.length > 0 && (
                  <div className="mt-5" data-testid="optional-assignment">
                    <div className="mb-2 flex items-center justify-between gap-2">
                      <span className="label-caps">Optional daily assignment</span>
                      <Badge tone={day.optional_assignment_stats.solved === day.optional_assignment_stats.total ? "sage" : "neutral"}>
                        {day.optional_assignment_stats.solved}/{day.optional_assignment_stats.total} solved
                      </Badge>
                    </div>
                    <AssignmentGroups groups={day.optional_assignments} />
                  </div>
                )}
              </Card>
            </Fold>
            </FadeIn>
          )}

          {day.is_past && day.missed.length > 0 && (
            <FadeIn delay={0.06}>
              <Card className="p-5 sm:p-6">
                <CardHeader
                  title="Missed on this day"
                  subtitle="These were rescheduled automatically. Important work went first."
                  icon={<History className="size-4" />}
                />
                <ul className="mt-4 space-y-2">
                  {day.missed.map((task) => (
                    <li key={`${task.id}-${task.missed_on}`} className="flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-sand-50 px-4 py-3 ring-1 ring-sand-200">
                      <span className="min-w-0">
                        <span className="block truncate text-[13.5px] font-medium text-ink-900">{task.title}</span>
                        <span className="mt-1 flex items-center gap-2">
                          <TrackChip track={task.track} size="sm" />
                          <span className="text-[12px] text-ink-500">{fmtMinutes(task.estimated_minutes)}</span>
                        </span>
                      </span>
                      <span className="flex items-center gap-2 text-[12.5px]">
                        <ArrowRight className="size-3.5 text-ink-400" />
                        {task.status === "completed" ? (
                          <Badge tone="sage">Done {relativeDay(task.completed_on, today).toLowerCase()}</Badge>
                        ) : task.status === "skipped" ? (
                          <Badge>Skipped</Badge>
                        ) : (
                          <Badge tone="amber">{task.scheduled_date ? `Now ${relativeDay(task.scheduled_date, today).toLowerCase()}` : "Postponed past deadline"}</Badge>
                        )}
                      </span>
                    </li>
                  ))}
                </ul>
              </Card>
            </FadeIn>
          )}
        </div>

        <div className="space-y-5 lg:col-span-4">
          <FadeIn delay={0.08}>
            <Fold key={day.date} label={day.is_past?"Day summary":"Study budget"} summary={`${fmtMinutes(day.used_minutes)} done · ${fmtMinutes(day.scheduled_minutes)} planned · ${fmtMinutes(day.capacity)} limit`}>
<Card className="p-5 sm:p-6">
              <CardHeader
                title={day.is_past ? "Day summary" : "Study budget"}
                subtitle={
                  day.is_past
                    ? fmtDate(day.date, "EEEE, MMM d")
                    : day.is_extended
                      ? `Extended to ${fmtMinutes(day.capacity)} at your request`
                      : `Max ${fmtMinutes(day.capacity)} per day`
                }
                icon={<ShieldCheck className="size-4" />}
              />
              {day.is_past ? (
                <div className="mt-4">
                  <KeyValue label="Planned" value={fmtMinutes(day.snapshot?.planned_minutes ?? 0)} />
                  <KeyValue label="Studied" value={fmtMinutes(day.snapshot?.completed_minutes ?? completed.reduce((s, t) => s + (t.actual_minutes ?? t.estimated_minutes), 0))} className="border-t border-sand-100" />
                  <KeyValue label="Missed" value={`${fmtMinutes(day.snapshot?.missed_minutes ?? 0)} · ${plural(day.snapshot?.missed_count ?? 0, "task")}`} className="border-t border-sand-100" />
                  <KeyValue label="Budget" value={fmtMinutes(day.capacity)} className="border-t border-sand-100" />
                </div>
              ) : (
                <>
                  <div className="mt-4 flex items-baseline justify-between">
                    <span className="font-display text-[30px] leading-none font-medium tabular">{fmtMinutes(totalPlanned, true)}</span>
                    <span className="text-[12.5px] text-ink-500">of {fmtMinutes(day.capacity)} · {fmtMinutes(day.free_minutes)} free</span>
                  </div>
                  <BudgetMeter className="mt-4" capacity={day.capacity} used={day.used_minutes} scheduled={day.scheduled_minutes} defaultLimit={day.default_limit} />
                  {day.is_today ? (
                    <div className="mt-5 grid grid-cols-2 gap-2">
                      <Button variant="accent" icon={<Zap className="size-4" />} onClick={() => actions.openBudget("more")}>
                        Study more
                      </Button>
                      <Button variant="secondary" onClick={() => actions.openBudget("lighter")}>
                        Lighter day
                      </Button>
                      {day.is_extended && (
                        <Button variant="ghost" className="col-span-2" icon={<RotateCcw className="size-4" />} loading={resetBudget.isPending} onClick={() => resetBudget.mutate()}>
                          Reset to {fmtMinutes(day.default_limit)}
                        </Button>
                      )}
                    </div>
                  ) : (
                    <p className="mt-4 rounded-xl bg-sand-50 p-3 text-[12.5px] leading-relaxed text-ink-600 ring-1 ring-sand-200">
                      Want to do these sooner? Use <span className="font-medium text-ink-900">Do today</span> on a task. You'll be asked before today goes over its limit.
                    </p>
                  )}
                </>
              )}
            </Card>
            </Fold>
          </FadeIn>

          {day.is_today && day.next_up.length > 0 && (
            <FadeIn delay={0.1}>
              <Fold
                key={day.date}
                revealKey={actions.lastAdded && day.next_up.some((t) => t.id === actions.lastAdded!.id) ? actions.lastAdded.seq : 0}
                label={"Next up"}
                summary={`${day.next_up.length} upcoming tasks`}
              >
<Card className="p-5 sm:p-6">
                <CardHeader title="Next up" subtitle="Finish early? Pull these into today." icon={<CalendarClock className="size-4" />} />
                <div className="-mx-2 mt-3 space-y-0.5">
                  {day.next_up.map((task) => (
                    <TaskItem key={task.id} task={task} today={today} variant="future" showDate compact />
                  ))}
                </div>
              </Card>
            </Fold>
            </FadeIn>
          )}

          <FadeIn delay={0.12}>
            <Fold key={day.date} label={"How your schedule adapts"} summary={`Daily limits, missed work and deadlines`}>
<Card className="p-5 sm:p-6">
              <CardHeader title="How your schedule adapts" icon={<Info className="size-4" />} />
              <ul className="mt-3 space-y-2.5 text-[12.5px] leading-relaxed text-ink-600">
                <li>• No day goes over <span className="font-medium text-ink-900">{fmtMinutes(day.default_limit)}</span> unless you extend today yourself.</li>
                <li>• Missed tasks move to your next free slots, critical work first.</li>
                <li>• Pulled-forward tasks you don't finish return to their planned day.</li>
                <li>• Your deadline never moves. Low-priority work is flagged if it can't fit.</li>
              </ul>
              <ButtonLink to="/schedule" size="sm" variant="ghost" className="mt-3 -ml-2" icon={<CalendarClock className="size-3.5" />}>
                Open smart schedule
              </ButtonLink>
            </Card>
            </Fold>
          </FadeIn>
        </div>
      </div>
    </div>
  );
}
