import { useRef } from "react";
import clsx from "clsx";
import { ArrowRight, ExternalLink, Flame, Lock, NotebookPen, Tag, X } from "lucide-react";
import { useEffect, useId, useState } from "react";
import { Link } from "react-router";
import { toast } from "sonner";

import { useSolveQuestion } from "../lib/queries";
import type { AssignmentGroup, Difficulty, PracticeQuestion } from "../lib/types";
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
  compact = false,
  showPick = false,
  showGfg = true,
  highlightCompany,
}: {
  question: PracticeQuestion;
  compact?: boolean;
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

  const dialog = useRef<HTMLDialogElement>(null);
  const scoreDialog = useRef<HTMLDialogElement>(null);
  const [noteMode, setNoteMode] = useState<"closed" | "hover" | "pinned">("closed");
  const [notePos, setNotePos] = useState<{ top: number; left: number; mobile: boolean }>({ top: 12, left: 12, mobile: false });
  const noteBtnRef = useRef<HTMLButtonElement>(null);
  const notePopRef = useRef<HTMLDivElement>(null);
  const leaveTimer = useRef<number>(0);
  const noteOpen = compact && noteMode !== "closed";

  const placePopover = () => {
    const btn = noteBtnRef.current;
    if (!btn) return;
    const mobile = window.innerWidth < 640;
    if (mobile) {
      setNotePos({ top: 0, left: 12, mobile: true });
      return;
    }
    const rect = btn.getBoundingClientRect();
    const popW = Math.min(380, window.innerWidth - 24);
    const estH = 310;
    const spaceBelow = window.innerHeight - rect.bottom - 12;
    const top = spaceBelow >= estH || rect.top < estH
      ? Math.max(12, Math.min(rect.bottom + 6, window.innerHeight - estH - 12))
      : Math.max(12, rect.top - estH - 6);
    const left = Math.max(12, Math.min(rect.right - popW, window.innerWidth - popW - 12));
    setNotePos({ top, left, mobile: false });
  };

  useEffect(() => {
    if (!noteOpen) return;
    placePopover();
    const onScrollOrResize = () => placePopover();
    const onDocPointerDown = (event: PointerEvent) => {
      const target = event.target as Node;
      if (noteBtnRef.current?.contains(target) || notePopRef.current?.contains(target)) return;
      setNoteMode("closed");
    };
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        window.clearTimeout(leaveTimer.current);
        setNoteMode("closed");
        noteBtnRef.current?.focus();
      }
    };
    window.addEventListener("resize", onScrollOrResize);
    window.addEventListener("scroll", onScrollOrResize, true);
    document.addEventListener("pointerdown", onDocPointerDown);
    window.addEventListener("keydown", onKeyDown);
    return () => {
      window.removeEventListener("resize", onScrollOrResize);
      window.removeEventListener("scroll", onScrollOrResize, true);
      document.removeEventListener("pointerdown", onDocPointerDown);
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [noteOpen]);

  const editor = (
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
                Your solution notes (private to your plan)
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
  );
  if (compact) {
    const hasNotes = Boolean(question.solution?.trim());

    const closeNotes = (restoreFocus = false) => {
      window.clearTimeout(leaveTimer.current);
      setNoteMode("closed");
      if (restoreFocus) noteBtnRef.current?.focus();
    };

    function reveal(button: HTMLButtonElement, view: "tags" | "notes" | "score") {
      closeNotes(false);
      const panel = view === "score" ? scoreDialog.current! : dialog.current!;
      setOpen(view === "notes");
      panel.showModal();
      const rect = button.getBoundingClientRect();
      panel.style.top = Math.max(12, Math.min(rect.bottom + 6, innerHeight - panel.offsetHeight - 12)) + "px";
      panel.style.left = Math.max(12, rect.right - panel.offsetWidth) + "px";
      panel.scrollTop = 0;
    }

    const startHoverOpen = (event: React.PointerEvent) => {
      window.clearTimeout(leaveTimer.current);
      if (event.pointerType === "mouse" && window.matchMedia("(hover:hover)").matches && noteMode === "closed") {
        placePopover();
        setNoteMode("hover");
      }
    };

    const scheduleHoverClose = () => {
      window.clearTimeout(leaveTimer.current);
      leaveTimer.current = window.setTimeout(() => {
        if (notePopRef.current?.contains(document.activeElement)) return;
        setNoteMode((curr) => (curr === "hover" ? "closed" : curr));
      }, 240);
    };

    return <li data-testid="question-row" className="flex min-w-0 items-center gap-1 border-b border-sand-100 py-1 text-xs sm:gap-3 sm:px-2">
      <Checkbox checked={question.solved} color={LEVEL_COLOR[question.difficulty]} label={`Mark "${question.title}" as ${question.solved ? "unsolved" : "solved"}`} onChange={solved=>solve.mutate({key:question.key,solved})}/>
      <a href={question.url} target="_blank" rel="noopener noreferrer" title={question.title} className={clsx("min-w-0 flex-1 truncate py-3 font-medium hover:text-accent-strong sm:text-sm",question.solved && "line-through")}>{question.premium && <Lock className="inline size-3" aria-label="Premium"/>} {question.title}</a>
      <DifficultyBadge level={question.difficulty}/>
      {score == null ? (
        <span className="w-8 shrink-0 text-center text-ink-400" title="Expected score unavailable">
          <span aria-hidden>—</span><span className="sr-only">Expected score unavailable</span>
        </span>
      ) : (
        <>
          <button type="button" title={SCORE_HELP} aria-haspopup="dialog"
            aria-label={`Expected score ${Math.round(score)} out of 100. How is it calculated?`}
            className="min-h-11 w-8 shrink-0 font-semibold text-accent-strong tabular"
            onClick={event => reveal(event.currentTarget, "score")}>
            <span className="rounded-md bg-accent-soft px-1 py-1">{Math.round(score)}</span>
          </button>
          <dialog ref={scoreDialog} aria-labelledby={notesId+"-score"} className="tags-panel"
            onClick={event => { if (event.target === event.currentTarget) event.currentTarget.close(); }}>
            <div className="space-y-3 p-5 text-sm">
              <button className="float-right size-11" aria-label="Close" onClick={() => scoreDialog.current?.close()}>✕</button>
              <h3 id={notesId+"-score"} className="font-display text-xl">Expected score · {Math.round(score)}/100</h3>
              <p className="font-medium [overflow-wrap:anywhere]">{question.title}</p>
              <p>{SCORE_HELP}</p>
              <p className="text-xs text-ink-600">The score ranks reported frequency. It doesn't predict the chance of getting this question.</p>
            </div>
          </dialog>
        </>
      )}
      <button
        type="button"
        title="Tags & question details"
        aria-label={`Tags & details for ${question.title}`}
        className="grid size-9 shrink-0 place-items-center rounded-lg text-ink-600 transition hover:bg-sand-100 hover:text-ink-900 sm:size-10"
        aria-haspopup="dialog"
        onClick={e => reveal(e.currentTarget, "tags")}
      >
        <Tag size={15} aria-hidden="true" />
      </button>
      <div
        className="relative shrink-0"
        onPointerEnter={startHoverOpen}
        onPointerLeave={scheduleHoverClose}
        onKeyDown={(e) => {
          if (e.key === "Escape" && noteOpen) {
            e.preventDefault();
            e.stopPropagation();
            closeNotes(true);
          }
        }}
        onBlur={(e) => {
          const next = e.relatedTarget as Node | null;
          if (next && e.currentTarget.contains(next)) return;
          if (noteMode === "hover" && !e.currentTarget.matches(":hover")) setNoteMode("closed");
        }}
      >
        <button
          ref={noteBtnRef}
          type="button"
          title={hasNotes ? "Private notes (saved)" : "Private notes"}
          aria-label={hasNotes ? `Private notes for ${question.title} (has saved notes)` : `Private notes for ${question.title}`}
          aria-expanded={noteOpen}
          aria-haspopup="dialog"
          onClick={() => {
            if (noteMode === "pinned") {
              closeNotes(false);
            } else {
              placePopover();
              setNoteMode("pinned");
            }
          }}
          className={clsx(
            "relative grid size-9 shrink-0 place-items-center rounded-lg transition hover:bg-sand-100 sm:size-10",
            noteOpen ? "bg-sand-100 text-accent-strong" : hasNotes ? "text-accent-strong" : "text-ink-600 hover:text-ink-900",
          )}
        >
          <NotebookPen size={16} aria-hidden="true" />
          {hasNotes && <span aria-hidden="true" className="absolute top-1.5 right-1.5 size-1.5 rounded-full bg-accent" />}
        </button>
        {noteOpen && (
          <div
            ref={notePopRef}
            role="dialog"
            aria-label={`Notes for ${question.title}`}
            onPointerEnter={() => window.clearTimeout(leaveTimer.current)}
            onPointerLeave={scheduleHoverClose}
            style={
              notePos.mobile
                ? { position: "fixed", left: 12, right: 12, bottom: 16, zIndex: 60 }
                : { position: "fixed", top: notePos.top, left: notePos.left, width: "min(380px, calc(100vw - 24px))", zIndex: 60 }
            }
            className="max-h-[70dvh] overflow-y-auto rounded-2xl border border-sand-200 bg-white p-4 text-left text-xs shadow-[var(--shadow-lift)]"
          >
            <div className="flex items-start justify-between gap-2">
              <div className="min-w-0">
                <p className="font-display text-[15px] leading-snug font-medium text-ink-900 [overflow-wrap:anywhere]">{question.title}</p>
                <p className="mt-0.5 text-[11px] text-ink-500">
                  {question.topic} · {noteMode === "pinned" ? "Pinned" : "Hover preview · click icon to pin"}
                </p>
              </div>
              <button
                type="button"
                aria-label="Close notes"
                onClick={() => closeNotes(true)}
                className="grid size-8 shrink-0 place-items-center rounded-lg text-ink-500 hover:bg-sand-100 hover:text-ink-900"
              >
                <X className="size-4" />
              </button>
            </div>
            {editor}
          </div>
        )}
      </div>
      <dialog ref={dialog} aria-labelledby={notesId+"-title"} className="tags-panel" onClick={e=>{if(e.target===e.currentTarget) dialog.current?.close()}}>
        <div className="space-y-3 p-5 text-sm [overflow-wrap:anywhere]">
          <button className="float-right size-11" aria-label="Close" onClick={()=>dialog.current?.close()}>✕</button>
          <h3 id={notesId+"-title"} className="font-display text-xl">{question.title}</h3>
          <div className="flex flex-wrap gap-2">{[question.difficulty,question.topic,question.category,...question.tags,question.site,question.premium == null ? "Access unknown" : question.premium ? "Premium":"Free",question.origin==="report"?"Interview report":"Company-tagged"].map((v,i)=><Badge key={i}>{v}</Badge>)}</div>
          {question.companies.map(c=><div key={c}>{c} · {question.company_scores[c] == null ? "—" : Math.round(question.company_scores[c])+"/100"} {RECENCY[question.recency[c]]}</div>)}
          <p>{question.evidence}</p>
          {question.gfg_url && <GfgLink url={question.gfg_url} topic={question.topic}/>}
          <button className="block min-h-11 text-accent-strong" aria-expanded={open} onClick={()=>setOpen(!open)}>Prompt, hints & private notes</button>
          {open && editor}
        </div>
      </dialog>
    </li>
  }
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
            <CompanyChips question={question} highlight={highlightCompany} max={Infinity} />
            {question.premium && (
              <Badge tone="plum" className="!gap-1">
                <Lock className="size-3" /> Premium
              </Badge>
            )}
            <Badge>{question.topic}</Badge>
            <Badge>{question.origin === "report" ? "Interview report" : "Company-tagged"}</Badge><Badge>{question.site}</Badge>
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
            editor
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
        <details key={group.topic_slug} aria-label={group.topic_name}>
          <summary className="cursor-pointer py-3 font-semibold">{group.topic_name} · {group.questions.filter(q=>q.solved).length}/{group.questions.length} solved</summary>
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
              <QuestionRow key={question.key} question={question} showPick  showGfg={!question.primary} />
            ))}
          </ul>
        </details>
      ))}
    </div>
  );
}
