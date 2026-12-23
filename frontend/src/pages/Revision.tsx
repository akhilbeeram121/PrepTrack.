import clsx from "clsx";
import { Search, X } from "lucide-react";
import { useMemo, useState } from "react";
import { Link } from "react-router";
import { Card, ProgressBar, inputClass } from "../components/ui";
import { useRevisionBank } from "../lib/queries";
import { getFindMoreUrl } from "../lib/revisionLinks";
import sheet from "./sheet.json";

type Pattern = typeof sheet.topics[number]["patterns"][number];
type Row = Pattern["questions"][number];
type TaggedRow = { key: string; question: Row };

const source: { name: string; order: number; patterns: { order: number; name: string; questions: Row[] }[] }[] = sheet.topics;
const entryKey = (topicOrder: number, patternOrder: number, questionOrder: number) => `${topicOrder}-${patternOrder}-${questionOrder}`;

function LeetCodeIcon() {
  return (
    <svg viewBox="0 0 24 24" className="size-[18px]" aria-hidden="true">
      <path
        fill="#FFA116"
        d="M16.102 17.93l-2.697 2.607c-.466.467-1.111.662-1.823.662s-1.357-.195-1.824-.662l-4.332-4.363c-.467-.467-.702-1.15-.702-1.863s.235-1.357.702-1.824l4.319-4.38c.467-.467 1.125-.645 1.837-.645s1.357.195 1.823.662l2.697 2.606c.514.515 1.365.497 1.9-.038.535-.536.553-1.387.039-1.901l-2.609-2.636a5.055 5.055 0 0 0-2.445-1.337l2.467-2.503c.516-.514.498-1.366-.037-1.901-.535-.535-1.387-.552-1.902-.038l-10.1 10.101c-.981.982-1.494 2.337-1.494 3.835 0 1.498.513 2.895 1.494 3.875l4.347 4.361c.981.979 2.337 1.452 3.834 1.452s2.853-.512 3.835-1.494l2.609-2.637c.514-.514.496-1.365-.039-1.9s-1.386-.553-1.899-.039z"
      />
      <path
        className="fill-ink-900"
        d="M20.811 13.01H10.666c-.702 0-1.27.604-1.27 1.346s.568 1.346 1.27 1.346h10.145c.701 0 1.27-.604 1.27-1.346s-.569-1.346-1.27-1.346z"
      />
    </svg>
  );
}

function GfgIcon() {
  return (
    <svg viewBox="0 0 24 24" className="size-[18px]" aria-hidden="true">
      <path
        fill="#2F8D46"
        d="M21.45 14.315c-.143.28-.334.532-.565.745a3.691 3.691 0 0 1-1.104.695 4.51 4.51 0 0 1-3.116-.016 3.79 3.79 0 0 1-2.135-2.078 3.571 3.571 0 0 1-.13-.353h-4.8c-.035.12-.078.238-.13.353a3.79 3.79 0 0 1-2.135 2.078 4.51 4.51 0 0 1-3.116.016 3.69 3.69 0 0 1-1.104-.695 3.31 3.31 0 0 1-.565-.745 3.01 3.01 0 0 1-.336-1.458 3.24 3.24 0 0 1 .486-1.74 3.58 3.58 0 0 1 1.31-1.24 4.02 4.02 0 0 1 1.88-.445c.72 0 1.4.162 2.02.482a3.38 3.38 0 0 1 1.32 1.28l-1.51.9a1.86 1.86 0 0 0-.69-.69 2.08 2.08 0 0 0-1.08-.27 2.13 2.13 0 0 0-1.52.57 1.85 1.85 0 0 0-.59 1.4c0 .54.2 1 .59 1.38.4.38.9.57 1.52.57.58 0 1.05-.16 1.41-.49.36-.33.54-.77.54-1.33H5.5v-1.62h4.98v1.18h3.04v-1.18h4.98v1.62h-2.96c0 .56.18 1 .54 1.33.36.33.83.49 1.41.49.62 0 1.12-.19 1.52-.57.39-.38.59-.84.59-1.38a1.85 1.85 0 0 0-.59-1.4 2.13 2.13 0 0 0-1.52-.57c-.4 0-.76.09-1.08.27a1.86 1.86 0 0 0-.69.69l-1.51-.9a3.38 3.38 0 0 1 1.32-1.28 4.43 4.43 0 0 1 2.02-.482c.68 0 1.31.148 1.88.445a3.58 3.58 0 0 1 1.31 1.24 3.24 3.24 0 0 1 .486 1.74 3.01 3.01 0 0 1-.336 1.458z"
      />
    </svg>
  );
}

function YouTubeIcon() {
  return (
    <svg viewBox="0 0 24 24" className="size-[18px]" aria-hidden="true">
      <path
        fill="#FF0000"
        d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814z"
      />
      <path fill="#FFFFFF" d="M9.545 15.568V8.432L15.818 12l-6.273 3.568z" />
    </svg>
  );
}
const totalPatterns = source.reduce((sum, topic) => sum + topic.patterns.length, 0);
const allRows: TaggedRow[] = source.flatMap((t) =>
  t.patterns.flatMap((p) => p.questions.map((question) => ({ key: entryKey(t.order, p.order, question.order), question }))),
);

export default function Revision() {
  const bank = useRevisionBank();
  const normalize = (url: string) => url.replace(/\/$/, "");
  const solved = useMemo(() => new Set(bank.urls.map(normalize)), [bank.urls]);
  const linked = (q: Row) => [q.leetcode_url, q.geeksforgeeks_url].some((url) => url && solved.has(normalize(url)));

  const [search, setSearch] = useState("");
  const [topicFilter, setTopicFilter] = useState("all");
  const [patternFilter, setPatternFilter] = useState("all");
  const [done, setDone] = useState<Set<string>>(() => new Set());
  const [expanded, setExpanded] = useState<Set<string>>(() => new Set());

  const term = search.trim().toLowerCase();
  const hasFilter = Boolean(term || topicFilter !== "all" || patternFilter !== "all");
  const matches = (value: string) => !term || value.toLowerCase().includes(term);

  const selectedTopic = source.find((t) => String(t.order) === topicFilter);
  const patternOptions = useMemo(() => {
    const scope = selectedTopic ? [selectedTopic] : source;
    return scope.flatMap((t) =>
      t.patterns.map((p) => ({
        value: `${t.order}-${p.order}`,
        label: selectedTopic ? p.name : `${t.name} · ${p.name}`,
      })),
    );
  }, [selectedTopic]);

  const progress = (list: TaggedRow[]) => `${list.filter((item) => done.has(item.key)).length} / ${list.length}`;
  const reviewedCount = allRows.filter((item) => done.has(item.key)).length;
  const percent = allRows.length ? (reviewedCount / allRows.length) * 100 : 0;

  function toggle(set: Set<string>, key: string) {
    const next = new Set(set);
    if (!next.delete(key)) next.add(key);
    return next;
  }

  function clearFilters() {
    setSearch("");
    setTopicFilter("all");
    setPatternFilter("all");
    setExpanded(new Set());
  }

  function more(topic: string, pattern?: string) {
    return (
      <Link className="inline-block py-3 text-sm font-semibold text-accent-strong hover:underline" to={getFindMoreUrl(topic, pattern)}>
        Find more {pattern || topic} →
      </Link>
    );
  }

  const topics = source
    .filter((t) => topicFilter === "all" || String(t.order) === topicFilter)
    .map((t) => ({
      ...t,
      patterns: t.patterns
        .filter((p) => patternFilter === "all" || `${t.order}-${p.order}` === patternFilter)
        .map((p) => ({
          ...p,
          items: p.questions
            .filter((q) => matches([t.name, p.name, q.title, ...q.source_company_tags].join(" ")))
            .map((question) => ({ key: entryKey(t.order, p.order, question.order), question })),
        }))
        .filter((p) => p.items.length > 0),
    }))
    .filter((t) => t.patterns.length > 0);

  return (
    <div className="space-y-4">
      <Link to="/questions" className="text-sm text-accent-strong hover:underline">
        ← Back to Question Bank
      </Link>
      <div>
        <h1 className="font-display text-3xl">Quick Revision · Patterns</h1>
        <p className="mt-1 text-sm text-ink-700 tabular">
          {source.length} topics · {totalPatterns} patterns · {reviewedCount} / {allRows.length} reviewed this visit
        </p>
      </div>
      {bank.failed && (
        <p role="status" className="text-sm text-brick">
          Couldn't load all solved questions.{" "}
          <button type="button" className="cursor-pointer underline" onClick={() => bank.retry()}>
            Retry
          </button>
        </p>
      )}
      <div role="progressbar" aria-label="Revision progress" aria-valuemin={0} aria-valuemax={allRows.length} aria-valuenow={reviewedCount}>
        <ProgressBar value={percent} color="var(--color-accent)" height={8} animated={false} />
      </div>
      <p className="text-xs text-ink-600">
        From the{" "}
        <a className="underline" href={sheet.source_url} target="_blank" rel="noopener noreferrer">
          {sheet.source}
        </a>
        . Company labels are unverified. Review marks reset when leaving this page and do not affect your plan.
      </p>

      <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
        <div className="relative min-w-0 flex-1">
          <Search aria-hidden="true" className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-ink-400" />
          <input
            aria-label="Search revision"
            className={clsx(inputClass, "!pr-9 !pl-9 text-[13.5px]")}
            placeholder="Search questions, patterns, tags…"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setExpanded(new Set());
            }}
          />
          {search && (
            <button
              type="button"
              aria-label="Clear search"
              onClick={() => {
                setSearch("");
                setExpanded(new Set());
              }}
              className="absolute top-1/2 right-2 grid size-7 -translate-y-1/2 cursor-pointer place-items-center rounded-lg text-ink-500 hover:bg-sand-100 hover:text-ink-900"
            >
              <X className="size-3.5" />
            </button>
          )}
        </div>
        <div className="grid grid-cols-2 gap-2 sm:flex sm:shrink-0">
          <select
            aria-label="Filter by topic"
            className={clsx(inputClass, "min-w-0 text-[13px] sm:w-[195px]")}
            value={topicFilter}
            onChange={(e) => {
              setTopicFilter(e.target.value);
              setPatternFilter("all");
              setExpanded(new Set());
            }}
          >
            <option value="all">All topics</option>
            {source.map((t) => (
              <option key={t.order} value={String(t.order)}>
                {t.name}
              </option>
            ))}
          </select>
          <select
            aria-label="Filter by pattern"
            className={clsx(inputClass, "min-w-0 text-[13px] sm:w-[195px]")}
            value={patternFilter}
            onChange={(e) => {
              setPatternFilter(e.target.value);
              setExpanded(new Set());
            }}
          >
            <option value="all">All patterns</option>
            {patternOptions.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>
        {hasFilter && (
          <button
            type="button"
            onClick={clearFilters}
            className="inline-flex shrink-0 cursor-pointer items-center justify-center gap-1 rounded-xl px-3 py-2 text-xs font-medium text-ink-600 hover:bg-sand-100 hover:text-ink-900"
          >
            <X className="size-3.5" /> Clear
          </button>
        )}
      </div>

      {!topics.length && <p className="py-6 text-center text-sm text-ink-600">No matching questions.</p>}
      <div className="space-y-4" data-testid="revision-topics">
        {topics.map((t) => {
          const key = String(t.order);
          const visible = hasFilter !== expanded.has(key);
          const topicItems = t.patterns.flatMap((p) => p.items);
          return (
            <Card key={key} className="px-4">
              <button
                type="button"
                className="flex w-full cursor-pointer items-center justify-between gap-2 py-4 text-left font-semibold"
                aria-expanded={visible}
                onClick={() => setExpanded(toggle(expanded, key))}
              >
                <span>{t.name}</span>
                <span className="shrink-0 text-xs font-medium text-ink-600 tabular">
                  {progress(topicItems)} {visible ? "−" : "+"}
                </span>
              </button>
              {visible && (
                <>
                  {t.patterns.map((p) => {
                    const pk = `${key}-${p.order}`;
                    const open = hasFilter !== expanded.has(pk);
                    return (
                      <section key={pk} className="border-t border-sand-200 pl-2">
                        <button
                          type="button"
                          className="flex w-full cursor-pointer justify-between gap-2 py-3 text-left text-sm font-medium"
                          aria-expanded={open}
                          onClick={() => setExpanded(toggle(expanded, pk))}
                        >
                          <span>{p.name}</span>
                          <span className="shrink-0 text-xs text-ink-600 tabular">
                            {progress(p.items)} {open ? "−" : "+"}
                          </span>
                        </button>
                        {open && (
                          <>
                            {p.items.map(({ key: qk, question: q }) => (
                              <div key={qk} className="flex flex-wrap items-center gap-2 border-t border-sand-100 py-2 text-xs">
                                <input
                                  className="size-5 shrink-0 cursor-pointer accent-[var(--color-accent)]"
                                  type="checkbox"
                                  aria-label={`Reviewed ${q.title}`}
                                  checked={done.has(qk)}
                                  onChange={() => setDone(toggle(done, qk))}
                                />
                                <details className="min-w-0 flex-1 basis-36">
                                  <summary className="cursor-pointer py-2 font-medium">
                                    {q.title}
                                    {linked(q) && <span className="text-sage"> · Solved in bank</span>}
                                  </summary>
                                  <span className="block pb-1 text-ink-600">{q.source_company_tags.join(", ") || "No company labels"}</span>
                                </details>
                                <span className="shrink-0 text-ink-600">{q.difficulty}</span>
                                <span className="flex shrink-0 items-center gap-1">
                                  {q.leetcode_url && (
                                    <a
                                      href={q.leetcode_url}
                                      target="_blank"
                                      rel="noopener noreferrer"
                                      title="LeetCode"
                                      aria-label={`LeetCode: ${q.title}`}
                                      className="grid size-8 place-items-center rounded-lg transition hover:bg-sand-100"
                                    >
                                      <LeetCodeIcon />
                                    </a>
                                  )}
                                  {q.geeksforgeeks_url && (
                                    <a
                                      href={q.geeksforgeeks_url}
                                      target="_blank"
                                      rel="noopener noreferrer"
                                      title="GeeksforGeeks"
                                      aria-label={`GeeksforGeeks: ${q.title}`}
                                      className="grid size-8 place-items-center rounded-lg transition hover:bg-sand-100"
                                    >
                                      <GfgIcon />
                                    </a>
                                  )}
                                  {q.walkthrough_url && (
                                    <a
                                      href={q.walkthrough_url}
                                      target="_blank"
                                      rel="noopener noreferrer"
                                      title="YouTube walkthrough"
                                      aria-label={`YouTube walkthrough: ${q.title}`}
                                      className="grid size-8 place-items-center rounded-lg transition hover:bg-sand-100"
                                    >
                                      <YouTubeIcon />
                                    </a>
                                  )}
                                </span>
                              </div>
                            ))}
                            {more(t.name, p.name)}
                          </>
                        )}
                      </section>
                    );
                  })}
                  {more(t.name)}
                </>
              )}
            </Card>
          );
        })}
      </div>
      <footer className="border-t border-sand-200/70 pt-4 pb-2 text-center text-xs text-ink-500">
        All credit for this DSA question sheet goes to{" "}
        <a
          href="https://risingbrain.org/sheet/pattern-wise-sheet"
          target="_blank"
          rel="noopener noreferrer"
          className="font-medium text-accent-strong underline underline-offset-2 hover:text-ink-900"
        >
          RisingBrain
        </a>
        .
      </footer>
    </div>
  );
}
