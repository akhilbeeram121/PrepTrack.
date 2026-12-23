import { MonthBlock } from "../components/MonthBlock";
import { Disclosure } from "../components/Disclosure";
import { ArrowRight, Award, ClipboardCheck, Layers, Sparkles, Target, TrendingDown } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";

import { trackColor } from "../components/TrackIcon";
import { Badge, Card, ErrorState, FadeIn, PageHeader, PageSkeleton, Segmented, Stat } from "../components/ui";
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

  // Curriculum months follow the same boundaries as curriculum.month_of_week.
  const groups = [4, 8, 13, 17, 22, 26].map((end, index, ends) => {
    const start = (ends[index - 1] ?? 0) + 1;
    const weeks = items.filter(item => item.week >= start && item.week <= end);
    return { month: index + 1, start, end, weeks };
  });

  return (
    <div className="space-y-3">
      <PageHeader
        eyebrow={
          <>
            <ClipboardCheck className="size-3.5" /> Weekly assessments
          </>
        }
        title="Quizzes & assignments"
        actions={<Link className="rounded-xl bg-ink-900 px-4 py-3 text-sm font-medium text-sand-50" to={`/assessments/${data.current_week}`}>Open week {data.current_week} →</Link>}
      />

      <Disclosure title="Scores & revision" detail={`${data.stats.taken}/${data.items.length} quizzes`}>
        <div className="space-y-3 p-3">
          <p className="text-xs leading-relaxed text-ink-600">Each week includes a concept quiz and an interview set. Weak quiz topics generate revision tasks. The optional {STACK_LABEL[data.optional_stack]} track has separate assignments.</p>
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

        </div>
      </Disclosure>
      <div className="flex justify-start">
        <Segmented
          size="sm" className="max-w-full [&_button]:min-h-10 [&_button]:px-2"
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

      {!items.length && <p className="py-4 text-sm text-ink-600">No weeks match this filter. Select All to see your full plan.</p>}
      {groups.map(({month, start, end, weeks}) => {
        if (!weeks.length) return null;
        const completed = weeks.filter(item => item.status === "completed").length;
        const solved = weeks.reduce((sum, item) => sum + item.interview_set.solved, 0);
        const total = weeks.reduce((sum, item) => sum + item.interview_set.total, 0);
        return (
          <MonthBlock key={month} month={month} current={weeks.some(item => item.week === data.current_week)}
            dates={`Weeks ${start}–${end}`}
            title={`${completed}/${weeks.length} quizzes complete`}
            caption={`${solved}/${total} solved`}
            percent={100 * completed / weeks.length}>
            <div className="divide-y divide-sand-200">
              {weeks.map(item => {
                const path = `/assessments/${item.week}`;
                const optional = item.optional;
                const locked = item.status === "locked";
                return (
                  <section key={item.week} className="py-3">
                    <div className="flex flex-wrap items-center gap-2 text-xs text-ink-600">
                      Week {item.week} · {fmtDate(item.start,"MMM d")} – {fmtDate(item.end,"MMM d")}
                      {item.week === data.current_week && <Badge tone="accent">This week</Badge>}
                      {locked && <Badge>Unlocks {fmtDate(item.start,"MMM d")}</Badge>}
                    </div>
                    <h3 className="my-2 text-sm font-semibold">{item.theme}</h3>
                    <div className="grid grid-cols-2 gap-2 text-xs">
                      <Link to={path} className="rounded-xl bg-accent-soft p-2.5 text-accent-strong">
                        <span className="block font-semibold">{locked ? "Preview quiz" : item.status === "completed" ? "Quiz results" : "Start quiz"} →</span>
                        {item.best_score == null ? `${item.question_count} questions` : `Best ${Math.round(item.best_score)}%`}
                      </Link>
                      <Link to={path+"?set=interview"} className="rounded-xl bg-sand-100 p-2.5 text-ink-700">
                        <span className="block font-semibold">Interview set →</span>
                        {item.interview_set.solved}/{item.interview_set.total} solved
                      </Link>
                    </div>
                    <details className="text-xs text-ink-600">
                      <summary className="py-3 font-medium">Topics & optional {STACK_LABEL[data.optional_stack]}</summary>
                      <p>{item.attempts} attempts · {item.question_count} questions</p>
                      <div className="my-2 flex flex-wrap gap-1">
                        {item.topics.map(topic => <Badge key={topic.id} dot={trackColor(topic.track,meta?.tracks)}>{topic.name}</Badge>)}
                      </div>
                      {!!item.weak_topics.length && <p className="text-brick">Weak topics · {item.weak_topics.join(", ")}</p>}
                      <div className="flex flex-wrap gap-2">
                        <Link className="py-3 font-medium text-accent-strong" to={path+"?track=optional"} aria-label={`Week ${item.week} optional ${STACK_LABEL[data.optional_stack]} quiz`}>
                          Optional quiz · {optional.status === "locked" ? "Locked" : optional.best_score == null ? `${optional.question_count} questions` : `Best ${Math.round(optional.best_score)}%`} →
                        </Link>
                        <Link className="py-3 font-medium text-accent-strong" to={path+"?track=optional&set=interview"}>
                          Optional set · {optional.interview_set.solved}/{optional.interview_set.total} solved →
                        </Link>
                      </div>
                    </details>
                  </section>
                );
              })}
            </div>
          </MonthBlock>
        );
      })}
    </div>
  );
}
