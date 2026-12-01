import clsx from "clsx";
import { ArrowRight, Clock, ExternalLink, Flame, Lock, NotebookPen } from "lucide-react";
import { useEffect, useId, useState } from "react";
import { Link } from "react-router";
import { toast } from "sonner";

import { fmtMinutes } from "../lib/format";
import { useOptionalLesson, useSolveQuestion } from "../lib/queries";
import type { AssignmentGroup, Difficulty, OptionalLesson, PracticeQuestion } from "../lib/types";
import { Checkbox, GfgLink } from "./tasks";
import { Badge, Button, inputClass } from "./ui";

const LEVEL_TONE = { Easy: "sage", Medium: "amber", Hard: "brick" } as const;
const LEVEL_COLOR = { Easy: "var(--color-sage)", Medium: "var(--color-amber)", Hard: "var(--color-brick)" } as const;
const RECENCY = { "30d": "the last 30 days", "3m": "the last 3 months", "6m": "the last 6 months", older: "more than 6 months ago" } as Record<string, string>;

export const SCORE_HELP = "Expected score (0–100): how often the company asked it recently. Last 30 days count ×4, 3 months ×3, 6 months ×2, all time ×1.";

export function DifficultyBadge({ level }: { level: Difficulty }) {
  return <Badge tone={LEVEL_TONE[level]}>{level}</Badge>;
}

export function CompanyChips({ question, highlight, max = 5 }: { question: PracticeQuestion; highlight?: string | null; max?: number }) {
  const shown = question.companies.slice(0, max);
  return (
    <>
      {shown.map((company) => {
        const score = question.company_scores[company];
        const recency = question.recency[company];
        const title =
          score !== undefined
            ? `${company}: expected score ${Math.round(score)}/100, last reported in ${RECENCY[recency] ?? "the dataset"}`
            : `${company}: candidate interview report`;
        return (
          <span
            key={company}
            title={title}
            className={clsx(
              "inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[11px] font-medium ring-1 ring-inset",
              company === highlight ? "bg-ink-900 text-sand-50 ring-ink-900" : "bg-white text-ink-700 ring-sand-200",
            )}
          >
            {company}
            {recency === "30d" && <Flame className="size-3 text-accent" aria-label="reported in the last 30 days" />}
          </span>
        );
      })}
      {question.companies.length > max && <span className="text-[11px] text-ink-500">+{question.companies.length - max}</span>}
    </>
  );
}

export function QuestionRow({
  question,
  showTopic = true,
  showPick = false,
  showGfg = true,
  highlightCompany,
}: {
  question: PracticeQuestion;
  showTopic?: boolean;
  showPick?: boolean;
  showGfg?: boolean;
  highlightCompany?: string | null;
}) {
  const solve = useSolveQuestion();
  const notesId = useId();
  const [open, setOpen] = useState(false);
  const [notes, setNotes] = useState(question.solution);
  useEffect(() => setNotes(question.solution), [question.solution]);
  const score = question.score ?? question.expected;

  return (
    <li className="rounded-2xl px-2.5 py-3 ring-1 ring-transparent transition hover:bg-sand-50/80 hover:ring-sand-200" data-testid="question-row">
      <div className="flex items-start gap-3">
        <div className="pt-0.5">
          <Checkbox
            checked={question.solved}
            color={LEVEL_COLOR[question.difficulty]}
            label={question.solved ? `Mark "${question.title}" as unsolved` : `Mark "${question.title}" as solved`}
            onChange={(solved) => solve.mutate({ key: question.key, solved })}
          />
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex items-start justify-between gap-3">
            <a
              href={question.url}
              target="_blank"
              rel="noopener noreferrer"
              className={clsx(
                "group inline-flex min-w-0 items-start gap-1.5 text-[14px] leading-snug font-medium transition-colors",
                question.solved ? "text-ink-400 line-through decoration-sand-400" : "text-ink-900 hover:text-accent-strong",
              )}
            >
              <span className="[overflow-wrap:anywhere]">{question.title}</span>
              <ExternalLink aria-hidden="true" className="mt-0.5 size-3.5 shrink-0 text-ink-400 group-hover:text-accent-strong" />
            </a>
            {score !== null && score !== undefined && (
              <span title={SCORE_HELP} className="shrink-0 rounded-lg bg-accent-soft px-2 py-0.5 text-[11.5px] font-semibold text-accent-strong tabular">
                {Math.round(score)}
              </span>
            )}
          </div>
          <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
            {showPick && question.pick && (
              <Badge tone={question.pick === "expected" ? "accent" : "slate"}>{question.pick === "expected" ? "Highly expected" : "Previously asked"}</Badge>
            )}
            <DifficultyBadge level={question.difficulty} />
            <CompanyChips question={question} highlight={highlightCompany} />
            {question.premium && (
              <Badge tone="plum" className="!gap-1">
                <Lock className="size-3" /> Premium
              </Badge>
            )}
            {showTopic && <span className="max-w-[220px] truncate text-[11.5px] text-ink-500">{question.topic}</span>}
            <span className="text-[11.5px] text-ink-400">{question.origin === "report" ? "Interview report" : "Company-tagged"} · {question.site}</span>
            {showGfg && question.gfg_url && <GfgLink url={question.gfg_url} topic={question.topic} />}
            <button
              type="button"
              aria-expanded={open}
              onClick={() => setOpen((value) => !value)}
              className="inline-flex cursor-pointer items-center gap-1 rounded-md px-1.5 py-0.5 text-[11.5px] font-medium text-accent-strong hover:bg-accent-soft/60"
            >
              <NotebookPen className="size-3" />
              {question.prompt ? "Prompt & notes" : question.solution ? "Your notes" : "Add notes"}
            </button>
          </div>
          {open && (
            <div className="mt-3 space-y-2.5 rounded-xl bg-white p-3 ring-1 ring-sand-200">
              {question.prompt && <p className="text-[13px] leading-relaxed text-ink-800">{question.prompt}</p>}
              {question.hint && (
                <details className="text-[12.5px] text-ink-700">
                  <summary className="cursor-pointer font-medium text-accent-strong">Hint</summary>
                  <p className="mt-1">{question.hint}</p>
                </details>
              )}
              <p className="text-[11.5px] text-ink-500">
                {question.evidence}
                {question.tags.length > 0 && ` · ${question.tags.slice(0, 5).join(", ")}`}
              </p>
              <label htmlFor={notesId} className="block text-[12px] font-medium text-ink-700">
                Your solution notes (saved on this computer)
              </label>
              <textarea
                id={notesId}
                rows={3}
                maxLength={16000}
                className={clsx(inputClass, "resize-y text-[13px]")}
                placeholder="Approach, complexity, edge cases, mistakes…"
                value={notes}
                onChange={(event) => setNotes(event.target.value)}
              />
              <div className="flex justify-end">
                <Button
                  size="sm"
                  variant="primary"
                  disabled={notes === question.solution}
                  loading={solve.isPending && solve.variables?.solution !== undefined}
                  onClick={() => solve.mutate({ key: question.key, solution: notes }, { onSuccess: () => toast.success("Notes saved") })}
                >
                  Save notes
                </Button>
              </div>
            </div>
          )}
        </div>
      </div>
    </li>
  );
}

export function AssignmentGroups({ groups }: { groups: AssignmentGroup[] }) {
  return (
    <div className="space-y-4">
      {groups.map((group) => (
        <section key={group.topic_slug} aria-label={group.topic_name}>
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-dashed border-sand-200 px-1 pb-2">
            <h3 className="text-[13px] font-semibold text-ink-900">{group.topic_name}</h3>
            <span className="flex items-center gap-2">
              {group.gfg_url && <GfgLink url={group.gfg_url} topic={group.topic_name} label="GFG reading" />}
              <Link
                to={`/questions?view=topic&topic=${encodeURIComponent(group.topic_slug)}`}
                className="inline-flex items-center gap-1 text-[11.5px] font-medium text-accent-strong hover:underline"
              >
                More questions <ArrowRight className="size-3" />
              </Link>
            </span>
          </div>
          <ul className="-mx-1 mt-1 space-y-0.5">
            {group.questions.map((question) => (
              <QuestionRow key={question.key} question={question} showPick showTopic={!question.primary} showGfg={!question.primary} />
            ))}
          </ul>
        </section>
      ))}
    </div>
  );
}

export function OptionalLessonRow({ lesson }: { lesson: Pick<OptionalLesson, "id" | "title" | "minutes" | "done" | "links" | "gfg_url"> & { topic?: string } }) {
  const toggle = useOptionalLesson();
  const done = toggle.isPending && toggle.variables?.id === lesson.id ? toggle.variables.done : lesson.done;
  return (
    <li className="flex items-start gap-3 rounded-2xl px-2.5 py-2.5 transition hover:bg-sand-50/80" data-testid="optional-lesson">
      <div className="pt-0.5">
        <Checkbox
          checked={done}
          color="#5E8C61"
          label={done ? `Mark optional lesson "${lesson.title}" as not done` : `Complete optional lesson "${lesson.title}"`}
          onChange={(value) => toggle.mutate({ id: lesson.id, done: value })}
        />
      </div>
      <div className="min-w-0 flex-1">
        <p className={clsx("text-[13.5px] leading-snug font-medium", done ? "text-ink-400 line-through decoration-sand-400" : "text-ink-900")}>{lesson.title}</p>
        <div className="mt-1.5 flex flex-wrap items-center gap-1.5 text-[11.5px] text-ink-500">
          <span className="inline-flex items-center gap-1">
            <Clock className="size-3" /> {fmtMinutes(lesson.minutes, true)}
          </span>
          {lesson.topic && <span className="truncate">· {lesson.topic}</span>}
          {lesson.gfg_url && <GfgLink url={lesson.gfg_url} topic={lesson.topic ?? lesson.title} />}
          {lesson.links.slice(0, 2).map((link) => (
            <a key={link.url} href={link.url} target="_blank" rel="noopener noreferrer" className="inline-flex max-w-[180px] items-center gap-1 truncate text-accent-strong hover:underline">
              <ExternalLink className="size-3 shrink-0" />
              <span className="truncate">{link.site || link.title}</span>
            </a>
          ))}
        </div>
      </div>
    </li>
  );
}
