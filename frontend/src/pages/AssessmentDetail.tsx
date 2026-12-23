import { Disclosure } from "../components/Disclosure";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import clsx from "clsx";
import { AnimatePresence, motion } from "framer-motion";
import {
  ArrowLeft,
  ArrowRight,
  BookMarked,
  Check,
  CheckCircle2,
  ChevronLeft,
  ClipboardCheck,
  Clock,
  ExternalLink,
  History,
  Lock,
  Play,
  RefreshCw,
  Sparkles,
  Timer,
  X,
  XCircle,
} from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router";
import { toast } from "sonner";

import { Modal } from "../components/overlay";
import { AssignmentGroups } from "../components/questions";
import { TaskItem } from "../components/tasks";
import { trackColor } from "../components/TrackIcon";
import { Badge, Button, ButtonLink, Card, CardHeader, EmptyState, ErrorState, FadeIn, PageHeader, PageSkeleton, ProgressBar, ProgressRing, Segmented } from "../components/ui";
import { api } from "../lib/api";
import { fmtDate, fmtDateTime, fmtDuration, relativeDay } from "../lib/format";
import { errorMessage, useAssessment, useAttempt, useMeta } from "../lib/queries";
import type { AssessmentDetail as Detail, AttemptDetail, InterviewSet, LinkItem, QuizKind, Stack } from "../lib/types";

const STACK_LABEL: Record<Stack, string> = { python: "Python & Django", java: "Java & Spring Boot" };

/** "/assessments/3/" or "/assessments/3/optional/" + an action. */
export function quizPath(week: number, kind: QuizKind, action = "") {
  return `/assessments/${week}/${kind === "optional" ? "optional/" : ""}${action ? `${action}/` : ""}`;
}

type AssignmentType = "quiz" | "interview";

function InterviewSetCard({ set }: { set: InterviewSet }) {
  const percent = set.total ? Math.round((100 * set.solved) / set.total) : 0;
  const optional = set.kind === "optional";
  return (
    <Card className="p-3.5 sm:p-6" data-testid="interview-set">
      <CardHeader
        title={optional ? "Type 2 · Optional interview set" : "Type 2 · Interview question set"}
        subtitle={optional
          ? "Interview questions for this week's optional lessons. Solved state is shared with the main sets and never counts toward your plan."
          : "Previously asked and highly expected FAANG questions for this week's topics. Solve them in any order; they never change your quiz score or schedule."}
        icon={<BookMarked className="size-4" />}
        action={<Badge tone={set.total && set.solved === set.total ? "sage" : "neutral"}>{set.solved}/{set.total} solved</Badge>}
      />
      <ProgressBar value={percent} color="var(--color-sage)" height={6} className="mt-4" />
      <div className="mt-5">
        {set.groups.length ? (
          <AssignmentGroups groups={set.groups} />
        ) : (
          <EmptyState icon={<BookMarked className="size-5" />} title={optional ? "No optional lessons this week" : "No interview questions for this week's topics yet"} detail="Browse the full question bank instead." />
        )}
      </div>
      <ButtonLink to="/questions" size="sm" variant="ghost" className="mt-3 -ml-2" icon={<BookMarked className="size-3.5" />}>
        Open the full question bank
      </ButtonLink>
    </Card>
  );
}

function TypeTabs({ value, onChange, set }: { value: AssignmentType; onChange: (value: AssignmentType) => void; set: InterviewSet }) {
  return (
    <Segmented
      value={value}
      onChange={onChange}
      options={[
        { value: "quiz", label: "Concept quiz" },
        { value: "interview", label: `Interview set (${set.solved}/${set.total})` },
      ]}
    />
  );
}

function scoreColor(score: number) {
  return score < 60 ? "var(--color-brick)" : score < 80 ? "var(--color-amber)" : "var(--color-sage)";
}

function MockLinks({ links }: { links: LinkItem[] }) {
  const { data: meta } = useMeta();
  if (!links.length) return null;
  return (
    <Card className="p-3.5 sm:p-6">
      <CardHeader title="Free mock tests & practice" subtitle="Hand-picked free resources for this week's topics (opens in a new tab)" icon={<ExternalLink className="size-4" />} />
      <div className="mt-4 grid gap-2 sm:grid-cols-2">
        {links.map((link) => (
          <a
            key={link.url}
            href={link.url}
            target="_blank"
            rel="noopener noreferrer"
            className="group flex items-center justify-between gap-3 rounded-2xl bg-sand-50 px-4 py-3 ring-1 ring-sand-200 transition hover:bg-white hover:shadow-[var(--shadow-soft)]"
          >
            <span className="min-w-0">
              <span className="block truncate text-[13px] font-medium text-ink-900">{link.title}</span>
              <span className="mt-0.5 flex items-center gap-1.5 text-[11.5px] text-ink-500">
                <span className="size-1.5 rounded-full" style={{ background: trackColor(link.track ?? null, meta?.tracks) }} />
                {link.site} · {link.topic}
              </span>
            </span>
            <ExternalLink className="size-4 shrink-0 text-ink-400 transition group-hover:text-ink-800" />
          </a>
        ))}
      </div>
    </Card>
  );
}

function Quiz({ detail, onSubmitted, onCancel }: { detail: Detail; onSubmitted: (attempt: AttemptDetail) => void; onCancel: () => void }) {
  const client = useQueryClient();
  const { data: meta } = useMeta();
  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [started] = useState(() => Date.now());
  const [elapsed, setElapsed] = useState(0);
  const [confirm, setConfirm] = useState(false);
  const questions = detail.questions;
  const question = questions[index];
  const answered = Object.keys(answers).length;

  useEffect(() => {
    const timer = window.setInterval(() => setElapsed(Math.floor((Date.now() - started) / 1000)), 1000);
    return () => window.clearInterval(timer);
  }, [started]);

  const submit = useMutation({
    mutationFn: () => api.post<AttemptDetail>(quizPath(detail.week, detail.kind, "submit"), { answers, duration_seconds: Math.floor((Date.now() - started) / 1000) }),
    onSuccess: (attempt) => {
      client.invalidateQueries();
      const added = attempt.kind === "optional" ? "optional revision lesson(s) suggested. Your schedule is unchanged." : "revision task(s) added to your schedule.";
      toast.success(`Scored ${Math.round(attempt.score_percent)}%`, {
        description: attempt.revision_tasks.length ? `${attempt.revision_tasks.length} ${added}` : "No weak topics this time. Great work!",
      });
      onSubmitted(attempt);
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  const choose = useCallback(
    (option: number) => {
      if (!question) return;
      setAnswers((prev) => ({ ...prev, [String(question.id)]: option }));
    },
    [question],
  );

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (!question || (event.target as HTMLElement)?.tagName === "INPUT") return;
      const n = Number(event.key);
      if (n >= 1 && n <= question.options.length) choose(n - 1);
      if (event.key === "ArrowRight" && index < questions.length - 1) setIndex((i) => i + 1);
      if (event.key === "ArrowLeft" && index > 0) setIndex((i) => i - 1);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [choose, index, question, questions.length]);

  if (!question) return <EmptyState title="This quiz has no questions" />;
  const chosen = answers[String(question.id)];
  const last = index === questions.length - 1;
  const trySubmit = () => (answered < questions.length ? setConfirm(true) : submit.mutate());

  return (
    <div className="mx-auto max-w-3xl">
      <div className="mb-5 flex items-center justify-between gap-3">
        <Button variant="ghost" size="sm" icon={<X className="size-4" />} onClick={onCancel}>
          Exit
        </Button>
        <div className="flex items-center gap-3 text-[12.5px] text-ink-600">
          <span className="flex items-center gap-1.5 tabular">
            <Timer className="size-4" /> {fmtDuration(elapsed)}
          </span>
          <span className="tabular">
            {answered}/{questions.length} answered
          </span>
        </div>
      </div>
      <div className="mb-6 flex gap-1.5">
        {questions.map((q, i) => (
          <button
            key={q.id}
            aria-label={`Question ${i + 1}`}
            onClick={() => setIndex(i)}
            className={clsx(
              "h-1.5 flex-1 cursor-pointer rounded-full transition",
              i === index ? "bg-ink-900" : answers[String(q.id)] !== undefined ? "bg-accent" : "bg-sand-200 hover:bg-sand-300",
            )}
          />
        ))}
      </div>
      <AnimatePresence mode="wait">
        <motion.div key={question.id} initial={{ opacity: 0, x: 24 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -24 }} transition={{ duration: 0.22 }}>
          <Card className="p-4 sm:p-8">
            <div className="flex flex-wrap items-center gap-2">
              <span className="label-caps">
                Question {index + 1} of {questions.length}
              </span>
              <span className="inline-flex items-center gap-1.5 rounded-lg bg-sand-100 px-2 py-0.5 text-[11.5px] text-ink-700">
                <span className="size-1.5 rounded-full" style={{ background: trackColor(question.track, meta?.tracks) }} />
                {question.topic_name}
              </span>
            </div>
            <h2 className="mt-4 font-display text-[22px] leading-snug font-medium tracking-tight text-ink-900 sm:text-[26px]">{question.prompt}</h2>
            <div className="mt-6 space-y-2.5" role="radiogroup" aria-label="Answer options">
              {question.options.map((option, i) => {
                const active = chosen === i;
                return (
                  <button
                    key={option}
                    role="radio"
                    aria-checked={active}
                    onClick={() => choose(i)}
                    className={clsx(
                      "flex w-full cursor-pointer items-center gap-3.5 rounded-2xl px-4 py-3.5 text-left text-[14px] ring-1 transition",
                      active ? "bg-ink-900 text-sand-50 ring-ink-900 shadow-[var(--shadow-lift)]" : "bg-white text-ink-800 ring-sand-300 hover:bg-sand-50 hover:ring-sand-400",
                    )}
                  >
                    <span className={clsx("grid size-7 shrink-0 place-items-center rounded-lg text-[12px] font-semibold", active ? "bg-white/15 text-white" : "bg-sand-100 text-ink-600")}>
                      {String.fromCharCode(65 + i)}
                    </span>
                    <span className="flex-1">{option}</span>
                    {active && <Check className="size-4" />}
                  </button>
                );
              })}
            </div>
            <p className="mt-4 text-[11.5px] text-ink-400">Tip: press 1–{question.options.length} to answer, ← → to move.</p>
          </Card>
        </motion.div>
      </AnimatePresence>
      <div className="mt-5 flex items-center justify-between gap-3">
        <Button variant="secondary" icon={<ChevronLeft className="size-4" />} disabled={index === 0} onClick={() => setIndex((i) => i - 1)}>
          Back
        </Button>
        {last ? (
          <Button variant="accent" size="lg" icon={<CheckCircle2 className="size-4" />} loading={submit.isPending} onClick={trySubmit}>
            Submit quiz
          </Button>
        ) : (
          <Button variant="primary" onClick={() => setIndex((i) => i + 1)}>
            Next <ArrowRight className="size-4" />
          </Button>
        )}
      </div>
      <Modal
        open={confirm}
        onClose={() => setConfirm(false)}
        size="sm"
        title="Submit with unanswered questions?"
        description={`You've answered ${answered} of ${questions.length}. Unanswered questions count as incorrect.`}
        footer={
          <>
            <Button variant="ghost" onClick={() => setConfirm(false)}>
              Keep going
            </Button>
            <Button
              variant="primary"
              loading={submit.isPending}
              onClick={() => {
                setConfirm(false);
                submit.mutate();
              }}
            >
              Submit anyway
            </Button>
          </>
        }
      />
    </div>
  );
}

function Results({ attempt, today, onRetake, retaking, onBack }: { attempt: AttemptDetail; today: string; onRetake: () => void; retaking: boolean; onBack: () => void }) {
  const [showAll, setShowAll] = useState(false);
  const wrong = attempt.results.filter((r) => !r.is_correct);
  const list = showAll ? attempt.results : wrong.length ? wrong : attempt.results;
  return (
    <div className="space-y-3 lg:space-y-5">
      <div className="grid gap-5 lg:grid-cols-12 lg:gap-6">
        <FadeIn className="lg:col-span-5">
          <Card className="grain relative h-full overflow-hidden p-6 text-center sm:p-8">
            <div className="pointer-events-none absolute -top-24 left-1/2 size-64 -translate-x-1/2 rounded-full bg-accent-soft/70 blur-3xl" />
            <div className="relative flex flex-col items-center">
              <span className="label-caps">Your score</span>
              <div className="mt-4">
                <ProgressRing value={attempt.score_percent} size={170} stroke={14} color={scoreColor(attempt.score_percent)}>
                  <div>
                    <div className="font-display text-[44px] leading-none font-medium">{Math.round(attempt.score_percent)}%</div>
                    <div className="mt-1.5 text-[12px] text-ink-500">
                      {attempt.correct_count} of {attempt.total_count} correct
                    </div>
                  </div>
                </ProgressRing>
              </div>
              <p className="mt-5 text-[13px] text-ink-600">
                <Clock className="mr-1 inline size-3.5" /> {fmtDuration(attempt.duration_seconds)} · submitted {fmtDateTime(attempt.submitted_at)}
              </p>
              <div className="mt-5 flex flex-wrap justify-center gap-2">
                <Button variant="primary" icon={<RefreshCw className="size-4" />} loading={retaking} onClick={onRetake}>
                  Retake with new questions
                </Button>
                <Button variant="secondary" icon={<ArrowLeft className="size-4" />} onClick={onBack}>
                  Overview
                </Button>
              </div>
            </div>
          </Card>
        </FadeIn>
        <FadeIn delay={0.05} className="lg:col-span-7">
          <Card className="h-full p-3.5 sm:p-6">
            <CardHeader title="Topic breakdown" subtitle={attempt.kind === "optional" ? "Below 60% is weak and gets an optional revision lesson" : "Below 60% is weak and gets revision tasks automatically"} icon={<Sparkles className="size-4" />} />
            <ul className="mt-5 space-y-4">
              {attempt.topic_breakdown.map((topic) => (
                <li key={topic.topic_id}>
                  <div className="mb-1.5 flex items-center justify-between gap-3 text-[13px]">
                    <span className="font-medium text-ink-900">{topic.topic_name}</span>
                    <span className="flex items-center gap-2">
                      <Badge tone={topic.percent < 60 ? "brick" : topic.percent < 80 ? "amber" : "sage"}>{topic.percent < 60 ? "Weak" : topic.percent < 80 ? "Needs review" : "Strong"}</Badge>
                      <span className="w-16 text-right font-semibold tabular">
                        {topic.correct}/{topic.total}
                      </span>
                    </span>
                  </div>
                  <ProgressBar value={topic.percent} color={scoreColor(topic.percent)} height={7} />
                </li>
              ))}
            </ul>
            {attempt.revision_tasks.length > 0 && (
              <div className="mt-6">
                <div className="label-caps mb-2">{attempt.kind === "optional" ? "Optional revision lessons" : "Revision tasks added to your schedule"}</div>
                <div className="-mx-2 space-y-0.5">
                  {attempt.revision_tasks.map((task) => (
                    <TaskItem key={task.id} task={task} today={today} variant={task.scheduled_date === today ? "today" : "list"} showDate compact />
                  ))}
                </div>
              </div>
            )}
          </Card>
        </FadeIn>
      </div>
      <FadeIn delay={0.08}>
        <Card className="p-3.5 sm:p-6">
          <CardHeader
            title={showAll || !wrong.length ? "All answers" : `Review ${wrong.length} missed question${wrong.length === 1 ? "" : "s"}`}
            subtitle="With explanations"
            icon={<History className="size-4" />}
            action={
              wrong.length > 0 && (
                <Button size="sm" variant="ghost" onClick={() => setShowAll((v) => !v)}>
                  {showAll ? "Show only missed" : "Show all"}
                </Button>
              )
            }
          />
          <ol className="mt-5 space-y-4">
            {list.map((result) => (
              <li key={result.question_id} className="rounded-2xl bg-sand-50/70 p-4 ring-1 ring-sand-200/80 sm:p-5">
                <div className="flex items-start gap-3">
                  {result.is_correct ? <CheckCircle2 className="mt-0.5 size-5 shrink-0 text-sage" /> : <XCircle className="mt-0.5 size-5 shrink-0 text-brick" />}
                  <div className="min-w-0 flex-1">
                    <p className="text-[11.5px] text-ink-500">{result.topic_name}</p>
                    <p className="mt-1 text-[14.5px] leading-snug font-medium text-ink-900">{result.prompt}</p>
                    <ul className="mt-3 space-y-1.5">
                      {result.options.map((option, i) => (
                        <li
                          key={option}
                          className={clsx(
                            "flex items-center gap-2 rounded-xl px-3 py-2 text-[13px]",
                            i === result.correct_index ? "bg-sage-soft text-ink-900 ring-1 ring-sage/25" : i === result.chosen_index ? "bg-brick-soft text-ink-900 ring-1 ring-brick/25" : "text-ink-600",
                          )}
                        >
                          <span className="w-5 font-semibold text-ink-500">{String.fromCharCode(65 + i)}</span>
                          <span className="flex-1">{option}</span>
                          {i === result.correct_index && <Badge tone="sage">Correct</Badge>}
                          {i === result.chosen_index && i !== result.correct_index && <Badge tone="brick">Your answer</Badge>}
                        </li>
                      ))}
                    </ul>
                    {result.chosen_index === null && <p className="mt-2 text-[12px] text-brick">Not answered</p>}
                    {result.explanation && <p className="mt-3 text-[12.5px] leading-relaxed text-ink-600">💡 {result.explanation}</p>}
                  </div>
                </div>
              </li>
            ))}
          </ol>
        </Card>
      </FadeIn>
    </div>
  );
}

export default function AssessmentDetail() {
  const params = useParams();
  const week = Number(params.week);
  const [search, setSearch] = useSearchParams();
  const kind: QuizKind = search.get("track") === "optional" ? "optional" : "main";
  const { data, isLoading, error, refetch } = useAssessment(week, kind);
  const type: AssignmentType = search.get("set") === "interview" ? "interview" : "quiz";
  const query = (next: { type?: AssignmentType; kind?: QuizKind }) => {
    const value: Record<string, string> = {};
    if ((next.kind ?? kind) === "optional") value.track = "optional";
    if ((next.type ?? type) === "interview") value.set = "interview";
    return value;
  };
  const setType = (value: AssignmentType) => setSearch(query({ type: value }), { replace: true });
  const setKind = (value: QuizKind) => setSearch(query({ kind: value }), { replace: true });
  const suffix = (() => {
    const text = new URLSearchParams(query({})).toString();
    return text ? `?${text}` : "";
  })();
  const client = useQueryClient();
  const [mode, setMode] = useState<"intro" | "quiz" | "result">("intro");
  const [attemptId, setAttemptId] = useState<number | null>(null);
  const [fresh, setFresh] = useState<AttemptDetail | null>(null);
  const { data: loadedAttempt } = useAttempt(mode === "result" && !fresh ? attemptId : null);
  const attempt = fresh ?? loadedAttempt ?? null;

  const regenerate = useMutation({
    mutationFn: () => api.post<Detail>(quizPath(week, kind, "regenerate")),
    onSuccess: (detail) => {
      client.setQueryData(["assessment", week, kind], detail);
      setFresh(null);
      setMode("quiz");
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  useEffect(() => {
    setMode("intro");
    setFresh(null);
    setAttemptId(null);
  }, [week, kind]);

  const estimated = useMemo(() => Math.max(5, Math.round((data?.questions.length ?? 10) * 1.5)), [data]);

  if (!Number.isInteger(week) || week < 1 || week > 26) return <ErrorState error={new Error("There is no such week in your plan.")} />;
  if (isLoading) return <PageSkeleton />;
  if (error || !data) return <ErrorState error={error} onRetry={() => refetch()} />;

  const header = (
    <PageHeader
      eyebrow={
        <>
          <Link to="/assessments" className="inline-flex items-center gap-1 hover:text-ink-900">
            <ArrowLeft className="size-3.5" /> All assessments
          </Link>
          <span>· Week {data.week}</span>
        </>
      }
      title={kind === "optional" ? `Optional · ${STACK_LABEL[data.optional_stack]}` : data.theme}
      subtitle={type === "interview" ? `${fmtDate(data.start, "MMM d")} – ${fmtDate(data.end, "MMM d")} · ${data.interview_set.solved}/${data.interview_set.total} solved` : kind === "optional"
        ? `${fmtDate(data.start, "MMM d")} – ${fmtDate(data.end, "MMM d")} · ${data.questions.length || 6} questions on this week's optional lessons · never counted in your progress`
        : `${fmtDate(data.start, "MMM d")} – ${fmtDate(data.end, "MMM d")} · ${data.questions.length || 10} questions generated from this week's topics`}
    />
  );

  const tabs = (
    <div className="flex flex-wrap items-center gap-2 max-sm:[&_[role=tablist]]:w-full max-sm:[&_button]:min-h-11 max-sm:[&_button]:flex-1 max-sm:[&_button]:px-1 max-sm:[&_button]:text-xs">
      <Segmented
        value={kind}
        onChange={setKind}
        options={[
          { value: "main", label: `Main · ${STACK_LABEL[data.stack]}` },
          { value: "optional", label: `Optional · ${STACK_LABEL[data.optional_stack]}` },
        ]}
      />
      <TypeTabs value={type} onChange={setType} set={data.interview_set} />
    </div>
  );

  if (data.status === "locked") {
    return (
      <div className="space-y-5">
        {header}
        {tabs}
        {type === "interview" ? <InterviewSetCard set={data.interview_set} /> : <Card className="flex flex-col items-center p-4 sm:p-10 text-center">
          <span className="grid size-14 place-items-center rounded-2xl bg-sand-100 text-ink-500 ring-1 ring-sand-200">
            <Lock className="size-6" />
          </span>
          <h2 className="mt-4 font-display text-2xl font-medium">Unlocks {relativeDay(data.unlocks_on ?? data.start, data.today)}</h2>
          <p className="mt-2 max-w-md text-[13.5px] text-ink-600">This quiz is generated when week {data.week} begins so it covers exactly what you studied. You can already explore the free practice links below.</p>
          {kind === "optional" && !data.topics.length && <p className="mt-2 text-[12.5px] text-ink-500">No optional lessons are planned this week; the quiz revisits earlier ones.</p>}
          <div className="mt-5 flex flex-wrap justify-center gap-1.5">
            {data.topics.map((t) => (
              <Badge key={t.id} dot={t.track.color}>
                {t.name}
              </Badge>
            ))}
          </div>
        </Card>}
        {type === "quiz" && data.mock_links.length > 0 && <Disclosure title="Mock tests & practice" detail={data.mock_links.length}>
          <MockLinks links={data.mock_links} />
        </Disclosure>}
      </div>
    );
  }

  if (mode === "quiz") {
    return <Quiz detail={data} onCancel={() => setMode("intro")} onSubmitted={(a) => {
      setFresh(a);
      setAttemptId(a.id);
      setMode("result");
    }} />;
  }

  if (mode === "result") {
    if (!attempt) return <PageSkeleton />;
    return (
      <div>
        {header}
        <Results attempt={attempt} today={data.today} onRetake={() => regenerate.mutate()} retaking={regenerate.isPending} onBack={() => setMode("intro")} />
      </div>
    );
  }

  const latest = data.attempts[0];
  const weekNav = (
    <div className="flex justify-between">
      {week > 1 ? (
        <ButtonLink to={`/assessments/${week - 1}${suffix}`} variant="ghost" icon={<ArrowLeft className="size-4" />}>
          Week {week - 1}
        </ButtonLink>
      ) : (
        <span />
      )}
      {week < 26 && (
        <ButtonLink to={`/assessments/${week + 1}${suffix}`} variant="ghost">
          Week {week + 1} <ArrowRight className="size-4" />
        </ButtonLink>
      )}
    </div>
  );
  if (type === "interview") {
    return (
      <div className="space-y-3 lg:space-y-5">
        {header}
        {tabs}
        <FadeIn>
          <InterviewSetCard set={data.interview_set} />
        </FadeIn>
        {weekNav}
      </div>
    );
  }
  return (
    <div className="space-y-3 lg:space-y-5">
      {header}
      {tabs}
      <div className="grid gap-5 lg:grid-cols-12 lg:gap-6">
        <FadeIn className="lg:col-span-7">
          <Card className="grain relative h-full overflow-hidden p-4 sm:p-8">
            <div className="pointer-events-none absolute -right-16 -bottom-20 size-72 rounded-full bg-accent-soft/60 blur-3xl" />
            <div className="relative">
              <div className="flex flex-wrap gap-1.5">
                <Badge tone={data.status === "completed" ? "sage" : "accent"}>{data.status === "completed" ? "Completed" : "Ready to take"}</Badge>
                {kind === "optional" && <Badge>Optional · not counted</Badge>}
              </div>
              <h2 className="mt-3 font-display text-[22px] sm:text-[28px] leading-tight font-medium tracking-tight">
                {data.questions.length} questions · about {estimated} minutes
              </h2>
              <details>
                <summary className="py-3 text-sm font-medium text-accent-strong">Topics & quiz format</summary>
              <p className="max-w-lg text-[13px] leading-relaxed text-ink-600">
                {!data.topics.length && "Review earlier optional lessons. "}Questions come from PrepTrack's built-in question bank, so it's free. A new set is mixed in each time you retake.
              </p>
              <div className="mt-5 flex flex-wrap gap-1.5">
                {data.topics.map((t) => (
                  <Badge key={t.id} dot={t.track.color}>
                    {t.name}
                  </Badge>
                ))}
              </div>
              </details>
              <div className="mt-2 flex flex-wrap gap-2.5">
                <Button variant="primary" size="lg" icon={<Play className="size-4" />} onClick={() => setMode("quiz")}>
                  {data.status === "completed" ? "Retake this set" : "Start quiz"}
                </Button>
                {data.status === "completed" && (
                  <Button variant="secondary" size="lg" icon={<RefreshCw className="size-4" />} loading={regenerate.isPending} onClick={() => regenerate.mutate()}>
                    New question set
                  </Button>
                )}
              </div>
            </div>
          </Card>
        </FadeIn>
        <FadeIn delay={0.05} className="lg:col-span-5">
          <Disclosure title="Attempts & revision" detail={latest ? `Best ${Math.round(Math.max(...data.attempts.map(a=>a.score_percent)))}%` : "No attempts"}>
          <Card className="h-full p-3.5 sm:p-6">
            <CardHeader title="Your attempts" subtitle={latest ? `Best ${Math.round(Math.max(...data.attempts.map((a) => a.score_percent)))}%` : "No attempts yet"} icon={<ClipboardCheck className="size-4" />} />
            {data.attempts.length === 0 ? (
              <div className="mt-4">
                <EmptyState icon={<ClipboardCheck className="size-5" />} title="Take the quiz to see your score"
                  detail={kind === "optional" ? "Weak topics (below 60%) get optional revision lessons. Your schedule never changes." : "Weak topics (below 60%) automatically get revision tasks in your schedule."} />
              </div>
            ) : (
              <ul className="mt-4 space-y-2">
                {data.attempts.map((a) => (
                  <li key={a.id}>
                    <button
                      onClick={() => {
                        setFresh(null);
                        setAttemptId(a.id);
                        setMode("result");
                      }}
                      className="flex w-full cursor-pointer items-center gap-3 rounded-2xl bg-sand-50 px-4 py-3 text-left ring-1 ring-sand-200 transition hover:bg-white hover:shadow-[var(--shadow-soft)]"
                    >
                      <ProgressRing value={a.score_percent} size={44} stroke={5} color={scoreColor(a.score_percent)}>
                        <span className="text-[10.5px] font-semibold tabular">{Math.round(a.score_percent)}</span>
                      </ProgressRing>
                      <span className="min-w-0 flex-1">
                        <span className="block text-[13px] font-medium text-ink-900">
                          {a.correct_count}/{a.total_count} correct · {fmtDuration(a.duration_seconds)}
                        </span>
                        <span className="block truncate text-[11.5px] text-ink-500">
                          {fmtDateTime(a.submitted_at)}
                          {a.weak_topics.length ? ` · weak: ${a.weak_topics.map((w) => w.topic_name).join(", ")}` : ""}
                        </span>
                      </span>
                      <ArrowRight className="size-4 text-ink-400" />
                    </button>
                  </li>
                ))}
              </ul>
            )}
            {data.revision_tasks.length > 0 && (
              <div className="mt-5">
                <div className="label-caps mb-2">Revision from this week</div>
                <div className="-mx-2 space-y-0.5">
                  {data.revision_tasks.map((task) => (
                    <TaskItem key={task.id} task={task} today={data.today} variant={task.scheduled_date === data.today ? "today" : "list"} showDate compact />
                  ))}
                </div>
              </div>
            )}
          </Card>
          </Disclosure>
        </FadeIn>
      </div>
      <FadeIn delay={0.08}>
        {data.mock_links.length > 0 && <Disclosure title="Mock tests & practice" detail={data.mock_links.length}>
          <MockLinks links={data.mock_links} />
        </Disclosure>}
      </FadeIn>
      {weekNav}
    </div>
  );
}
