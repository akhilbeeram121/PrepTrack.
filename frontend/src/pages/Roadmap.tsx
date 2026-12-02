import clsx from "clsx";
import { motion } from "framer-motion";
import { ArrowRight, BookMarked, BookOpen, Check, CirclePlay, ExternalLink, Locate, Map as MapIcon, Target } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";

import { Sheet } from "../components/overlay";
import { TaskItem } from "../components/tasks";
import { TrackChip, TrackIcon } from "../components/TrackIcon";
import { Badge, Button, Card, ErrorState, FadeIn, PageHeader, PageSkeleton, ProgressBar, ProgressRing } from "../components/ui";
import { fmtDate, fmtHours, plural } from "../lib/format";
import { useRoadmap, useTopic } from "../lib/queries";
import type { RoadmapMonth, RoadmapWeek, Stack, TopicProgress, Track, TrackSlug } from "../lib/types";

const STACK_LABEL: Record<Stack, string> = { python: "Python & Django", java: "Java & Spring Boot" };

type Filter = TrackSlug | "all";

const WEEK_STATUS = {
  done: { label: "Done", tone: "sage" as const },
  current: { label: "This week", tone: "accent" as const },
  behind: { label: "Catching up", tone: "amber" as const },
  upcoming: { label: "Upcoming", tone: "neutral" as const },
};

function StatusDot({ status }: { status: RoadmapWeek["status"] }) {
  if (status === "done")
    return (
      <span className="grid size-6 place-items-center rounded-full bg-sage text-[#fff] ring-4 ring-canvas">
        <Check className="size-3.5" strokeWidth={3} />
      </span>
    );
  if (status === "current")
    return (
      <span className="relative grid size-6 place-items-center rounded-full bg-accent ring-4 ring-canvas">
        <span className="absolute inset-0 animate-ping rounded-full bg-accent/40" />
        <span className="size-2 rounded-full bg-white" />
      </span>
    );
  if (status === "behind") return <span className="grid size-6 place-items-center rounded-full bg-amber-soft ring-4 ring-canvas"><span className="size-2.5 rounded-full bg-amber" /></span>;
  return <span className="block size-6 rounded-full border-2 border-sand-300 bg-white ring-4 ring-canvas" />;
}

function TopicPill({ topic, onOpen }: { topic: TopicProgress; onOpen: () => void }) {
  return (
    <button
      onClick={onOpen}
      className={clsx(
        "group flex w-full cursor-pointer flex-col gap-2 rounded-2xl p-3.5 text-left ring-1 transition hover:-translate-y-0.5 hover:shadow-[var(--shadow-soft)]",
        topic.optional ? "border border-dashed border-sand-400 bg-sand-50/70 ring-transparent" : "bg-white ring-sand-200 hover:ring-sand-300",
      )}
    >
      <span className="flex items-start justify-between gap-2">
        <span className="flex min-w-0 items-center gap-2">
          <span className="grid size-7 shrink-0 place-items-center rounded-lg" style={{ background: `${topic.track.color}18`, color: topic.track.color }}>
            <TrackIcon track={topic.track} className="size-3.5" />
          </span>
          <span className="truncate text-[13.5px] font-semibold text-ink-900">{topic.name}</span>
        </span>
        <span className="shrink-0 text-[12px] font-semibold text-ink-700 tabular">{Math.round(topic.percent)}%</span>
      </span>
      <ProgressBar value={topic.percent} color={topic.track.color} height={5} />
      <span className="flex flex-wrap items-center gap-1.5 text-[11.5px] text-ink-500">
        {plural(topic.total_tasks, topic.optional ? "lesson" : "task")} · {fmtHours(topic.total_minutes)}
        {topic.optional && <Badge>Optional · not counted</Badge>}
        {topic.quiz_accuracy !== null && <Badge tone={topic.quiz_accuracy < 60 ? "brick" : topic.quiz_accuracy < 80 ? "amber" : "sage"}>Quiz {topic.quiz_accuracy}%</Badge>}
        {topic.open_missed > 0 && <Badge tone="brick">{topic.open_missed} missed</Badge>}
      </span>
    </button>
  );
}

function TopicSheet({ id, onClose, stack }: { id: number | null; onClose: () => void; stack: Stack }) {
  const { data: topic, isLoading } = useTopic(id);
  const links = topic ? [...topic.resources, ...topic.practice_links].filter((link, i, all) => all.findIndex((l) => l.url === link.url) === i) : [];
  return (
    <Sheet open={id !== null} onClose={onClose} title="Topic" width={540}>
      {isLoading || !topic ? (
        <div className="space-y-3">
          <div className="skeleton h-8 w-2/3 rounded-xl" />
          <div className="skeleton h-40 rounded-xl" />
        </div>
      ) : (
        <div className="space-y-6">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <TrackChip track={topic.track} />
              {topic.optional && <Badge>Optional · not counted in your progress</Badge>}
            </div>
            <h2 className="mt-3 font-display text-[26px] leading-tight font-medium tracking-tight">{topic.name}</h2>
            <p className="mt-1.5 text-[13.5px] leading-relaxed text-ink-600">{topic.summary}</p>
            <div className="mt-4 flex items-center gap-4 rounded-2xl bg-white p-4 ring-1 ring-sand-200">
              <ProgressRing value={topic.percent} size={70} stroke={7} color={topic.track.color}>
                <span className="text-[14px] font-semibold tabular">{Math.round(topic.percent)}%</span>
              </ProgressRing>
              <div className="text-[12.5px] text-ink-600">
                <p>
                  Week {topic.week} · Month {topic.month} · {fmtHours(topic.total_minutes)} {topic.optional ? "of optional lessons" : "planned"}
                </p>
                <p className="mt-1">
                  {topic.optional
                    ? `Recommended alongside your ${STACK_LABEL[stack]} track. Ticking these never changes your schedule.`
                    : `${topic.question_count} quiz questions in the bank${topic.quiz_accuracy !== null ? ` · your accuracy ${topic.quiz_accuracy}%` : ""}`}
                </p>
                {topic.optional && (
                  <p className="mt-1">
                    {topic.question_count} optional quiz questions{topic.quiz_accuracy !== null ? ` · your accuracy ${topic.quiz_accuracy}%` : ""}
                  </p>
                )}
              </div>
            </div>
            <Link
              to={`/questions?view=topic&topic=${encodeURIComponent(topic.slug)}`}
              onClick={onClose}
              className="mt-3 flex items-center justify-between gap-3 rounded-2xl bg-ink-900 px-4 py-3 text-[13px] font-medium text-sand-50 transition hover:bg-ink-800"
            >
              <span className="flex items-center gap-2">
                <BookMarked className="size-4 text-accent-soft" /> Previously asked FAANG questions on this topic
              </span>
              <ArrowRight className="size-4" />
            </Link>
          </div>
          <div>
            <div className="label-caps mb-2">{topic.optional ? "Optional lessons" : "Tasks"}</div>
            <div className="-mx-2 space-y-0.5">
              {topic.tasks.map((task) => (
                <TaskItem key={task.id} task={task} today={topic.today} variant={task.optional || task.scheduled_date === topic.today ? "today" : "list"} showDate compact />
              ))}
            </div>
          </div>
          {topic.videos.length > 0 && (
            <div>
              <div className="label-caps mb-2">Video lessons</div>
              <div className="space-y-1.5">
                {topic.videos.map((video) => (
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
          {links.length > 0 && (
            <div>
              <div className="label-caps mb-2">Free resources & practice</div>
              <div className="space-y-1.5">
                {links.map((link) => (
                  <a
                    key={link.url}
                    href={link.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center justify-between gap-3 rounded-xl bg-white px-3.5 py-2.5 text-[13px] ring-1 ring-sand-200 transition hover:ring-sand-400"
                  >
                    <span className="min-w-0">
                      <span className="block truncate font-medium text-ink-900">{link.title}</span>
                      {link.site && <span className="text-[11.5px] text-ink-500">{link.site}</span>}
                    </span>
                    <ExternalLink className="size-4 shrink-0 text-ink-400" />
                  </a>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </Sheet>
  );
}

function sum(topics: TopicProgress[]) {
  const total = topics.reduce((s, t) => s + t.total_minutes, 0);
  const done = topics.reduce((s, t) => s + t.completed_minutes, 0);
  return { total, done, percent: total ? Math.round((100 * done) / total) : 0 };
}

export default function Roadmap() {
  const { data, isLoading, error, refetch } = useRoadmap();
  const [filter, setFilter] = useState<Filter>("all");
  const [topicId, setTopicId] = useState<number | null>(null);

  if (isLoading) return <PageSkeleton />;
  if (error || !data) return <ErrorState error={error} onRetry={() => refetch()} />;

  const jump = (id: string) => document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" });
  const tracks: Track[] = [...data.tracks, ...data.optional_tracks];
  const selected = tracks.find((t) => t.slug === filter) ?? null;
  const optionalFilter = data.optional_tracks.some((t) => t.slug === filter);
  const topicsFor = (week: RoadmapWeek) =>
    filter === "all" ? week.topics : optionalFilter ? week.optional_topics : week.topics.filter((t) => t.track.slug === filter);
  const months = data.months
    .map((month) => ({ ...month, visible: month.weeks.filter((w) => filter === "all" || topicsFor(w).length > 0) }))
    .filter((month) => month.visible.length > 0);
  const visibleWeeks = months.flatMap((m) => m.visible.map((w) => w.week));
  const filtered = sum(months.flatMap((m) => m.visible.flatMap(topicsFor)));
  const target = visibleWeeks.find((w) => w >= data.plan.current_week) ?? visibleWeeks[visibleWeeks.length - 1];
  const monthPercent = (month: RoadmapMonth & { visible: RoadmapWeek[] }) => (filter === "all" ? month.percent : sum(month.visible.flatMap(topicsFor)).percent);
  const shownMonths = new Map(months.map((m) => [m.month, m]));

  return (
    <div>
      <PageHeader
        eyebrow={
          <>
            <MapIcon className="size-3.5" /> Six-month roadmap
          </>
        }
        title="From fundamentals to offer-ready"
        subtitle={`26 weeks of pattern-wise DSA, CS fundamentals, ${STACK_LABEL[data.plan.stack]}, LLD/HLD, AI agents and interview prep, with ${STACK_LABEL[data.plan.optional_stack]} as an optional extra · ${fmtDate(data.plan.start_date, "MMM d")} → ${fmtDate(data.plan.deadline, "MMM d, yyyy")}`}
        actions={
          target !== undefined && (
            <Button variant="primary" icon={<Locate className="size-4" />} onClick={() => jump(`week-${target}`)}>
              {target === data.plan.current_week ? "Jump to this week" : `Jump to week ${target}`}
            </Button>
          )
        }
      />

      <FadeIn>
        <div className="mb-6 grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-6">
          {data.months.map((month) => {
            const shown = shownMonths.get(month.month);
            return (
              <button
                key={month.month}
                disabled={!shown}
                onClick={() => jump(`month-${month.month}`)}
                className={clsx(
                  "cursor-pointer rounded-2xl p-4 text-left ring-1 transition hover:-translate-y-0.5 hover:shadow-[var(--shadow-soft)] disabled:cursor-default disabled:opacity-45 disabled:hover:translate-y-0 disabled:hover:shadow-none",
                  month.is_current ? "bg-ink-900 text-sand-50 ring-ink-900" : "bg-white ring-sand-200",
                )}
              >
                <div className={clsx("label-caps", month.is_current && "!text-sand-300")}>Month {month.month}</div>
                <div className="mt-1.5 line-clamp-2 min-h-[36px] text-[13.5px] leading-snug font-semibold">{month.title}</div>
                <div className="mt-3 flex items-center justify-between text-[11.5px]">
                  <span className={month.is_current ? "text-sand-300" : "text-ink-500"}>{shown ? fmtDate(month.start, "MMM d") : `No ${selected?.short_name ?? ""} topics`}</span>
                  <span className="font-semibold tabular">{shown ? monthPercent(shown) : 0}%</span>
                </div>
                <div className={clsx("mt-1.5 h-1.5 overflow-hidden rounded-full", month.is_current ? "bg-white/15" : "bg-sand-100")}>
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${shown ? monthPercent(shown) : 0}%` }}
                    transition={{ duration: 0.9 }}
                    className={clsx("h-full rounded-full", month.is_current ? "bg-accent" : "bg-ink-800")}
                  />
                </div>
              </button>
            );
          })}
        </div>
      </FadeIn>

      <div className="sticky top-[60px] z-10 -mx-4 mb-4 flex gap-2 overflow-x-auto bg-canvas/85 px-4 py-2.5 backdrop-blur-xl no-scrollbar lg:top-[68px] lg:mx-0 lg:rounded-2xl lg:px-0" role="group" aria-label="Filter by track">
        <button
          onClick={() => setFilter("all")}
          aria-pressed={filter === "all"}
          className={clsx("shrink-0 cursor-pointer rounded-xl px-3.5 py-1.5 text-[12.5px] font-medium ring-1 transition", filter === "all" ? "bg-ink-900 text-sand-50 ring-ink-900" : "bg-white text-ink-700 ring-sand-200")}
        >
          All tracks
        </button>
        {tracks.map((track) => {
          const optional = data.optional_tracks.includes(track);
          return (
            <button
              key={track.slug}
              onClick={() => setFilter(track.slug)}
              aria-pressed={filter === track.slug}
              className={clsx(
                "flex shrink-0 cursor-pointer items-center gap-1.5 rounded-xl px-3.5 py-1.5 text-[12.5px] font-medium ring-1 transition",
                filter === track.slug ? "text-[#fff]" : "bg-white text-ink-700 ring-sand-200",
                optional && filter !== track.slug && "border border-dashed border-sand-400 !ring-transparent",
              )}
              style={filter === track.slug ? { background: track.color, boxShadow: `0 0 0 1px ${track.color}` } : undefined}
            >
              <TrackIcon track={track} className="size-3.5" /> {track.short_name}
              {optional && <span className={clsx("text-[10.5px]", filter === track.slug ? "text-[#fff]/80" : "text-ink-500")}> optional</span>}
            </button>
          );
        })}
      </div>

      {selected && (
        <Card className="mb-6 flex flex-wrap items-center gap-4 p-4 sm:p-5">
          <span className="grid size-10 shrink-0 place-items-center rounded-xl" style={{ background: `${selected.color}18`, color: selected.color }}>
            <TrackIcon track={selected} className="size-5" />
          </span>
          <div className="min-w-0 flex-1">
            <p className="text-[14px] font-semibold text-ink-900">
              {selected.name}
              {optionalFilter && <span className="font-normal text-ink-500"> · optional, never counted in your progress</span>}
            </p>
            <p className="mt-0.5 text-[12.5px] text-ink-600">
              {plural(months.reduce((n, m) => n + m.visible.flatMap(topicsFor).length, 0), "topic")} across {plural(visibleWeeks.length, "week")} (weeks {visibleWeeks[0]}–{visibleWeeks[visibleWeeks.length - 1]}) · {fmtHours(filtered.total)} · {selected.description}
            </p>
          </div>
          <div className="w-full sm:w-48">
            <div className="mb-1 flex justify-between text-[12px] text-ink-500">
              <span>Track progress</span>
              <span className="font-semibold text-ink-900">{filtered.percent}%</span>
            </div>
            <ProgressBar value={filtered.percent} color={selected.color} height={6} />
          </div>
        </Card>
      )}

      <div className="space-y-10">
        {months.map((month) => (
          <section key={month.month} id={`month-${month.month}`} className="scroll-mt-32">
            <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
              <div>
                <div className="label-caps">
                  Month {month.month} · {fmtDate(month.start, "MMM d")} – {fmtDate(month.end, "MMM d")}
                </div>
                <h2 className="mt-1 font-display text-[24px] font-medium tracking-tight">{month.title}</h2>
                <p className="mt-1 text-[13px] text-ink-600">{month.subtitle}</p>
              </div>
              <div className="w-full max-w-[220px]">
                <div className="mb-1 flex justify-between text-[12px] text-ink-500">
                  <span>{selected ? `${selected.short_name} progress` : "Month progress"}</span>
                  <span className="font-semibold text-ink-900">{monthPercent(month)}%</span>
                </div>
                <ProgressBar value={monthPercent(month)} color={selected?.color ?? "var(--color-accent)"} height={6} />
              </div>
            </div>
            <ol className="relative space-y-4 border-l-2 border-dashed border-sand-300 pl-7 sm:pl-9">
              {month.visible.map((week) => {
                const topics = topicsFor(week);
                const stats = filter === "all" ? { total: week.total_minutes, percent: week.percent } : sum(topics);
                const status = WEEK_STATUS[week.status];
                return (
                  <li key={week.week} id={`week-${week.week}`} className="relative scroll-mt-36">
                    <span className="absolute top-5 -left-[41px] sm:-left-[49px]">
                      <StatusDot status={week.status} />
                    </span>
                    <Card className={clsx("p-4 sm:p-5", week.status === "current" && "ring-2 ring-accent/40")}>
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div className="min-w-0">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="text-[12px] font-semibold text-ink-500">
                              Week {week.week} · {fmtDate(week.start, "MMM d")} – {fmtDate(week.end, "MMM d")}
                            </span>
                            <Badge tone={status.tone}>{status.label}</Badge>
                          </div>
                          <h3 className="mt-1.5 text-[16px] font-semibold tracking-tight text-ink-900">{week.theme}</h3>
                        </div>
                        <div className="flex items-center gap-2 text-[12px] text-ink-500">
                          <Target className="size-3.5" /> {fmtHours(stats.total)} · <span className="font-semibold text-ink-900">{stats.percent}%</span>
                        </div>
                      </div>
                      {topics.length > 0 ? (
                        <div className="mt-4 grid gap-2.5 sm:grid-cols-2 xl:grid-cols-3">
                          {topics.map((topic) => (
                            <TopicPill key={topic.id} topic={topic} onOpen={() => setTopicId(topic.id)} />
                          ))}
                        </div>
                      ) : (
                        <p className="mt-3 flex items-center gap-2 text-[12.5px] text-ink-500">
                          <BookOpen className="size-3.5" /> Review and buffer week: no new topics.
                        </p>
                      )}
                      {filter === "all" && week.optional_topics.length > 0 && (
                        <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-dashed border-sand-200 pt-3 text-[12px] text-ink-500">
                          <span className="font-medium">Optional:</span>
                          {week.optional_topics.map((topic) => (
                            <button
                              key={topic.id}
                              onClick={() => setTopicId(topic.id)}
                              className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-dashed border-sand-400 bg-sand-50 px-2 py-1 text-[12px] font-medium text-ink-700 hover:bg-white"
                            >
                              <TrackIcon track={topic.track} className="size-3" /> {topic.name}
                              <span className="text-ink-400 tabular">{Math.round(topic.percent)}%</span>
                            </button>
                          ))}
                        </div>
                      )}
                    </Card>
                  </li>
                );
              })}
            </ol>
          </section>
        ))}
      </div>
      <TopicSheet id={topicId} onClose={() => setTopicId(null)} stack={data.plan.stack} />
    </div>
  );
}
