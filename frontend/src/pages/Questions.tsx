import { Link } from "react-router";
import clsx from "clsx";
import { BookMarked, Building2, CheckCircle2, ChevronLeft, ChevronRight, Database, Layers3, Search, Terminal, X } from "lucide-react";
import { Fragment, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router";

import { QuestionRow, SCORE_HELP } from "../components/questions";
import { Button, Card, EmptyState, ErrorState, FadeIn, PageHeader, PageSkeleton, Segmented, Stat, inputClass } from "../components/ui";
import { fmtDate } from "../lib/format";
import { useQuestionBank } from "../lib/queries";
import type { QuestionSort } from "../lib/types";

const VIEWS: { value: QuestionSort; label: string }[] = [
  { value: "company", label: "Company-wise" },
  { value: "topic", label: "Topic-wise" },
  { value: "expected", label: "Highly expected" },
  { value: "difficulty", label: "By difficulty" },
];
const FILTERS = ["company", "topic", "category", "difficulty", "status", "origin", "free", "q"] as const;
const selectClass = clsx(inputClass, "!py-2 text-[13px]");

export default function Questions() {
  const [params, setParams] = useSearchParams();
  const view = (VIEWS.find((v) => v.value === params.get("view"))?.value ?? "company") as QuestionSort;
  const page = Math.max(1, Number(params.get("page")) || 1);
  const [search, setSearch] = useState(params.get("q") ?? "");

  const urlSearch = params.get("q") ?? "";
  useEffect(()=>setSearch(urlSearch),[urlSearch]);
  const apiParams = useMemo(() => {
    const query = new URLSearchParams({ sort: view, page: String(page), page_size: "40" });
    for (const key of FILTERS) {
      const value = params.get(key);
      if (value) query.set(key, value);
    }
    return query.toString();
  }, [params, view, page]);
  const { data, isLoading, error, refetch, isFetching } = useQuestionBank(apiParams);

  const update = (changes: Record<string, string | null>, keepPage = false) => {
    // Start from the live URL: two quick changes must not overwrite each other with a stale render.
    const next = new URLSearchParams(window.location.search);
    for (const [key, value] of Object.entries(changes)) {
      if (value) next.set(key, value);
      else next.delete(key);
    }
    if (!keepPage) next.delete("page");
    setParams(next, { replace: "q" in changes });
  };

  useEffect(() => {
    const timer = window.setTimeout(() => {
      if ((params.get("q") ?? "") !== search.trim()) update({ q: search.trim() || null });
    }, 300);
    return () => window.clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [search]);

  useEffect(() => {
    // A link from the optional track names its own topic; show the matching topic of your track.
    const applied = data?.applied;
    if (!applied) return;
    const changes: Record<string, string | null> = {};
    if (params.get("topic") && applied.topic && applied.topic !== params.get("topic")) changes.topic = applied.topic;
    if (params.get("category") && applied.category && applied.category !== params.get("category")) changes.category = applied.category;
    if (Object.keys(changes).length) update(changes, true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [data?.applied]);

  if (isLoading) return <PageSkeleton />;
  if (error || !data) return <ErrorState error={error} onRetry={() => refetch()} />;

  const company = params.get("company") ?? "";
  const active = FILTERS.filter((key) => params.get(key)).length;
  const first = data.total ? (data.page - 1) * data.page_size + 1 : 0;
  const last = Math.min(data.page * data.page_size, data.total);
  const topicsByCategory = data.facets.topics.reduce<Record<string, typeof data.facets.topics>>((acc, topic) => {
    (acc[topic.category] ??= []).push(topic);
    return acc;
  }, {});
  const unit = view === "company" && !company ? "company listings" : "questions";

  return (
    <div className="space-y-5 lg:space-y-6">
      <Link className="inline-block rounded-xl bg-accent-soft px-4 py-3 font-semibold text-accent-strong" to="/revision">Quick Revision · Patterns →</Link>
      <PageHeader
        eyebrow={
          <>
            <BookMarked className="size-3.5" /> Interview question bank
          </>
        }
        title="Previously asked FAANG questions"
        subtitle="Sort company-wise or topic-wise, see what is most frequently reported, and solve anything on any day. Ticking a question never changes your study plan."
      />

      <FadeIn>
        <div className="grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
          <Stat label="Questions" tone="slate" icon={<Layers3 className="size-4" />} value={data.stats.total.toLocaleString()} hint="DSA, CS core, design, AI & behavioral" />
          <Stat label="Solved" tone="sage" icon={<CheckCircle2 className="size-4" />} value={data.stats.solved} hint={`${data.stats.total ? Math.round((100 * data.stats.solved) / data.stats.total) : 0}% of the bank`} />
          <Stat label="Interview reports" tone="accent" icon={<Building2 className="size-4" />} value={data.stats.reports} hint="each links to its source" />
          <Stat
            label="Company-tagged"
            tone="amber"
            icon={<Database className="size-4" />}
            value={data.stats.tagged.toLocaleString()}
            hint={data.dataset.imported_at ? `updated ${fmtDate(data.dataset.imported_at, "MMM d, yyyy")}` : "not downloaded yet"}
          />
        </div>
      </FadeIn>

      {!data.dataset.installed && (
        <Card className="flex flex-wrap items-start gap-4 p-5">
          <span className="grid size-10 shrink-0 place-items-center rounded-xl bg-amber-soft text-amber">
            <Terminal className="size-5" />
          </span>
          <div className="min-w-0 flex-1 text-[13px] text-ink-700">
            <p className="font-semibold text-ink-900">Company-tagged problems aren't downloaded yet</p>
            <p className="mt-1">
              The 54 curated interview reports below work without it. To add thousands of FAANG company-tagged problems with frequency data, run this once from the
              project folder (start.sh and dev.sh also try it automatically):
            </p>
            <pre className="mt-2 overflow-x-auto rounded-lg bg-ink-900 p-2.5 text-[12px] text-sand-50">
              <code>{data.dataset.command}</code>
            </pre>
          </div>
        </Card>
      )}

      <Card className="space-y-4 p-4 sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="-mx-1 max-w-full overflow-x-auto px-1 whitespace-nowrap no-scrollbar">
            <Segmented value={view} onChange={(value) => update({ view: value === "company" ? null : value })} options={VIEWS} />
          </div>
          {active > 0 && (
            <Button size="sm" variant="ghost" icon={<X className="size-3.5" />} onClick={() => { setSearch(""); update(Object.fromEntries(FILTERS.map((k) => [k, null]))); }}>
              Clear {active} filter{active > 1 ? "s" : ""}
            </Button>
          )}
        </div>
        <div className="flex gap-2 overflow-x-auto pb-1 no-scrollbar" role="group" aria-label="Company">
          {[{ name: "", count: data.facets.companies.reduce((s, c) => s + c.count, 0) }, ...data.facets.companies].map((item) => {
            const selected = company === item.name;
            return (
              <button
                key={item.name || "all"}
                type="button"
                aria-pressed={selected}
                onClick={() => update({ company: item.name || null })}
                className={clsx(
                  "flex shrink-0 cursor-pointer items-center gap-2 rounded-xl px-3.5 py-1.5 text-[12.5px] font-medium ring-1 transition",
                  selected ? "bg-ink-900 text-sand-50 ring-ink-900" : "bg-white text-ink-700 ring-sand-200 hover:ring-sand-400",
                )}
              >
                {item.name || "All companies"}
                {item.name && <span className={clsx("tabular text-[11px]", selected ? "text-sand-300" : "text-ink-500")}>{item.count}</span>}
              </button>
            );
          })}
        </div>
        <div className="space-y-2">
          <label className="relative block">
            <span className="sr-only">Search questions</span>
            <Search className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-ink-400" />
            <input className={clsx(selectClass, "pl-9")} placeholder="Search title, topic or tag" value={search} maxLength={80} onChange={(e) => setSearch(e.target.value)} />
          </label>
          <div className="flex flex-wrap gap-2">{FILTERS.filter(k=>params.get(k)).map(k=><button className="rounded-xl bg-sand-100 p-2 text-xs [overflow-wrap:anywhere]" key={k} onClick={()=>update({[k]:null})}>{k} · {params.get(k)} ×</button>)}</div>
          <details><summary className="cursor-pointer py-3 text-sm font-medium">Advanced filters</summary>
          <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
          <select aria-label="Topic" className={selectClass} value={params.get("topic") ?? ""} onChange={(e) => update({ topic: e.target.value || null })}>
            <option value="">All topics</option>
            {Object.entries(topicsByCategory).map(([category, topics]) => (
              <optgroup key={category} label={category}>
                {topics.map((topic) => (
                  <option key={topic.slug} value={topic.slug}>
                    {topic.name} ({topic.count})
                  </option>
                ))}
              </optgroup>
            ))}
          </select>
          <select aria-label="Category" className={selectClass} value={params.get("category") ?? ""} onChange={(e) => update({ category: e.target.value || null })}>
            <option value="">All categories</option>
            {data.facets.categories.map((c) => (
              <option key={c.name} value={c.name}>
                {c.name} ({c.count})
              </option>
            ))}
          </select>
          <select aria-label="Difficulty" className={selectClass} value={params.get("difficulty") ?? ""} onChange={(e) => update({ difficulty: e.target.value || null })}>
            <option value="">Any difficulty</option>
            {data.facets.difficulties.map((d) => (
              <option key={d.name} value={d.name}>
                {d.name} ({d.count})
              </option>
            ))}
          </select>
          <select aria-label="Progress" className={selectClass} value={params.get("status") ?? ""} onChange={(e) => update({ status: e.target.value || null })}>
            <option value="">Solved and unsolved</option>
            <option value="unsolved">Unsolved only</option>
            <option value="solved">Solved only</option>
          </select>
          <select aria-label="Source" className={selectClass} value={params.get("origin") ?? ""} onChange={(e) => update({ origin: e.target.value || null })}>
            <option value="">All sources</option>
            <option value="report">Interview reports</option>
            <option value="tagged">Company-tagged problems</option>
          </select>
          <label className="flex cursor-pointer items-center gap-2 rounded-xl bg-white px-3.5 py-2 text-[13px] text-ink-700 ring-1 ring-sand-300">
            <input type="checkbox" className="size-4 accent-[var(--color-ink-900)]" checked={params.get("free") === "1"} onChange={(e) => update({ free: e.target.checked ? "1" : null })} />
            Free problems only
          </label></div></details>
        </div>
      </Card>

      <Card className={clsx("p-3 transition-opacity sm:p-4", isFetching && "opacity-70")}>
        <div className="flex flex-wrap items-center justify-between gap-2 px-2 pb-2 text-[12.5px] text-ink-500">
          <span aria-live="polite">
            {data.total ? `Showing ${first}–${last} of ${data.total.toLocaleString()} ${unit}` : "No matching questions"}
          </span>
          <span className="text-xs text-ink-600" title={SCORE_HELP}>
            Expected score 0–100 · A dash means no score is available
          </span>
        </div>
        {data.items.length === 0 ? (
          <EmptyState icon={<Search className="size-5" />} title="Nothing matches these filters" detail="Try another company, topic or difficulty." />
        ) : (
          <ul className="space-y-0.5">
            {data.items.map((question, index) => {
              const group = question.group ?? null;
              const startsGroup = group !== null && (index === 0 || data.items[index - 1].group !== group);
              return (
                <Fragment key={`${group ?? ""}-${question.key}`}>
                  {startsGroup && (
                    <li className={clsx("flex items-baseline justify-between gap-2 px-2 pb-1", index > 0 ? "pt-5" : "pt-1")}>
                      <h2 className="font-display text-[19px] font-medium tracking-tight text-ink-900">{group}</h2>
                      <span className="text-[12px] text-ink-500">{data.groups[group]?.toLocaleString()} questions</span>
                    </li>
                  )}
                  <QuestionRow question={question} highlightCompany={view === "company" ? group : company || null} compact />
                </Fragment>
              );
            })}
          </ul>
        )}
        {data.pages > 1 && (
          <nav aria-label="Pages" className="mt-3 flex items-center justify-between gap-3 border-t border-sand-200 px-2 pt-3">
            <Button size="sm" variant="secondary" icon={<ChevronLeft className="size-4" />} disabled={data.page <= 1} onClick={() => { update({ page: String(data.page - 1) }, true); window.scrollTo({ top: 0, behavior: "smooth" }); }}>
              Previous
            </Button>
            <span className="text-[12.5px] text-ink-600 tabular">
              Page {data.page} of {data.pages}
            </span>
            <Button size="sm" variant="secondary" disabled={data.page >= data.pages} onClick={() => { update({ page: String(data.page + 1) }, true); window.scrollTo({ top: 0, behavior: "smooth" }); }}>
              Next <ChevronRight className="size-4" />
            </Button>
          </nav>
        )}
      </Card>

      <p className="px-1 text-[12px] leading-relaxed text-ink-500">
        Interview reports are curated from published candidate experiences and link to their source; they make no frequency claim. Company tags and frequencies come
        from the community dataset{" "}
        <a href={data.dataset.source_url} target="_blank" rel="noopener noreferrer" className="font-medium text-accent-strong hover:underline">
          {data.dataset.source_name}
        </a>
        , downloaded to this PrepTrack server{data.dataset.imported_at ? ` on ${fmtDate(data.dataset.imported_at, "MMM d, yyyy")}` : ""}. {SCORE_HELP}
        {data.dataset.premium_checked ? " Premium marks LeetCode problems that need a paid account." : ""}
      </p>
    </div>
  );
}
