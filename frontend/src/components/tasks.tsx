import clsx from "clsx";
import { AnimatePresence, motion } from "framer-motion";
import {
  ArrowRight,
  BookOpen,
  CalendarClock,
  CalendarPlus,
  CheckCircle2,
  CirclePlay,
  ClipboardCheck,
  Clock,
  Ellipsis,
  Info,
  Link2,
  Paperclip,
  Pin,
  RotateCcw,
  SkipForward,
  Undo2,
} from "lucide-react";
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { Link } from "react-router";

import { fmtMinutes, relativeDay, shiftDay } from "../lib/format";
import { useTaskAction } from "../lib/queries";
import type { Task } from "../lib/types";
import { Menu } from "./overlay";
import { useTaskActions } from "./TaskActions";
import { TrackChip, WEEKLY_COLOR } from "./TrackIcon";
import { Badge, Button } from "./ui";

export function Checkbox({
  checked,
  onChange,
  color = "var(--color-ink-900)",
  disabled,
  label,
}: {
  checked: boolean;
  onChange: (value: boolean) => void;
  color?: string;
  disabled?: boolean;
  label: string;
}) {
  return (
    <button
      type="button"
      role="checkbox"
      aria-checked={checked}
      aria-label={label}
      disabled={disabled}
      onClick={(event) => {
        event.stopPropagation();
        onChange(!checked);
      }}
      className={clsx(
        "relative grid size-[22px] shrink-0 cursor-pointer place-items-center rounded-full border-[1.5px] transition-colors duration-200 disabled:cursor-not-allowed disabled:opacity-40",
        !checked && "hover:border-ink-600",
      )}
      style={{ borderColor: checked ? color : "var(--color-sand-400)", background: checked ? color : "var(--color-white)" }}
    >
      <AnimatePresence>
        {checked && (
          <>
            <motion.span
              className="absolute inset-0 rounded-full"
              style={{ background: color }}
              initial={{ scale: 1, opacity: 0.45 }}
              animate={{ scale: 2.1, opacity: 0 }}
              transition={{ duration: 0.55, ease: "easeOut" }}
            />
            <motion.svg viewBox="0 0 24 24" className="relative size-3.5" initial={{ scale: 0.6 }} animate={{ scale: 1 }} exit={{ scale: 0.6, opacity: 0 }}>
              <motion.path
                d="M5 12.5l4.5 4.5L19 7.5"
                fill="none"
                stroke="white"
                strokeWidth={3.2}
                strokeLinecap="round"
                strokeLinejoin="round"
                initial={{ pathLength: 0 }}
                animate={{ pathLength: 1 }}
                transition={{ duration: 0.3, ease: "easeOut" }}
              />
            </motion.svg>
          </>
        )}
      </AnimatePresence>
    </button>
  );
}

/** Direct GeeksforGeeks reading for a roadmap topic. */
export function GfgLink({ url, topic, label = "GFG" }: { url: string; topic: string; label?: string }) {
  return (
    <a
      href={url}
      target="_blank"
      rel="noopener noreferrer"
      onClick={(event) => event.stopPropagation()}
      aria-label={`GeeksforGeeks reading: ${topic}`}
      title={`GeeksforGeeks reading: ${topic}`}
      className="inline-flex items-center gap-1 rounded-md bg-sage-soft/70 px-1.5 py-0.5 text-[11px] font-semibold text-sage ring-1 ring-sage/15 ring-inset transition hover:bg-sage-soft"
    >
      <BookOpen className="size-3" /> {label}
    </a>
  );
}

export function PriorityBadge({ priority }: { priority: number }) {
  if (priority === 1) return <Badge tone="accent">Critical</Badge>;
  if (priority === 2) return <Badge tone="neutral">High</Badge>;
  if (priority === 4) return <Badge tone="neutral" className="!text-ink-500">Optional</Badge>;
  return null;
}

/** Red / yellow / green: how critical a task is (its priority), at a glance. */
const CRITICALITY: Record<number, { color: string; label: string }> = {
  1: { color: "var(--color-brick)", label: "Critical priority" },
  2: { color: "var(--color-amber)", label: "High priority" },
  3: { color: "var(--color-sage)", label: "Normal priority" },
};

export function CriticalityDot({ priority, className }: { priority: number; className?: string }) {
  const level = CRITICALITY[priority];
  if (!level) return null;
  return (
    <span
      role="img"
      aria-label={level.label}
      title={level.label}
      data-testid="criticality"
      className={clsx("inline-block size-2 shrink-0 rounded-full", className)}
      style={{ background: level.color }}
    />
  );
}

const linkRow =
  "flex items-start gap-2.5 rounded-xl px-2.5 py-1.5 text-[12.5px] transition hover:bg-sand-100";

/** Everything attached to a task that isn't needed at first glance: GFG reading, video lessons
 * and practice links. Floats over the list while the pointer rests on the task. */
function TaskResources({ task, above, ref }: { task: Task; above: boolean; ref: React.Ref<HTMLDivElement> }) {
  const topic = task.topic;
  const videos = topic?.videos ?? [];
  const level = CRITICALITY[task.priority];
  return (
    <div
      ref={ref}
      role="group"
      aria-label={`Resources for ${task.title}`}
      data-testid="task-resources"
      className={clsx(
        "absolute left-10 z-40 max-h-[min(60vh,440px)] w-[300px] max-w-[calc(100vw-2.5rem)] overflow-y-auto rounded-2xl bg-white p-2 shadow-[var(--shadow-lift)] ring-1 ring-sand-200 scrollbar-thin",
        above ? "bottom-full mb-1.5" : "top-full mt-1.5",
      )}
      onClick={(event) => event.stopPropagation()}
    >
      <div className="flex items-start justify-between gap-2 px-2.5 pt-1 pb-1.5">
        <p className="min-w-0 text-[12.5px] leading-snug font-semibold text-ink-900">{topic?.name ?? task.kind_label}</p>
        {level && !task.optional && (
          <span className="flex shrink-0 items-center gap-1.5 text-[11px] font-medium text-ink-600">
            <CriticalityDot priority={task.priority} /> {level.label}
          </span>
        )}
      </div>
      {topic?.gfg_url && (
        <a href={topic.gfg_url} target="_blank" rel="noopener noreferrer" aria-label={`GeeksforGeeks reading: ${topic.name}`} className={linkRow}>
          <BookOpen className="mt-0.5 size-4 shrink-0 text-sage" />
          <span className="min-w-0">
            <span className="block font-medium text-ink-900">GeeksforGeeks reading</span>
            <span className="text-[11px] text-ink-500">Topic article · GFG</span>
          </span>
        </a>
      )}
      {videos.map((video) => (
        <a key={video.url} href={video.url} target="_blank" rel="noopener noreferrer" className={linkRow}>
          <CirclePlay className="mt-0.5 size-4 shrink-0 text-brick" />
          <span className="min-w-0">
            <span className="line-clamp-2 block font-medium text-ink-900">{video.title}</span>
            <span className="text-[11px] text-ink-500">{video.channel} · YouTube</span>
          </span>
        </a>
      ))}
      {task.links.map((link) => (
        <a key={link.url} href={link.url} target="_blank" rel="noopener noreferrer" className={linkRow}>
          <Link2 className="mt-0.5 size-4 shrink-0 text-slate" />
          <span className="min-w-0">
            <span className="line-clamp-2 block font-medium text-ink-900">{link.title}</span>
            <span className="text-[11px] text-ink-500">{[link.site, link.difficulty].filter(Boolean).join(" · ")}</span>
          </span>
        </a>
      ))}
    </div>
  );
}

/** Opens the resources card after the pointer rests on a task for a moment (mouse only), or on a
 * tap of the small resources chip; closes on leave, Escape, or a click anywhere else. */
function useResourcesPeek(enabled: boolean) {
  const [open, setOpen] = useState(false);
  const [above, setAbove] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);
  const cardRef = useRef<HTMLDivElement>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);
  const cancel = () => clearTimeout(timer.current);
  const later = (next: boolean, delay: number) => {
    cancel();
    timer.current = setTimeout(() => setOpen(next), delay);
  };
  useEffect(() => cancel, []);
  useEffect(() => {
    if (!open) return;
    const away = (event: PointerEvent) => {
      if (rootRef.current && !rootRef.current.contains(event.target as Node)) setOpen(false);
    };
    const escape = (event: KeyboardEvent) => event.key === "Escape" && setOpen(false);
    document.addEventListener("pointerdown", away);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("pointerdown", away);
      document.removeEventListener("keydown", escape);
    };
  }, [open]);
  // Flip the card above the task when it would run off the bottom of the screen.
  useLayoutEffect(() => {
    if (!open || !rootRef.current || !cardRef.current) return;
    const row = rootRef.current.getBoundingClientRect();
    const height = cardRef.current.offsetHeight + 8;
    setAbove(row.bottom + height > window.innerHeight && row.top - height > 0);
  }, [open]);
  const hover = enabled
    ? {
        onPointerEnter: (event: React.PointerEvent) => event.pointerType === "mouse" && later(true, 260),
        onPointerLeave: (event: React.PointerEvent) => event.pointerType === "mouse" && later(false, 140),
      }
    : {};
  return { open: open && enabled, above, rootRef, cardRef, hover, toggle: () => (cancel(), setOpen((value) => !value)), close: () => (cancel(), setOpen(false)) };
}

export type TaskVariant = "today" | "future" | "past" | "list";

export function TaskItem({
  task,
  today,
  variant = "today",
  showDate = false,
  compact = false,
}: {
  task: Task;
  today: string;
  variant?: TaskVariant;
  showDate?: boolean;
  compact?: boolean;
}) {
  const actions = useTaskActions();
  const mutate = useTaskAction();
  const done = task.status === "completed";
  const skipped = task.status === "skipped";
  const color = task.track?.color ?? WEEKLY_COLOR;
  // Optional lessons (the other stack) can be ticked off on any day and never move.
  const optional = task.optional;
  const checkable = variant === "today" || done || optional;
  const isFutureTask = !optional && !!task.scheduled_date && task.scheduled_date > today && task.status === "pending";
  const resources = (task.topic?.gfg_url ? 1 : 0) + (task.topic?.videos?.length ?? 0) + task.links.length;
  const peek = useResourcesPeek(resources > 0);

  const optionalItems = [
    { label: "Details & notes", icon: <Info className="size-4" />, onSelect: () => actions.openTask(task.id) },
    done
      ? { label: "Mark as not done", icon: <Undo2 className="size-4" />, onSelect: () => mutate.mutate({ task, action: "reopen" }) }
      : { label: "Mark as done", icon: <CheckCircle2 className="size-4" />, onSelect: () => mutate.mutate({ task, action: "complete" }) },
  ];
  const menuItems = optional ? optionalItems : [
    { label: task.is_custom ? "Edit task & notes" : "Details & notes", icon: <Info className="size-4" />, onSelect: () => actions.openTask(task.id) },
    ...(task.status === "pending"
      ? [
          ...(task.scheduled_date !== today ? [{ label: "Do it today", icon: <ArrowRight className="size-4" />, onSelect: () => actions.doToday(task) }] : []),
          { label: "Move to tomorrow", icon: <CalendarClock className="size-4" />, onSelect: () => actions.move(task, shiftDay(today, 1)) },
          { label: "Pick a date…", icon: <CalendarPlus className="size-4" />, onSelect: () => actions.pickDate(task) },
          { label: "Skip this task", icon: <SkipForward className="size-4" />, onSelect: () => mutate.mutate({ task, action: "skip" }), tone: "danger" as const },
        ]
      : []),
    ...(done ? [{ label: "Mark as not done", icon: <Undo2 className="size-4" />, onSelect: () => mutate.mutate({ task, action: "reopen" }) }] : []),
    ...(skipped ? [{ label: "Restore task", icon: <RotateCcw className="size-4" />, onSelect: () => mutate.mutate({ task, action: "unskip" }) }] : []),
  ];

  return (
    <motion.div
      ref={peek.rootRef}
      layout="position"
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      className={clsx(
        "group relative flex items-start gap-3 rounded-2xl border border-transparent transition-colors",
        compact ? "px-2 py-2.5" : "px-3 py-3",
        "hover:border-sand-200 hover:bg-sand-50/80",
      )}
      data-testid="task-item"
      onClick={peek.close}
      {...peek.hover}
    >
      <div className="pt-0.5">
        {checkable ? (
          <Checkbox
            checked={done}
            color={color}
            label={done ? `Mark ${optional ? "optional lesson " : ""}"${task.title}" as not done` : `Complete ${optional ? "optional lesson " : ""}"${task.title}"`}
            onChange={(value) => mutate.mutate({ task, action: value ? "complete" : "reopen" })}
          />
        ) : (
          <span
            className="block size-[22px] rounded-full border-[1.5px] border-dashed"
            style={{ borderColor: `${color}66` }}
            title={skipped ? "Skipped" : "Scheduled for another day"}
          />
        )}
      </div>
      <div className="min-w-0 flex-1">
        <div className="flex items-start gap-2">
          <button type="button" onClick={() => actions.openTask(task.id)} className="min-w-0 flex-1 cursor-pointer text-left">
            <span
              className={clsx(
                "block text-[14px] leading-snug font-medium transition-colors",
                done ? "text-ink-400 line-through decoration-sand-400" : skipped ? "text-ink-400" : "text-ink-900",
              )}
            >
              {task.title}
            </span>
          </button>
          <span className="mt-0.5 flex shrink-0 items-center gap-1 text-[12px] text-ink-500 tabular">
            <Clock className="size-3.5" />
            {fmtMinutes(done && task.actual_minutes ? task.actual_minutes : task.estimated_minutes, true)}
          </span>
          <Menu
            trigger={
              <button
                aria-label={`More actions for ${task.title}`}
                className="-mt-1 -mr-1 grid size-8 cursor-pointer place-items-center rounded-lg text-ink-500 opacity-70 transition hover:bg-white hover:text-ink-900 group-hover:opacity-100"
              >
                <Ellipsis className="size-4" />
              </button>
            }
            items={menuItems}
          />
        </div>
        <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
          <TrackChip track={task.track} size="sm" />
          {task.status === "pending" && !optional && <CriticalityDot priority={task.priority} />}
          {!compact && task.topic && <span className="max-w-[220px] truncate text-[11.5px] text-ink-500">{task.topic.name}</span>}
          {resources > 0 && (
            <button
              type="button"
              aria-expanded={peek.open}
              aria-label={`Resources for ${task.title}`}
              title="Reading, videos and practice links"
              onClick={(event) => {
                event.stopPropagation();
                peek.toggle();
              }}
              className="inline-flex cursor-pointer items-center gap-1 rounded-md bg-sand-100 px-1.5 py-0.5 text-[11px] font-medium text-ink-600 ring-1 ring-sand-200 ring-inset transition hover:bg-sand-200/70 hover:text-ink-900"
            >
              <Paperclip className="size-3" /> {resources}
            </button>
          )}
          {optional && <Badge tone="slate">Optional · not counted</Badge>}
          {task.missed_count > 0 && task.status !== "completed" && <Badge tone="brick">Missed {task.missed_count}×</Badge>}
          {task.pinned && task.status === "pending" && (
            <Badge tone="slate">
              <Pin className="size-3" /> Pulled in
            </Badge>
          )}
          {task.is_revision && <Badge tone="plum">Revision</Badge>}
          {skipped && <Badge>Skipped</Badge>}
          {showDate && task.status === "pending" && !optional && (
            <span className="text-[11.5px] font-medium text-ink-600">· {relativeDay(task.scheduled_date, today)}</span>
          )}
          {(task.kind === "assessment" && task.assessment_week && task.status === "pending") ||
          (!optional && (variant === "future" || (variant === "list" && isFutureTask)) && task.status === "pending") ? (
            <span className="ml-auto flex items-center gap-1.5 pl-1">
              {task.kind === "assessment" && task.assessment_week && task.status === "pending" && (
                <Link
                  to={`/assessments/${task.assessment_week}`}
                  className="inline-flex items-center gap-1 rounded-lg bg-ink-900 px-2.5 py-1 text-[11.5px] font-medium text-sand-50 hover:bg-ink-800"
                >
                  <ClipboardCheck className="size-3.5" /> Take quiz
                </Link>
              )}
              {!optional && (variant === "future" || (variant === "list" && isFutureTask)) && task.status === "pending" && (
                <Button size="sm" variant="secondary" onClick={() => actions.doToday(task)} className="!h-7 !px-2.5 !text-[11.5px]">
                  Do today
                </Button>
              )}
            </span>
          ) : null}
        </div>
      </div>
      {peek.open && <TaskResources task={task} above={peek.above} ref={peek.cardRef} />}
    </motion.div>
  );
}

export function BudgetMeter({
  capacity,
  used,
  scheduled,
  defaultLimit,
  className,
}: {
  capacity: number;
  used: number;
  scheduled: number;
  defaultLimit: number;
  className?: string;
}) {
  const total = Math.max(capacity, used + scheduled, 1);
  const free = Math.max(capacity - used - scheduled, 0);
  const usedPct = (used / total) * 100;
  const schedPct = (scheduled / total) * 100;
  const limitPct = (defaultLimit / total) * 100;
  return (
    <div className={className}>
      <div className="relative h-3 w-full overflow-hidden rounded-full bg-sand-100 ring-1 ring-sand-200/70">
        <motion.div
          className="absolute inset-y-0 left-0 rounded-full bg-ink-900"
          initial={{ width: 0 }}
          animate={{ width: `${usedPct}%` }}
          transition={{ duration: 0.8, ease: [0.22, 1, 0.36, 1] }}
        />
        <motion.div
          className="absolute inset-y-0 bg-[repeating-linear-gradient(135deg,var(--color-accent)_0_6px,#d17e55_6px_12px)] opacity-80"
          initial={{ width: 0, left: 0 }}
          animate={{ width: `${schedPct}%`, left: `${usedPct}%` }}
          transition={{ duration: 0.8, ease: [0.22, 1, 0.36, 1] }}
        />
        {capacity > defaultLimit && (
          <span className="absolute inset-y-0 w-[2px] bg-white" style={{ left: `${limitPct}%` }} title={`Your ${defaultLimit} min daily limit`} />
        )}
      </div>
      <div className="mt-2.5 flex flex-wrap items-center gap-x-4 gap-y-1 text-[12px] text-ink-500">
        <span className="flex items-center gap-1.5">
          <span className="size-2 rounded-full bg-ink-900" /> Done {fmtMinutes(used)}
        </span>
        <span className="flex items-center gap-1.5">
          <span className="size-2 rounded-full bg-accent" /> Planned {fmtMinutes(scheduled)}
        </span>
        <span className="flex items-center gap-1.5">
          <span className="size-2 rounded-full bg-sand-300" /> Free {fmtMinutes(free)}
        </span>
        {capacity > defaultLimit && <span className="font-medium text-accent-strong">Extended +{capacity - defaultLimit} min</span>}
      </div>
    </div>
  );
}
