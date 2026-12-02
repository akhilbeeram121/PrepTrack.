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
  Pin,
  RotateCcw,
  SkipForward,
  Undo2,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router";

import { fmtMinutes, relativeDay, shiftDay } from "../lib/format";
import { useTaskAction } from "../lib/queries";
import type { Task, VideoLink } from "../lib/types";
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

/** Two or three hand-picked YouTube lessons for a topic (opens in a new tab). */
export function VideoLinks({ videos, topic }: { videos: VideoLink[]; topic: string }) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const close = (event: MouseEvent) => {
      if (ref.current && !ref.current.contains(event.target as Node)) setOpen(false);
    };
    const escape = (event: KeyboardEvent) => event.key === "Escape" && setOpen(false);
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("mousedown", close);
      document.removeEventListener("keydown", escape);
    };
  }, [open]);
  if (!videos.length) return null;
  return (
    <div className="relative" ref={ref}>
      <button
        type="button"
        aria-expanded={open}
        aria-label={`Video lessons: ${topic}`}
        title={`Video lessons: ${topic}`}
        onClick={(event) => {
          event.stopPropagation();
          setOpen((value) => !value);
        }}
        className="inline-flex cursor-pointer items-center gap-1 rounded-md bg-brick-soft/70 px-1.5 py-0.5 text-[11px] font-semibold text-brick ring-1 ring-brick/15 ring-inset transition hover:bg-brick-soft"
      >
        <CirclePlay className="size-3" /> {videos.length} videos
      </button>
      {open && (
        <ul className="absolute left-0 z-40 mt-1.5 w-72 max-w-[calc(100vw-2rem)] rounded-2xl bg-white p-1.5 shadow-[var(--shadow-lift)] ring-1 ring-sand-200">
          {videos.map((video) => (
            <li key={video.url}>
              <a
                href={video.url}
                target="_blank"
                rel="noopener noreferrer"
                onClick={(event) => {
                  event.stopPropagation();
                  setOpen(false);
                }}
                className="flex items-start gap-2.5 rounded-xl px-3 py-2 text-[12.5px] transition hover:bg-sand-100"
              >
                <CirclePlay className="mt-0.5 size-4 shrink-0 text-brick" />
                <span className="min-w-0">
                  <span className="line-clamp-2 block font-medium text-ink-900">{video.title}</span>
                  <span className="text-[11px] text-ink-500">{video.channel} · YouTube</span>
                </span>
              </a>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export function PriorityBadge({ priority }: { priority: number }) {
  if (priority === 1) return <Badge tone="accent">Critical</Badge>;
  if (priority === 2) return <Badge tone="neutral">High</Badge>;
  if (priority === 4) return <Badge tone="neutral" className="!text-ink-500">Optional</Badge>;
  return null;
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

  const optionalItems = [
    { label: "Details & notes", icon: <Info className="size-4" />, onSelect: () => actions.openTask(task.id) },
    done
      ? { label: "Mark as not done", icon: <Undo2 className="size-4" />, onSelect: () => mutate.mutate({ task, action: "reopen" }) }
      : { label: "Mark as done", icon: <CheckCircle2 className="size-4" />, onSelect: () => mutate.mutate({ task, action: "complete" }) },
  ];
  const menuItems = optional ? optionalItems : [
    { label: "Details & notes", icon: <Info className="size-4" />, onSelect: () => actions.openTask(task.id) },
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
      layout="position"
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      className={clsx(
        "group relative flex items-start gap-3 rounded-2xl border border-transparent transition-colors",
        compact ? "px-2 py-2.5" : "px-3 py-3",
        "hover:border-sand-200 hover:bg-sand-50/80",
      )}
      data-testid="task-item"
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
          {!compact && task.topic && <span className="max-w-[220px] truncate text-[11.5px] text-ink-500">{task.topic.name}</span>}
          {task.topic?.gfg_url && <GfgLink url={task.topic.gfg_url} topic={task.topic.name} />}
          {task.topic?.videos && task.topic.videos.length > 0 && <VideoLinks videos={task.topic.videos} topic={task.topic.name} />}
          {optional && <Badge tone="slate">Optional · not counted</Badge>}
          {task.status === "pending" && !optional && <PriorityBadge priority={task.priority} />}
          {task.missed_count > 0 && task.status !== "completed" && <Badge tone="brick">Missed {task.missed_count}×</Badge>}
          {task.pinned && task.status === "pending" && (
            <Badge tone="slate">
              <Pin className="size-3" /> Pulled in
            </Badge>
          )}
          {task.is_revision && <Badge tone="plum">Revision</Badge>}
          {skipped && <Badge>Skipped</Badge>}
          {task.links.length > 0 && !compact && (
            <span className="inline-flex items-center gap-1 text-[11.5px] text-ink-500">
              <Link2 className="size-3" />
              {task.links.length}
            </span>
          )}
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
