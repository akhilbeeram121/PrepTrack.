import clsx from "clsx";
import { ArrowRight, Award, ClipboardCheck, Layers, Lock, Sparkles, Target, TrendingDown } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";

import { trackColor } from "../components/TrackIcon";
import { Badge, Card, ErrorState, FadeIn, PageHeader, PageSkeleton, ProgressRing, Segmented, Stat } from "../components/ui";
import { fmtDate } from "../lib/format";
import { useAssessments, useMeta } from "../lib/queries";
import type { Stack } from "../lib/types";

const STACK_LABEL: Record<Stack, string> = { python: "Python & Django", java: "Java & Spring Boot" };

type Filter = "all" | "open" | "completed" | "locked";

export default function Assessments() {
  const { data, isLoading, error, refetch } = useAssessments();
  const { data: meta } = useMeta();
  const [filter, setFilter] = useState<Filter>("all");

  if (isLoading) return <PageSkeleton />;
  if (error || !data) return <ErrorState error={error} onRetry={() => refetch()} />;

  const items = data.items.filter((item) => filter === "all" || item.status === filter);

  return (
    <div className="space-y-5 lg:space-y-6">
      <PageHeader
        eyebrow={
          <>
            <ClipboardCheck className="size-3.5" /> Weekly assessments
          </>
        }
        title="Test yourself every week"
        subtitle={`Two assignments every week. Type 1 is a concept quiz generated from the topics you covered; weak topics get revision tasks automatically. Type 2 is an interview set of previously asked and highly expected FAANG questions for the week's topics. Your optional ${STACK_LABEL[data.optional_stack]} track has its own weekly quiz and interview set.`}
      />

      <FadeIn>
        <div className="grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
          <Stat label="Quizzes taken" tone="slate" icon={<ClipboardCheck className="size-4" />} value={data.stats.taken} hint={`of ${data.items.length} weeks`} />
          <Stat label="Average score" tone="accent" icon={<Target className="size-4" />} value={data.stats.average !== null ? `${Math.round(data.stats.average)}%` : "—"} hint="best attempt per week" />
          <Stat label="Best score" tone="sage" icon={<Award className="size-4" />} value={data.stats.best !== null ? `${Math.round(data.stats.best)}%` : "—"} hint="keep raising the bar" />
          <Stat label="Weak topics" tone="brick" icon={<TrendingDown className="size-4" />} value={data.stats.weak_topics.length} hint="below 60% accuracy" />
        </div>
      </FadeIn>

      <FadeIn delay={0.02}>
        <p className="flex flex-wrap items-center gap-2 rounded-2xl border border-dashed border-sand-300 px-4 py-3 text-[12.5px] text-ink-600" data-testid="optional-quiz-stats">
          <Layers className="size-4 text-ink-500" />
          <span className="font-medium text-ink-900">Optional · {STACK_LABEL[data.optional_stack]}:</span>
          {data.optional_stats.taken} quiz{data.optional_stats.taken === 1 ? "" : "zes"} taken
          {data.optional_stats.average !== null && ` · average ${Math.round(data.optional_stats.average)}%`}
          {data.optional_stats.weak_topics.length > 0 && ` · weak: ${data.optional_stats.weak_topics.map((t) => t.name).join(", ")}`}
          <span className="text-ink-500">· never counted in your progress</span>
        </p>
      </FadeIn>

      {data.stats.weak_topics.length > 0 && (
        <FadeIn delay={0.04}>
          <Card className="flex flex-wrap items-center gap-3 p-4 sm:p-5">
            <span className="flex items-center gap-2 text-[13px] font-semibold text-ink-900">
              <Sparkles className="size-4 text-accent" /> Revise these first:
            </span>
            {data.stats.weak_topics.map((topic) => (
              <Badge key={topic.topic_id} tone="brick">
                {topic.name} · {topic.percent}%
              </Badge>
            ))}
            <Link to="/schedule" className="ml-auto inline-flex items-center gap-1 text-[12.5px] font-medium text-accent-strong hover:underline">
              See revision tasks <ArrowRight className="size-3.5" />
            </Link>
          </Card>
        </FadeIn>
      )}

      <div className="flex justify-end">
        <Segmented
          size="sm"
          value={filter}
          onChange={setFilter}
          options={[
            { value: "all", label: "All" },
            { value: "open", label: "Available" },
            { value: "completed", label: "Completed" },
            { value: "locked", label: "Locked" },
          ]}
        />
      </div>

      <div className="grid gap-3 sm:grid-cols-2 sm:gap-4 xl:grid-cols-3">
        {items.map((item, index) => {
          const current = item.week === data.current_week;
          const locked = item.status === "locked";
          const optional = item.optional;
          return (
            <FadeIn key={item.week} delay={Math.min(index * 0.02, 0.3)}>
              <div
                className={clsx(
                  "card relative flex h-full flex-col overflow-hidden transition duration-300 hover:-translate-y-0.5 hover:shadow-[var(--shadow-lift)]",
                  current && "ring-2 ring-accent/45",
                  locked && "bg-sand-50/70",
                )}
              >
              <Link to={`/assessments/${item.week}`} className="group flex flex-1 flex-col p-5">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="label-caps">Week {item.week}</span>
                      {current && <Badge tone="accent">This week</Badge>}
                    </div>
                    <h3 className={clsx("mt-1.5 line-clamp-2 text-[15px] leading-snug font-semibold", locked ? "text-ink-600" : "text-ink-900")}>{item.theme}</h3>
                    <p className="mt-1 text-[12px] text-ink-500">
                      {fmtDate(item.start, "MMM d")} – {fmtDate(item.end, "MMM d")}
                    </p>
                  </div>
                  {item.status === "completed" ? (
                    <ProgressRing value={item.best_score ?? 0} size={56} stroke={6} color={(item.best_score ?? 0) < 60 ? "var(--color-brick)" : (item.best_score ?? 0) < 80 ? "var(--color-amber)" : "var(--color-sage)"}>
                      <span className="text-[12.5px] font-semibold tabular">{Math.round(item.best_score ?? 0)}%</span>
                    </ProgressRing>
                  ) : locked ? (
                    <span className="grid size-11 place-items-center rounded-2xl bg-white text-ink-400 ring-1 ring-sand-200">
                      <Lock className="size-4" />
                    </span>
                  ) : (
                    <span className="grid size-11 place-items-center rounded-2xl bg-ink-900 text-sand-50">
                      <ClipboardCheck className="size-4" />
                    </span>
                  )}
                </div>
                <div className="mt-4 flex flex-wrap gap-1.5">
                  {item.topics.slice(0, 4).map((topic) => (
                    <span key={topic.id} className="inline-flex items-center gap-1.5 rounded-lg bg-sand-100 px-2 py-0.5 text-[11.5px] text-ink-700">
                      <span className="size-1.5 rounded-full" style={{ background: trackColor(topic.track, meta?.tracks) }} />
                      {topic.name}
                    </span>
                  ))}
                  {item.topics.length > 4 && <span className="text-[11.5px] text-ink-500">+{item.topics.length - 4} more</span>}
                </div>
                {item.weak_topics.length > 0 && (
                  <p className="mt-3 text-[12px] text-brick">Weak: {item.weak_topics.join(", ")}</p>
                )}
                <div className="mt-4 grid grid-cols-2 gap-2 text-[11.5px]">
                  <span className="rounded-xl bg-sand-50 px-2.5 py-2 ring-1 ring-sand-200">
                    <span className="block font-semibold text-ink-800">Type 1 · Concept quiz</span>
                    <span className="text-ink-500">
                      {item.status === "completed" ? `Best ${Math.round(item.best_score ?? 0)}%` : locked ? "Locked" : `${item.question_count} questions`}
                    </span>
                  </span>
                  <span className="rounded-xl bg-sand-50 px-2.5 py-2 ring-1 ring-sand-200">
                    <span className="block font-semibold text-ink-800">Type 2 · Interview set</span>
                    <span className={item.interview_set.total && item.interview_set.solved === item.interview_set.total ? "text-sage" : "text-ink-500"}>
                      {item.interview_set.solved}/{item.interview_set.total} solved
                    </span>
                  </span>
                </div>
                <div className="mt-auto flex items-center justify-between pt-4 text-[12.5px]">
                  <span className="text-ink-500">
                    {locked ? `Unlocks ${fmtDate(item.start, "MMM d")}` : item.attempts ? `${item.attempts} attempt${item.attempts > 1 ? "s" : ""}` : `${item.question_count} questions`}
                  </span>
                  <span className={clsx("inline-flex items-center gap-1 font-medium", locked ? "text-ink-500" : "text-accent-strong")}>
                    {locked ? "Preview" : item.status === "completed" ? "Results" : "Start"} <ArrowRight className="size-3.5 transition group-hover:translate-x-0.5" />
                  </span>
                </div>
              </Link>
              <Link
                to={`/assessments/${item.week}?track=optional`}
                aria-label={`Week ${item.week} optional ${STACK_LABEL[data.optional_stack]} quiz`}
                className="group flex items-center justify-between gap-2 border-t border-dashed border-sand-200 px-5 py-2.5 text-[12px] text-ink-600 transition hover:bg-sand-50"
              >
                <span className="flex min-w-0 items-center gap-1.5">
                  <Layers className="size-3.5 shrink-0 text-ink-400" />
                  <span className="truncate">Optional · {STACK_LABEL[data.optional_stack]}</span>
                </span>
                <span className="flex shrink-0 items-center gap-1 font-medium text-ink-700">
                  {optional.status === "completed" ? `Best ${Math.round(optional.best_score ?? 0)}%` : optional.status === "locked" ? "Locked" : `${optional.question_count} questions`}
                  {optional.interview_set.total > 0 && ` · ${optional.interview_set.solved}/${optional.interview_set.total} solved`}
                  <ArrowRight className="size-3 transition group-hover:translate-x-0.5" />
                </span>
              </Link>
              </div>
            </FadeIn>
          );
        })}
      </div>
    </div>
  );
}
