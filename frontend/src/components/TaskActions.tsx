import clsx from "clsx";
import {
  ArrowRight,
  CalendarClock,
  CheckCircle2,
  CirclePlay,
  ClipboardCheck,
  Clock,
  ExternalLink,
  History,
  RotateCcw,
  Save,
  SkipForward,
  Sparkles,
  Trash2,
  Undo2,
  Zap,
} from "lucide-react";
import { type ReactNode, createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router";
import { toast } from "sonner";

import { ApiError } from "../lib/api";
import { fmtDate, fmtDateTime, fmtMinutes, plural, relativeDay, shiftDay } from "../lib/format";
import {
  errorMessage,
  useCreateTask,
  useDeleteTask,
  useExtendToday,
  useMeta,
  useMoveTask,
  useResetBudget,
  useSetBudget,
  useTask,
  useTaskAction,
  useUpdateTask,
} from "../lib/queries";
import type { Budget, Task } from "../lib/types";
import { Modal, Sheet } from "./overlay";
import { PriorityBadge } from "./tasks";
import { TrackChip } from "./TrackIcon";
import { Badge, Button, Field, KeyValue, Segmented, inputClass } from "./ui";

interface TaskActionsApi {
  openTask: (id: number) => void;
  doToday: (task: Task) => void;
  move: (task: Task, date: string) => void;
  pickDate: (task: Task) => void;
  openBudget: (mode?: "more" | "lighter") => void;
  openAddTask: (date?: string) => void;
  lastAdded: { id: number; date: string; seq: number } | null;
}

const Ctx = createContext<TaskActionsApi | null>(null);

export function useTaskActions(): TaskActionsApi {
  const value = useContext(Ctx);
  if (!value) throw new Error("useTaskActions must be used inside <TaskActionsProvider>");
  return value;
}

interface NeedsTime {
  task: Task;
  needed: number;
  capacity: number;
  newCapacity: number;
}

export function TaskActionsProvider({ children }: { children: ReactNode }) {
  const { data: meta } = useMeta();
  const today = meta?.today ?? "";
  const [openId, setOpenId] = useState<number | null>(null);
  const [needs, setNeeds] = useState<NeedsTime | null>(null);
  const [picking, setPicking] = useState<Task | null>(null);
  const [budgetMode, setBudgetMode] = useState<"more" | "lighter" | null>(null);
  const [adding, setAdding] = useState<string | null>(null);
  const [lastAdded, setLastAdded] = useState<{ id: number; date: string; seq: number } | null>(null);
  const moveTask = useMoveTask();

  const move = useCallback(
    (task: Task, date: string, extend = false) => {
      moveTask.mutate(
        { task, date, extend },
        {
          onSuccess: (updated) => {
            setNeeds(null);
            setPicking(null);
            const where = relativeDay(updated.scheduled_date, today);
            if (date === today) toast.success("Moved into today", { description: updated.title });
            else if (updated.scheduled_date && updated.scheduled_date !== date)
              toast.success(`Scheduled for ${where}`, { description: `${fmtDate(date)} was full, so the scheduler used the next free slot.` });
            else toast.success(`Moved to ${where}`, { description: updated.title });
          },
          onError: (error) => {
            if (error instanceof ApiError && error.status === 409 && error.data?.can_extend) {
              setNeeds({
                task,
                needed: Number(error.data.needed_minutes ?? 0),
                capacity: Number(error.data.capacity ?? 0),
                newCapacity: Number(error.data.new_capacity ?? 0),
              });
              return;
            }
            toast.error(errorMessage(error));
          },
        },
      );
    },
    [moveTask, today],
  );

  const api = useMemo<TaskActionsApi>(
    () => ({
      openTask: (id) => setOpenId(id),
      doToday: (task) => move(task, today),
      move: (task, date) => move(task, date),
      pickDate: (task) => setPicking(task),
      openBudget: (mode = "more") => setBudgetMode(mode),
      openAddTask: (date) => setAdding(date && date >= today ? date : today),
      lastAdded,
    }),
    [move, today, lastAdded],
  );

  return (
    <Ctx.Provider value={api}>
      {children}
      <TaskSheet id={openId} onClose={() => setOpenId(null)} today={today} />
      <Modal
        open={!!needs}
        onClose={() => setNeeds(null)}
        title="Extend today's study time?"
        description={
          needs
            ? `Today's ${needs.capacity}-minute budget is full. Moving “${needs.task.title}” needs ${needs.needed} more minutes. Your daily limit stays at its default for every other day.`
            : undefined
        }
        size="sm"
        footer={
          <>
            <Button variant="ghost" onClick={() => setNeeds(null)}>
              Not today
            </Button>
            <Button
              variant="primary"
              loading={moveTask.isPending}
              icon={<Zap className="size-4" />}
              onClick={() => needs && move(needs.task, today, true)}
            >
              Extend to {needs ? fmtMinutes(needs.newCapacity) : ""} & move
            </Button>
          </>
        }
      />
      <MoveDateModal task={picking} today={today} deadline={meta?.plan?.deadline ?? today} onClose={() => setPicking(null)} onMove={(task, date) => move(task, date)} loading={moveTask.isPending} />
      <BudgetModal mode={budgetMode} onClose={() => setBudgetMode(null)} onModeChange={setBudgetMode} />
      <AddTaskModal
        date={adding}
        today={today}
        deadline={meta?.plan?.deadline ?? today}
        onClose={() => setAdding(null)}
        onAdded={(task) => setLastAdded((prev) => ({ id: task.id, date: task.scheduled_date ?? task.planned_date, seq: (prev?.seq ?? 0) + 1 }))}
      />
    </Ctx.Provider>
  );
}

// --------------------------------------------------------------------------- move to a date

function MoveDateModal({
  task,
  today,
  deadline,
  onClose,
  onMove,
  loading,
}: {
  task: Task | null;
  today: string;
  deadline: string;
  onClose: () => void;
  onMove: (task: Task, date: string) => void;
  loading: boolean;
}) {
  const [date, setDate] = useState(shiftDay(today || "2026-01-01", 1));
  useEffect(() => {
    if (task && today) setDate(shiftDay(today, 1));
  }, [task, today]);
  const quick = [
    { label: "Today", value: today },
    { label: "Tomorrow", value: shiftDay(today || "2026-01-01", 1) },
    { label: "In 2 days", value: shiftDay(today || "2026-01-01", 2) },
    { label: "Next week", value: shiftDay(today || "2026-01-01", 7) },
  ];
  return (
    <Modal
      open={!!task}
      onClose={onClose}
      title="Move task"
      description={task ? `“${task.title}” · ${fmtMinutes(task.estimated_minutes)}` : undefined}
      size="sm"
      footer={
        <>
          <Button variant="ghost" onClick={onClose}>
            Cancel
          </Button>
          <Button variant="primary" loading={loading} onClick={() => task && onMove(task, date)} icon={<CalendarClock className="size-4" />}>
            Move to {relativeDay(date, today)}
          </Button>
        </>
      }
    >
      <div className="flex flex-wrap gap-2">
        {quick.map((q) => (
          <button
            key={q.label}
            onClick={() => setDate(q.value)}
            className={clsx(
              "cursor-pointer rounded-xl px-3 py-1.5 text-[13px] font-medium ring-1 transition",
              date === q.value ? "bg-ink-900 text-sand-50 ring-ink-900" : "bg-white text-ink-700 ring-sand-300 hover:bg-sand-50",
            )}
          >
            {q.label}
          </button>
        ))}
      </div>
      <div className="mt-4">
        <Field label="Or pick a date" hint="Moving later postpones the task. Moving earlier pins it to that day if it has room.">
          <input type="date" className={inputClass} value={date} min={today} max={deadline} onChange={(e) => setDate(e.target.value)} />
        </Field>
      </div>
    </Modal>
  );
}

// --------------------------------------------------------------------------- today's budget

function BudgetModal({
  mode,
  onClose,
  onModeChange,
}: {
  mode: "more" | "lighter" | null;
  onClose: () => void;
  onModeChange: (mode: "more" | "lighter") => void;
}) {
  const { data: meta } = useMeta();
  const extend = useExtendToday();
  const setBudget = useSetBudget();
  const reset = useResetBudget();
  const [extra, setExtra] = useState(60);
  const [pull, setPull] = useState(true);
  const [lighter, setLighter] = useState(90);
  const limit = meta?.plan?.daily_limit ?? 180;

  const done = (budget: Budget, verb: string) => {
    const moved = budget.pulled ?? [];
    toast.success(`${verb}: today's budget is ${fmtMinutes(budget.capacity)}`, {
      description: moved.length ? `Moved into today: ${moved.map((t) => t.title).join(" · ")}` : "No extra tasks needed moving.",
    });
    onClose();
  };

  return (
    <Modal
      open={!!mode}
      onClose={onClose}
      title={mode === "lighter" ? "Plan a lighter day" : "Study more today"}
      description={
        mode === "lighter"
          ? "Lower today's budget and the scheduler moves the extra work to your next free slots, most important tasks first."
          : `Your daily limit is ${limit} min. Extra time goes only to today: overdue work fills it first, then your next tasks are pulled forward.`
      }
      footer={
        mode === "lighter" ? (
          <>
            <Button variant="ghost" loading={reset.isPending} onClick={() => reset.mutate(undefined, { onSuccess: (b) => done(b, "Reset") })} icon={<RotateCcw className="size-4" />}>
              Reset to {fmtMinutes(limit)}
            </Button>
            <Button variant="primary" loading={setBudget.isPending} onClick={() => setBudget.mutate(lighter, { onSuccess: (b) => done(b, "Updated") })}>
              Set today to {fmtMinutes(lighter)}
            </Button>
          </>
        ) : (
          <>
            <Button variant="ghost" onClick={onClose}>
              Cancel
            </Button>
            <Button
              variant="accent"
              loading={extend.isPending}
              icon={<Zap className="size-4" />}
              onClick={() => extend.mutate({ extra, pull }, { onSuccess: (b) => done(b, `+${extra} min added`) })}
            >
              Add {fmtMinutes(extra)} today
            </Button>
          </>
        )
      }
    >
      <Segmented
        value={mode ?? "more"}
        onChange={onModeChange}
        options={[
          { value: "more", label: "Study more" },
          { value: "lighter", label: "Lighter day" },
        ]}
      />
      {mode !== "lighter" ? (
        <div className="mt-5 space-y-4">
          <div className="grid grid-cols-4 gap-2">
            {[30, 60, 90, 120].map((value) => (
              <button
                key={value}
                onClick={() => setExtra(value)}
                className={clsx(
                  "cursor-pointer rounded-2xl px-2 py-3 text-center ring-1 transition",
                  extra === value ? "bg-ink-900 text-sand-50 ring-ink-900" : "bg-white text-ink-800 ring-sand-300 hover:bg-sand-50",
                )}
              >
                <div className="font-display text-xl font-medium">+{value}</div>
                <div className={clsx("text-[11px]", extra === value ? "text-sand-300" : "text-ink-500")}>minutes</div>
              </button>
            ))}
          </div>
          <label className="flex cursor-pointer items-start gap-3 rounded-2xl bg-sand-50 p-3.5 ring-1 ring-sand-200">
            <input type="checkbox" checked={pull} onChange={(e) => setPull(e.target.checked)} className="mt-0.5 size-4 accent-ink-900" />
            <span className="text-[13px] text-ink-700">
              <span className="font-medium text-ink-900">Pull tomorrow's tasks into today</span>
              <br />
              Work ahead in plan order. Pulled tasks you don't finish go back to their planned day with no penalty.
            </span>
          </label>
        </div>
      ) : (
        <div className="mt-5 space-y-4">
          <div className="flex items-baseline justify-between">
            <span className="text-[13px] text-ink-600">Today's budget</span>
            <span className="font-display text-2xl font-medium tabular">{fmtMinutes(lighter)}</span>
          </div>
          <input type="range" min={0} max={limit} step={15} value={lighter} onChange={(e) => setLighter(Number(e.target.value))} className="w-full" aria-label="Today's budget in minutes" />
          <div className="flex gap-2">
            {[0, 60, 90, 120].map((value) => (
              <Button key={value} size="sm" variant={lighter === value ? "primary" : "secondary"} onClick={() => setLighter(value)}>
                {value === 0 ? "Rest day" : fmtMinutes(value)}
              </Button>
            ))}
          </div>
        </div>
      )}
    </Modal>
  );
}

// --------------------------------------------------------------------------- add task

function AddTaskModal({ date, today, deadline, onClose, onAdded }: { date: string | null; today: string; deadline: string; onClose: () => void; onAdded?: (task: Task) => void }) {
  const { data: meta } = useMeta();
  const create = useCreateTask();
  const [form, setForm] = useState({ title: "", minutes: 45, priority: 2, date: today, track: "", description: "" });
  useEffect(() => {
    if (date) setForm((f) => ({ ...f, title: "", description: "", date }));
  }, [date]);
  const submit = () => {
    if (!form.title.trim()) {
      toast.error("Give the task a title.");
      return;
    }
    create.mutate(
      {
        title: form.title.trim(),
        estimated_minutes: form.minutes,
        priority: form.priority,
        planned_date: form.date,
        track: form.track || null,
        description: form.description,
      },
      {
        onSuccess: (task) => {
          onAdded?.(task);
          const moved = task.scheduled_date !== form.date;
          toast.success(moved ? `Added for ${relativeDay(task.scheduled_date, today)}` : "Task added", {
            description: moved ? `${fmtDate(form.date)} was full, so it went to the next free slot.` : task.title,
          });
          onClose();
        },
      },
    );
  };
  return (
    <Modal
      open={!!date}
      onClose={onClose}
      title="Add a study task"
      description="Custom tasks follow the same rules: they never push a day past its budget."
      footer={
        <>
          <Button variant="ghost" onClick={onClose}>
            Cancel
          </Button>
          <Button variant="primary" loading={create.isPending} onClick={submit}>
            Add task
          </Button>
        </>
      }
    >
      <form
        className="space-y-4"
        onSubmit={(e) => {
          e.preventDefault();
          submit();
        }}
      >
        <Field label="Title">
          {/* Functional updates: typing right after opening must not undo the date set on open. */}
          <input autoFocus className={inputClass} placeholder="e.g. Mock interview with a friend" value={form.title} maxLength={200} onChange={(e) => { const title = e.target.value; setForm((f) => ({ ...f, title })); }} />
        </Field>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Estimated minutes">
            <input type="number" min={5} max={180} step={5} className={inputClass} value={form.minutes} onChange={(e) => { const minutes = Math.max(5, Math.min(180, Number(e.target.value) || 5)); setForm((f) => ({ ...f, minutes })); }} />
          </Field>
          <Field label="Date">
            <input type="date" className={inputClass} min={today} max={deadline} value={form.date} onChange={(e) => { const value = e.target.value; setForm((f) => ({ ...f, date: value })); }} />
          </Field>
          <Field label="Priority">
            <select className={inputClass} value={form.priority} onChange={(e) => { const priority = Number(e.target.value); setForm((f) => ({ ...f, priority })); }}>
              <option value={1}>Critical</option>
              <option value={2}>High</option>
              <option value={3}>Medium</option>
              <option value={4}>Low / optional</option>
            </select>
          </Field>
          <Field label="Track">
            <select className={inputClass} value={form.track} onChange={(e) => { const track = e.target.value; setForm((f) => ({ ...f, track })); }}>
              <option value="">None</option>
              {meta?.tracks.map((t) => (
                <option key={t.slug} value={t.slug}>
                  {t.name}
                </option>
              ))}
            </select>
          </Field>
        </div>
        <Field label="Notes (optional)">
          <textarea rows={3} className={inputClass} value={form.description} maxLength={2000} onChange={(e) => { const description = e.target.value; setForm((f) => ({ ...f, description })); }} />
        </Field>
      </form>
    </Modal>
  );
}

// --------------------------------------------------------------------------- task details

const EVENT_TONE: Record<string, "neutral" | "accent" | "sage" | "amber" | "brick" | "slate" | "plum"> = {
  completed: "sage",
  missed: "brick",
  rescheduled: "amber",
  pulled: "slate",
  postponed: "plum",
  returned: "neutral",
  overflow: "brick",
  restored: "sage",
  skipped: "neutral",
  unskipped: "neutral",
  reopened: "neutral",
  created: "neutral",
};

function CustomTaskEditor({ task }: { task: Task }) {
  const update = useUpdateTask();
  const [title, setTitle] = useState(task.title);
  const [description, setDescription] = useState(task.description ?? "");
  const [minutes, setMinutes] = useState(String(task.estimated_minutes));
  const [priority, setPriority] = useState(task.priority);
  const scheduleChanged = task.status === "pending" &&
    (Number(minutes) !== task.estimated_minutes || priority !== task.priority);
  const changed = scheduleChanged || title.trim() !== task.title || description.trim() !== (task.description ?? "");
  return (
    <form className="mt-3 space-y-3" onSubmit={event => {
      event.preventDefault();
      if (!changed || !title.trim() || update.isPending) return;
      update.mutate({
        id: task.id, title: title.trim(), description: description.trim(),
        ...(scheduleChanged ? { estimated_minutes: Number(minutes), priority } : {}),
      }, {
        onSuccess: saved => {
          setMinutes(String(saved.estimated_minutes));
          setPriority(saved.priority);
          setTitle(saved.title);
          setDescription(saved.description ?? "");
          toast.success("Task updated");
        },
      });
    }}>
      <Field label="Task title">
        <input className={inputClass} required maxLength={200} value={title} disabled={update.isPending}
          onChange={event => setTitle(event.target.value)} />
      </Field>
      <Field label="Description">
        <textarea className={inputClass} rows={2} maxLength={2000} value={description} disabled={update.isPending}
          onChange={event => setDescription(event.target.value)} />
      </Field>
      {task.status === "pending" && (
        <div className="grid grid-cols-2 gap-3">
          <Field label="Estimate (min)">
            <input className={inputClass} type="number" min={5} max={180} required value={minutes}
              disabled={update.isPending} onChange={event => setMinutes(event.target.value)} />
          </Field>
          <Field label="Priority">
            <select className={inputClass} value={priority} disabled={update.isPending}
              onChange={event => setPriority(Number(event.target.value) as Task["priority"])}>
              <option value={1}>Critical</option>
              <option value={2}>High</option>
              <option value={3}>Medium</option>
              <option value={4}>Low / optional</option>
            </select>
          </Field>
        </div>
      )}
      {scheduleChanged && <p className="text-xs text-ink-600">Saving will recalculate your schedule{task.pinned ? " and unpin this task" : ""}.</p>}
      <div className="flex gap-2">
        <Button type="submit" variant="primary" disabled={!changed || !title.trim()} loading={update.isPending}>Save task</Button>
        {changed && <Button type="button" disabled={update.isPending} onClick={() => {
          setMinutes(String(task.estimated_minutes));
          setPriority(task.priority);
          setTitle(task.title);
          setDescription(task.description ?? "");
        }}>Discard edits</Button>}
      </div>
    </form>
  );
}

function TaskSheet({ id, onClose, today }: { id: number | null; onClose: () => void; today: string }) {
  const { data: task, isLoading } = useTask(id);
  const actions = useTaskActions();
  const mutate = useTaskAction();
  const update = useUpdateTask();
  const remove = useDeleteTask();
  const navigate = useNavigate();
  const [notes, setNotes] = useState("");
  const [actual, setActual] = useState<number>(0);
  useEffect(() => {
    setNotes(task?.notes ?? "");
  }, [task?.id, task?.notes]);
  useEffect(() => {
    setActual(task?.actual_minutes ?? task?.estimated_minutes ?? 0);
  }, [task?.id, task?.actual_minutes, task?.estimated_minutes]);

  const optional = !!task?.optional;
  const pending = task?.status === "pending";
  const done = task?.status === "completed";

  return (
    <Sheet open={id !== null} onClose={onClose} title={task?.is_custom ? "Edit task" : task?.kind_label ?? "Task"}>
      {isLoading || !task ? (
        <div className="space-y-3">
          <div className="skeleton h-8 w-3/4 rounded-xl" />
          <div className="skeleton h-24 rounded-xl" />
        </div>
      ) : (
        <div className="space-y-6">
          <div>
            <div className="flex flex-wrap items-center gap-1.5">
              <TrackChip track={task.track} />
              {pending && <PriorityBadge priority={task.priority} />}
              {done && <Badge tone="sage">Completed {relativeDay(task.completed_on, today).toLowerCase()}</Badge>}
              {task.status === "skipped" && <Badge>Skipped</Badge>}
              {task.missed_count > 0 && <Badge tone="brick">Missed {task.missed_count}×</Badge>}
              {task.is_revision && <Badge tone="plum">From your quiz</Badge>}
              {optional && <Badge tone="slate">Optional · not counted in your plan</Badge>}
            </div>
            {task.is_custom ? <CustomTaskEditor key={task.id} task={task} /> :
              <h2 className="mt-3 font-display text-[24px] leading-tight font-medium tracking-tight">{task.title}</h2>}
            {task.topic && <p className="mt-1 text-[13px] text-ink-500">{task.topic.name} · Week {task.topic.week}</p>}
          </div>

          <div className="flex flex-wrap gap-2">
            {pending && (optional || task.scheduled_date === today) && (
              <Button variant="primary" icon={<CheckCircle2 className="size-4" />} loading={mutate.isPending} onClick={() => mutate.mutate({ task, action: "complete", actual })}>
                Mark complete
              </Button>
            )}
            {pending && !optional && task.scheduled_date !== today && (
              <Button variant="primary" icon={<ArrowRight className="size-4" />} onClick={() => actions.doToday(task)}>
                Do it today
              </Button>
            )}
            {task.kind === "assessment" && task.assessment_week && (
              <Button
                variant="accent"
                icon={<ClipboardCheck className="size-4" />}
                onClick={() => {
                  onClose();
                  navigate(`/assessments/${task.assessment_week}`);
                }}
              >
                Open quiz
              </Button>
            )}
            {pending && !optional && (
              <Button icon={<CalendarClock className="size-4" />} onClick={() => actions.pickDate(task)}>
                Move
              </Button>
            )}
            {done && (
              <Button icon={<Undo2 className="size-4" />} onClick={() => mutate.mutate({ task, action: "reopen" })}>
                Mark not done
              </Button>
            )}
            {pending && !optional && (
              <Button variant="ghost" icon={<SkipForward className="size-4" />} onClick={() => mutate.mutate({ task, action: "skip" })}>
                Skip
              </Button>
            )}
            {task.status === "skipped" && (
              <Button icon={<RotateCcw className="size-4" />} onClick={() => mutate.mutate({ task, action: "unskip" })}>
                Restore
              </Button>
            )}
          </div>

          <div className="rounded-2xl bg-white p-4 ring-1 ring-sand-200">
            {optional ? (
              <KeyValue label="Plan day" value={`${fmtDate(task.planned_date)} · do it any day`} />
            ) : (
              <KeyValue label="Scheduled" value={task.status === "pending" ? relativeDay(task.scheduled_date, today) : fmtDate(task.scheduled_date)} />
            )}
            <KeyValue label="Originally planned" value={fmtDate(task.planned_date)} className="border-t border-sand-100" />
            <KeyValue label="Estimated time" value={fmtMinutes(task.estimated_minutes)} className="border-t border-sand-100" />
            {done && <KeyValue label="Time spent" value={fmtMinutes(task.actual_minutes)} className="border-t border-sand-100" />}
            {task.reschedule_count > 0 && <KeyValue label="Rescheduled" value={plural(task.reschedule_count, "time")} className="border-t border-sand-100" />}
          </div>

          {!task.is_custom && task.description && <p className="text-[13.5px] leading-relaxed whitespace-pre-line text-ink-700">{task.description}</p>}

          {task.topic?.videos && task.topic.videos.length > 0 && (
            <div>
              <div className="label-caps mb-2">Video lessons · {task.topic.name}</div>
              <div className="space-y-1.5">
                {task.topic.videos.map((video) => (
                  <a
                    key={video.url}
                    href={video.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center justify-between gap-3 rounded-xl bg-white px-3.5 py-2.5 text-[13px] ring-1 ring-sand-200 transition hover:ring-sand-400"
                  >
                    <span className="flex min-w-0 items-start gap-2.5">
                      <CirclePlay className="mt-0.5 size-4 shrink-0 text-brick" />
                      <span className="min-w-0">
                        <span className="block truncate font-medium text-ink-900">{video.title}</span>
                        <span className="text-[11.5px] text-ink-500">{video.channel} · YouTube</span>
                      </span>
                    </span>
                    <ExternalLink className="size-4 shrink-0 text-ink-400" />
                  </a>
                ))}
              </div>
            </div>
          )}

          {task.links.length > 0 && (
            <div>
              <div className="label-caps mb-2">Resources & problems (free)</div>
              <div className="space-y-1.5">
                {task.links.map((link) => (
                  <a
                    key={link.url}
                    href={link.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center justify-between gap-3 rounded-xl bg-white px-3.5 py-2.5 text-[13px] ring-1 ring-sand-200 transition hover:ring-sand-400"
                  >
                    <span className="min-w-0">
                      <span className="block truncate font-medium text-ink-900">{link.title}</span>
                      <span className="text-[11.5px] text-ink-500">{[link.site, link.difficulty].filter(Boolean).join(" · ")}</span>
                    </span>
                    <ExternalLink className="size-4 shrink-0 text-ink-400" />
                  </a>
                ))}
              </div>
            </div>
          )}

          <div className="space-y-3">
            <Field label="Your notes">
              <textarea rows={4} className={inputClass} value={notes} maxLength={4000} placeholder="Approach, mistakes, key insight…" onChange={(e) => setNotes(e.target.value)} />
            </Field>
            {done && (
              <Field label="Actual minutes spent">
                <input type="number" min={1} max={600} className={inputClass} value={actual} onChange={(e) => setActual(Number(e.target.value) || 1)} />
              </Field>
            )}
            {pending && !optional && !task.is_custom && (
              <div className="grid grid-cols-2 gap-3">
                <Field label="Estimate (min)">
                  <select className={inputClass} value={task.estimated_minutes} onChange={(e) => update.mutate({ id: task.id, estimated_minutes: Number(e.target.value) })}>
                    {Array.from(new Set([15, 30, 45, 60, 75, 90, 120, 150, 180, task.estimated_minutes]))
                      .sort((a, b) => a - b)
                      .map((m) => (
                        <option key={m} value={m}>
                          {fmtMinutes(m)}
                        </option>
                      ))}
                  </select>
                </Field>
                <Field label="Priority">
                  <select className={inputClass} value={task.priority} onChange={(e) => update.mutate({ id: task.id, priority: Number(e.target.value) as Task["priority"] })}>
                    <option value={1}>Critical</option>
                    <option value={2}>High</option>
                    <option value={3}>Medium</option>
                    <option value={4}>Low / optional</option>
                  </select>
                </Field>
              </div>
            )}
            <Button
              size="sm"
              icon={<Save className="size-3.5" />}
              loading={update.isPending}
              disabled={notes === task.notes && (!done || actual === task.actual_minutes)}
              onClick={() =>
                update.mutate(
                  { id: task.id, notes, ...(done ? { actual_minutes: actual } : {}) },
                  { onSuccess: () => toast.success("Saved") },
                )
              }
            >
              Save changes
            </Button>
          </div>

          {task.events.length > 0 && (
            <div>
              <div className="label-caps mb-3 flex items-center gap-1.5">
                <History className="size-3.5" /> History
              </div>
              <ol className="relative space-y-3 border-l border-sand-200 pl-4">
                {task.events.map((event) => (
                  <li key={event.id} className="relative">
                    <span className="absolute top-1.5 -left-[21px] size-2.5 rounded-full bg-white ring-2 ring-sand-300" />
                    <div className="flex flex-wrap items-center gap-2 text-[12.5px]">
                      <Badge tone={EVENT_TONE[event.type] ?? "neutral"}>{event.type_label}</Badge>
                      {event.from_date && event.to_date && (
                        <span className="text-ink-600">
                          {fmtDate(event.from_date, "MMM d")} → {fmtDate(event.to_date, "MMM d")}
                        </span>
                      )}
                      <span className="text-ink-400">{fmtDateTime(event.created_at)}</span>
                    </div>
                    {event.note && <p className="mt-0.5 text-[12px] text-ink-500">{event.note}</p>}
                  </li>
                ))}
              </ol>
            </div>
          )}

          {(task.is_custom || task.is_revision) && (
            <Button
              variant="ghost"
              className="!text-brick"
              icon={<Trash2 className="size-4" />}
              loading={remove.isPending}
              onClick={() =>
                remove.mutate(task.id, {
                  onSuccess: () => {
                    toast.success("Task deleted");
                    onClose();
                  },
                })
              }
            >
              Delete task
            </Button>
          )}
          <p className="flex items-center gap-1.5 text-[11.5px] text-ink-400">
            <Clock className="size-3" /> Times are planning estimates. <Sparkles className="size-3" /> Free resources only.
          </p>
        </div>
      )}
    </Sheet>
  );
}
