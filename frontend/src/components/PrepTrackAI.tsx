import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import clsx from "clsx";
import { BookOpen, Cloud, ExternalLink, KeyRound, Laptop, MessageCircle, RefreshCw, Send, ShieldCheck, SlidersHorizontal, Sparkles, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";

import { api } from "../lib/api";
import { errorMessage } from "../lib/queries";
import type { AIConfig, AIMode, AIProbe, AIStatus, LinkItem } from "../lib/types";
import { TutorLauncher } from "./TutorLauncher";
import { Button, inputClass } from "./ui";

type Resource = LinkItem & { kind: string; author?: string };
type Library = { topics: { name: string; summary: string }[]; resources: Resource[] };
type Reply = Library & { answer: string | null; status: AIStatus };
type SearchResult = Library & { online_resources: Resource[]; notice: string };
type Turn = { id: number; question: string; reply?: Reply; error?: string };
type Panel = "ask" | "links" | "settings";
type Draft = { mode: AIMode; provider: string; ollama: string; model: string };
const STATUS = ["tutor", "status"];
const CONFIG = ["tutor", "config"];
const EXAMPLES = ["Explain sliding windows with a worked example.", "When should I use a LEFT JOIN instead of an INNER JOIN?"];

function Resources({ items }: { items: Resource[] }) {
  return (
    <ul className="mt-2 space-y-1.5">
      {items.map((item) => (
        <li key={item.url}>
          <a href={item.url} target="_blank" rel="noopener noreferrer" className="flex items-center justify-between gap-3 rounded-xl border border-sand-200 bg-white px-3 py-2 hover:border-accent">
            <span className="min-w-0">
              <span className="block text-[11px] text-ink-600">{item.kind} · {item.site}{item.author && ` · ${item.author}`}</span>
              <span className="block text-[13px] leading-snug font-medium text-ink-900">{item.title}</span>
            </span>
            <ExternalLink aria-hidden="true" className="size-3.5 shrink-0 text-accent-strong" />
          </a>
        </li>
      ))}
    </ul>
  );
}

function Answer({ text }: { text: string }) {
  // All model output is inert text, including HTML and URLs. Only the source list makes links.
  return <div className="space-y-3 text-sm leading-relaxed text-ink-800">{text.split("```").map((part, i) => {
    if (!part.trim()) return null;
    if (i % 2) return <pre key={i} className="overflow-x-auto rounded-xl bg-ink-900 p-3 text-xs text-sand-50"><code>{part.replace(/^[\w+-]*\n/, "").trimEnd()}</code></pre>;
    return <p key={i} className="whitespace-pre-wrap [overflow-wrap:anywhere]">{part.trim().split(/(\*\*[^*\n]+\*\*)/g).map((s, j) => s.startsWith("**") && s.endsWith("**") ? <strong key={j}>{s.slice(2, -2)}</strong> : s)}</p>;
  })}</div>;
}

function Setup({ model }: { model: string }) {
  // Do not turn arbitrary config text into a suggested shell command.
  const safeModel = /^[\w][\w./:-]*$/.test(model) && !model.toLowerCase().includes("cloud") ? model : "qwen2.5:3b";
  return <details className="mt-1.5 text-xs text-ink-700">
    <summary className="cursor-pointer font-medium text-accent-strong">Set up local answers with Ollama</summary>
    <p className="mt-2"><a href="https://ollama.com/download" target="_blank" rel="noopener noreferrer" className="underline">Install Ollama</a>. If it isn't running, start it in a terminal:</p>
    <pre className="my-1 overflow-x-auto rounded-lg bg-white p-2"><code>OLLAMA_NO_CLOUD=1 OLLAMA_HOST=127.0.0.1:11434 ollama serve</code></pre>
    <p>In another terminal, download the model once:</p>
    <pre className="my-1 overflow-x-auto rounded-lg bg-white p-2"><code>ollama pull {safeModel}</code></pre>
    <p>Then check the connection. Ollama is free and keeps every question on this computer.</p>
  </details>;
}

function fromConfig(config: AIConfig): Draft {
  return { mode: config.mode, provider: config.provider, ollama: config.ollama_model, model: config.providers.find((p) => p.id === config.provider)?.model ?? "" };
}

function ModeCard({ active, icon, title, detail, onSelect }: { active: boolean; icon: React.ReactNode; title: string; detail: string; onSelect: () => void }) {
  return (
    <button type="button" role="radio" aria-checked={active} onClick={onSelect}
      className={clsx("flex w-full cursor-pointer items-start gap-3 rounded-2xl p-3 text-left ring-1 transition", active ? "bg-ink-900 text-sand-50 ring-ink-900" : "bg-white text-ink-800 ring-sand-200 hover:ring-sand-400")}>
      <span className={clsx("grid size-8 shrink-0 place-items-center rounded-xl", active ? "bg-white/10 text-accent-soft" : "bg-sand-100 text-ink-700")}>{icon}</span>
      <span className="min-w-0">
        <span className="block text-[13px] font-semibold">{title}</span>
        <span className={clsx("mt-0.5 block text-[11.5px] leading-snug", active ? "text-sand-300" : "text-ink-600")}>{detail}</span>
      </span>
    </button>
  );
}

function AISettings() {
  const client = useQueryClient();
  const config = useQuery({ queryKey: CONFIG, queryFn: () => api.get<AIConfig>("/tutor/config/"), retry: false });
  const [draft, setDraft] = useState<Draft | null>(null);
  const [key, setKey] = useState("");
  const [models, setModels] = useState<string[]>([]);
  const [result, setResult] = useState<{ ok: boolean; detail: string } | null>(null);
  useEffect(() => {
    if (config.data && !draft) setDraft(fromConfig(config.data));
  }, [config.data, draft]);

  const applied = (next: AIConfig, refreshStatus = true) => {
    client.setQueryData(CONFIG, next);
    if (refreshStatus) client.invalidateQueries({ queryKey: STATUS });
    setDraft(fromConfig(next));
    setKey("");
  };
  const test = useMutation({
    mutationFn: () => api.post<AIProbe>("/tutor/test/"),
    onSuccess: (probe) => {
      // Keep the real result: a plain status check never contacts the provider.
      applied(probe.config, false);
      client.setQueryData(STATUS, probe.status);
      if (probe.models.length) setModels(probe.models);
      setResult({ ok: probe.ok, detail: probe.status.detail });
    },
    onError: (error) => setResult({ ok: false, detail: errorMessage(error) }),
  });
  const save = useMutation({
    mutationFn: (body: Record<string, unknown>) => api.patch<AIConfig>("/tutor/config/", body),
    onSuccess: (next, body) => {
      // A new key is checked right away (and a current model picked if none is set).
      const testing = Boolean(body.api_key);
      applied(next, !testing);
      setResult(null);
      toast.success(body.remove_key ? "API key removed from this computer" : "PrepTrack AI settings saved");
      if (testing) test.mutate();
    },
    onError: (error) => toast.error(errorMessage(error)),
  });
  const list = useMutation({
    mutationFn: (body: { mode: AIMode; provider: string }) => api.post<{ models: string[]; detail: string }>("/tutor/models/", body),
    onSuccess: (reply) => {
      setModels(reply.models);
      if (reply.detail) setResult({ ok: false, detail: reply.detail });
      else if (!reply.models.length) setResult({ ok: false, detail: "No chat models were found." });
    },
    onError: (error) => setResult({ ok: false, detail: errorMessage(error) }),
  });

  if (config.isError) return <p role="alert" className="text-sm text-brick">{errorMessage(config.error)}</p>;
  if (!config.data || !draft) return <p role="status" className="text-sm text-ink-600">Loading settings…</p>;
  const saved = fromConfig(config.data);
  const provider = config.data.providers.find((p) => p.id === draft.provider) ?? config.data.providers[0];
  const dirty = key.trim() !== "" || draft.mode !== saved.mode || (draft.mode === "ollama" ? draft.ollama.trim() !== saved.ollama : draft.provider !== saved.provider || draft.model.trim() !== (config.data.providers.find((p) => p.id === draft.provider)?.model ?? ""));
  const body = draft.mode === "ollama"
    ? { mode: "ollama", ollama_model: draft.ollama.trim() }
    : { mode: "api", provider: draft.provider, model: draft.model.trim(), ...(key.trim() ? { api_key: key.trim() } : {}) };

  return (
    <div className="space-y-4">
      <div role="radiogroup" aria-label="How PrepTrack AI answers" className="grid gap-2">
        <ModeCard active={draft.mode === "ollama"} icon={<Laptop className="size-4" />} title="Local (Ollama)" detail="Free, private and offline. Needs Ollama and a downloaded model on this computer."
          onSelect={() => { setDraft({ ...draft, mode: "ollama" }); setModels([]); setResult(null); }} />
        <ModeCard active={draft.mode === "api"} icon={<Cloud className="size-4" />} title="Your API key" detail="Gemini, Groq or OpenRouter (free tiers), OpenAI or Claude. No Ollama needed."
          onSelect={() => { setDraft({ ...draft, mode: "api" }); setModels([]); setResult(null); }} />
      </div>

      {draft.mode === "ollama" ? (
        <div className="space-y-2 rounded-2xl border border-sand-200 bg-white p-3">
          <label htmlFor="prep-ai-ollama-model" className="block text-[12.5px] font-medium text-ink-700">Local model</label>
          <div className="flex gap-2">
            <input id="prep-ai-ollama-model" list="prep-ai-model-options" className={inputClass} maxLength={120} value={draft.ollama} spellCheck={false}
              onChange={(e) => setDraft({ ...draft, ollama: e.target.value })} placeholder="qwen2.5:3b" />
            <Button type="button" size="md" variant="secondary" loading={list.isPending} onClick={() => list.mutate({ mode: "ollama", provider: draft.provider })}>Installed</Button>
          </div>
          <p className="text-[11.5px] text-ink-600">Any installed chat model works, e.g. qwen2.5:3b or llama3.2:3b. Cloud models are refused.</p>
          <Setup model={draft.ollama} />
        </div>
      ) : (
        <div className="space-y-3 rounded-2xl border border-sand-200 bg-white p-3">
          <div>
            <label htmlFor="prep-ai-provider" className="block text-[12.5px] font-medium text-ink-700">Provider</label>
            <select id="prep-ai-provider" className={clsx(inputClass, "mt-1")} value={draft.provider}
              onChange={(e) => {
                const next = config.data?.providers.find((p) => p.id === e.target.value);
                setDraft({ ...draft, provider: e.target.value, model: next?.model ?? "" });
                setKey(""); setModels([]); setResult(null);
              }}>
              {config.data.providers.map((p) => <option key={p.id} value={p.id}>{p.label} · {p.cost}{p.has_key ? " · key saved" : ""}</option>)}
            </select>
          </div>
          <div>
            <div className="flex items-baseline justify-between gap-2">
              <label htmlFor="prep-ai-key" className="text-[12.5px] font-medium text-ink-700">API key</label>
              <a href={provider.key_url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-[11.5px] font-medium text-accent-strong hover:underline">
                Get a {provider.label} key <ExternalLink className="size-3" />
              </a>
            </div>
            <div className="relative mt-1">
              <KeyRound className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-ink-400" />
              <input id="prep-ai-key" type="password" autoComplete="off" spellCheck={false} maxLength={512} className={clsx(inputClass, "pl-9")} value={key}
                onChange={(e) => setKey(e.target.value)} placeholder={provider.has_key ? `Saved key ${provider.key_hint} · paste a new one to replace it` : "Paste your API key"} />
            </div>
            {provider.key_source === "environment" && <p className="mt-1 text-[11.5px] text-ink-600">Using the key from the PREPTRACK_AI_API_KEY environment variable.</p>}
            {provider.has_key && provider.key_source === "saved" && (
              <button type="button" className="mt-1 cursor-pointer text-[11.5px] font-medium text-brick hover:underline" disabled={save.isPending}
                onClick={() => save.mutate({ provider: draft.provider, remove_key: true })}>Remove saved key</button>
            )}
          </div>
          <div>
            <label htmlFor="prep-ai-model" className="block text-[12.5px] font-medium text-ink-700">Model</label>
            <div className="mt-1 flex gap-2">
              <input id="prep-ai-model" list="prep-ai-model-options" className={inputClass} maxLength={160} spellCheck={false} value={draft.model}
                onChange={(e) => setDraft({ ...draft, model: e.target.value })} placeholder={`Automatic (e.g. ${provider.default_model})`} />
              <Button type="button" size="md" variant="secondary" disabled={!provider.has_key} title={provider.has_key ? "Load the models your key can use" : "Save your key first"}
                loading={list.isPending} onClick={() => list.mutate({ mode: "api", provider: draft.provider })}>Load</Button>
            </div>
            <p className="mt-1 text-[11.5px] text-ink-600">Leave it empty and Test connection picks a current model for you{draft.provider === "openrouter" ? " (free models only)" : ""}.</p>
          </div>
        </div>
      )}
      <datalist id="prep-ai-model-options">{models.map((m) => <option key={m} value={m} />)}</datalist>

      <div className="flex flex-wrap gap-2">
        <Button type="button" size="sm" variant="primary" disabled={!dirty} loading={save.isPending && !("remove_key" in (save.variables ?? {}))} onClick={() => save.mutate(body)}>Save settings</Button>
        <Button type="button" size="sm" variant="secondary" disabled={dirty} title={dirty ? "Save your changes first" : undefined} loading={test.isPending} onClick={() => test.mutate()}>Test connection</Button>
      </div>
      {result && <p role="status" className={clsx("rounded-xl p-2.5 text-xs", result.ok ? "bg-sage-soft text-ink-800" : "bg-brick-soft text-ink-800")}>{result.detail}</p>}

      <div className="flex gap-2.5 rounded-2xl bg-sand-100 p-3 text-[11.5px] leading-relaxed text-ink-700">
        <ShieldCheck aria-hidden="true" className="mt-0.5 size-4 shrink-0 text-sage" />
        {draft.mode === "ollama" ? (
          <p>Local mode keeps questions and answers on this computer. PrepTrack only talks to Ollama at 127.0.0.1.</p>
        ) : (
          <p>
            When you ask something, the PrepTrack server sends your question, your last few chat turns and matching roadmap topic summaries to {provider.label} over
            HTTPS. Your plan, progress and notes are never sent. The key is stored only in <code className="rounded bg-white px-1">{config.data.storage}</code> with
            owner-only permissions and is never shown again. Paid providers bill your own account.
          </p>
        )}
      </div>
    </div>
  );
}

export default function PrepTrackAI() {
  const dialog = useRef<HTMLDialogElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const composer = useRef<HTMLTextAreaElement>(null);
  const scroll = useRef<HTMLDivElement>(null);
  const latest = useRef<HTMLElement>(null);
  const sequence = useRef(0);
  const [open, setOpen] = useState(false);
  const [left, setLeft] = useState(false);
  const [panel, setPanel] = useState<Panel>("ask");
  const [draft, setDraft] = useState("");
  const [keywords, setKeywords] = useState("");
  const [turns, setTurns] = useState<Turn[]>([]);
  const client = useQueryClient();
  const status = useQuery({ queryKey: STATUS, queryFn: () => api.get<AIStatus>("/tutor/status/"), enabled: open, retry: false, staleTime: 15_000 });
  const ask = useMutation({
    mutationFn: ({ question, history }: { id: number; question: string; history: { role: string; content: string }[] }) => api.post<Reply>("/tutor/ask/", { question, history }),
    onSuccess: (reply, { id }) => {
      client.setQueryData(STATUS, reply.status);
      setTurns((old) => old.map((t) => t.id === id ? { ...t, reply } : t));
    },
    onError: (error, { id, question }) => {
      setTurns((old) => old.map((t) => t.id === id ? { ...t, error: error.message } : t));
      setDraft((old) => old || question);
    },
  });
  const lookup = useMutation({ mutationFn: (input: { query: string; online: boolean }) => api.post<SearchResult>("/tutor/links/", input) });
  const mode = status.data?.mode ?? "ollama";
  const source = status.data?.provider_label ?? "Ollama";

  function send(value: string) {
    const question = value.trim();
    if (!question || ask.isPending) return;
    const history = turns.slice(-3).flatMap((t) => [
      { role: "user", content: t.question.slice(0, 1600) },
      ...(t.reply?.answer ? [{ role: "assistant", content: t.reply.answer.slice(0, 1600) }] : []),
    ]);
    const id = ++sequence.current;
    setTurns((old) => [...old, { id, question }]);
    setDraft("");
    ask.mutate({ id, question, history });
  }
  function more(topic: string) {
    setKeywords(topic); setPanel("links");
    if (topic) lookup.mutate({ query: topic, online: false });
    else lookup.reset();
  }
  useEffect(() => {
    if (open && panel === "ask" && latest.current && scroll.current) scroll.current.scrollTop = latest.current.offsetTop;
  }, [turns, panel, open]);

  return <>
    <TutorLauncher open={open} onOpen={(dockLeft) => {
      setLeft(dockLeft); setOpen(true); dialog.current?.showModal(); heading.current?.focus();
    }} />
    <dialog ref={dialog} id="prep-ai-panel" aria-labelledby="prep-ai-title" onClose={() => setOpen(false)}
      className={`fixed inset-auto right-3 bottom-3 m-0 h-[min(680px,calc(100dvh-24px))] w-[min(448px,calc(100%-24px))] max-w-none flex-col overflow-hidden rounded-3xl border border-sand-200 bg-canvas p-0 text-ink-900 shadow-[var(--shadow-lift)] open:flex backdrop:bg-ink-900/25 ${left ? "sm:right-auto sm:left-4" : "sm:right-4"}`}>
      <header className="flex shrink-0 items-center gap-3 border-b border-sand-200 bg-white px-4 py-3">
        <span className="grid size-10 shrink-0 place-items-center rounded-full bg-ink-900 text-accent-soft"><Sparkles aria-hidden="true" className="size-5" /></span>
        <div className="min-w-0 flex-1">
          <h2 ref={heading} tabIndex={-1} id="prep-ai-title" className="font-display text-xl font-medium">PrepTrack AI</h2>
          <p className="truncate text-xs text-ink-600">{mode === "api" ? `Interview tutor · ${source} with your key` : "Your local interview tutor"}</p>
        </div>
        <Button size="icon" variant="ghost" aria-label="Close PrepTrack AI" onClick={() => dialog.current?.close()}><X className="size-4" /></Button>
      </header>
      <div className="flex shrink-0 gap-1 border-b border-sand-200 bg-white px-4 py-2" role="group" aria-label="Tutor mode">
        <Button size="sm" variant={panel === "ask" ? "primary" : "ghost"} aria-pressed={panel === "ask"} onClick={() => setPanel("ask")} icon={<MessageCircle className="size-3.5" />}>Ask a doubt</Button>
        <Button size="sm" variant={panel === "links" ? "primary" : "ghost"} aria-pressed={panel === "links"} onClick={() => setPanel("links")} icon={<BookOpen className="size-3.5" />}>Find resources</Button>
        <Button size="sm" variant={panel === "settings" ? "primary" : "ghost"} aria-pressed={panel === "settings"} aria-label="AI settings" onClick={() => setPanel("settings")} icon={<SlidersHorizontal className="size-3.5" />}><span className="hidden min-[400px]:inline">Settings</span></Button>
      </div>
      {panel === "ask" ? <>
        <div ref={scroll} className="relative min-h-0 flex-1 overflow-y-auto overscroll-contain px-4 py-3 scrollbar-thin">
          <div className="mb-4 rounded-xl bg-sand-100 px-3 py-2">
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs text-ink-700" role="status">{status.data?.state === "ready" ? status.data.label : status.data?.detail ?? (status.isError ? "Cannot check PrepTrack AI." : "Checking PrepTrack AI…")}</span>
              <Button size="icon" variant="ghost" aria-label="Check AI connection" title="Check AI connection" loading={status.isFetching} onClick={() => status.refetch()}><RefreshCw className="size-3.5" /></Button>
            </div>
            {status.data && status.data.state !== "ready" && <>
              {status.data.mode === "ollama" && <Setup model={status.data.model} />}
              <button type="button" className="mt-1.5 cursor-pointer text-xs font-semibold text-accent-strong underline" onClick={() => setPanel("settings")}>
                {status.data.mode === "ollama" ? "No Ollama? Use your own API key instead" : "Open AI settings"}
              </button>
            </>}
          </div>
          {!turns.length && <div className="space-y-2">
            <p className="text-sm text-ink-700">Ask for an explanation, a worked example, or an interview follow-up. Try:</p>
            {EXAMPLES.map((q) => <button key={q} type="button" onClick={() => send(q)} className="block w-full cursor-pointer rounded-xl border border-sand-200 bg-white px-3 py-2 text-left text-[13px] hover:border-accent">{q}</button>)}
            <p className="text-xs text-ink-600">Chat clears on reload and is not stored. Resource search works without any AI model.</p>
          </div>}
          <div className="space-y-4" aria-live="polite" aria-relevant="additions text">
            {turns.map((turn, i) => <article key={turn.id} ref={i === turns.length - 1 ? latest : undefined} className="space-y-3">
              <div className="ml-5 rounded-2xl rounded-tr-sm bg-ink-900 px-3.5 py-2.5 text-sm whitespace-pre-wrap text-sand-50 [overflow-wrap:anywhere]">{turn.question}</div>
              {turn.reply ? <div className="space-y-3">
                {turn.reply.answer ? <Answer text={turn.reply.answer} /> : <div className="rounded-xl border border-sand-200 bg-white p-3 text-sm text-ink-700">
                  <strong>No AI answer yet.</strong> {turn.reply.status.detail}
                  {turn.reply.topics[0] && <p className="mt-1.5"><strong>From your roadmap:</strong> {turn.reply.topics[0].summary}</p>}
                  <button type="button" disabled={ask.isPending} className="mt-2 cursor-pointer text-xs font-semibold text-accent-strong underline" onClick={() => send(turn.question)}>Try this question again</button>
                </div>}
                {turn.reply.resources.length > 0 && <div><p className="label-caps">Related reading & practice</p><Resources items={turn.reply.resources} /></div>}
                <Button size="sm" variant="secondary" onClick={() => more(turn.reply?.topics[0]?.name ?? "")} icon={<BookOpen className="size-3.5" />}>Explore more links</Button>
              </div> : <p className="text-sm text-ink-600" role="status">{turn.error ?? (mode === "api" ? `Asking ${source}… You can close this panel while it works.` : "Asking Ollama locally… You can close this panel while it works.")}</p>}
            </article>)}
          </div>
        </div>
        <form className="shrink-0 border-t border-sand-200 bg-white p-3" onSubmit={(e) => { e.preventDefault(); send(draft); }}>
          <label htmlFor="prep-ai-question" className="sr-only">Your interview question</label>
          <textarea ref={composer} id="prep-ai-question" className={`${inputClass} resize-none`} rows={2} maxLength={2400} placeholder="Ask about a topic or follow up…" value={draft} onChange={(e) => setDraft(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); send(draft); } }} />
          <div className="mt-2 flex items-center justify-between gap-2">
            {turns.length > 0 ? <Button type="button" size="sm" variant="ghost" disabled={ask.isPending} onClick={() => { setTurns([]); setDraft(""); ask.reset(); composer.current?.focus(); }}>Clear chat</Button> : <span className="text-xs text-ink-600">Shift + Enter for a new line</span>}
            <Button type="submit" size="sm" variant="primary" disabled={!draft.trim() || ask.isPending} loading={ask.isPending} icon={<Send className="size-3.5" />}>Send</Button>
          </div>
        </form>
      </> : panel === "links" ? <div className="min-h-0 flex-1 space-y-4 overflow-y-auto overscroll-contain p-4 scrollbar-thin">
        <form className="space-y-2" onSubmit={(e) => { e.preventDefault(); if (keywords.trim()) lookup.mutate({ query: keywords.trim(), online: false }); }}>
          <label htmlFor="prep-ai-keywords" className="text-sm font-medium">Topic keywords</label>
          <input id="prep-ai-keywords" className={inputClass} maxLength={120} placeholder="e.g. binary search or database indexing" value={keywords} onChange={(e) => setKeywords(e.target.value)} />
          <Button size="sm" variant="primary" disabled={!keywords.trim() || lookup.isPending} type="submit">Find library links</Button>
          <div className="mt-3 rounded-xl border border-sand-200 bg-white p-3">
            <p className="mb-2 text-xs text-ink-600">Want live results? Only the keywords above will be sent to Stack Overflow, never your conversation.</p>
            <Button type="button" size="sm" variant="secondary" disabled={!keywords.trim() || lookup.isPending} onClick={() => lookup.mutate({ query: keywords.trim(), online: true })}>Search Stack Overflow</Button>
          </div>
        </form>
        {lookup.isPending && <p role="status" className="text-sm text-ink-600">Finding resources…</p>}
        {lookup.isError && <p role="alert" className="text-sm text-brick">{lookup.error.message}</p>}
        {lookup.data && <section aria-label="Resource results" aria-live="polite" className="space-y-3">
          <h3 className="text-sm font-semibold [overflow-wrap:anywhere]">Results for “{lookup.variables?.query}”</h3>
          {lookup.data.notice && <p className="rounded-xl bg-sand-100 p-2.5 text-xs text-ink-700">{lookup.data.notice}</p>}
          {lookup.data.online_resources.length > 0 && <div><p className="label-caps">Live · Stack Overflow</p><Resources items={lookup.data.online_resources} /></div>}
          {lookup.data.resources.length ? <div><p className="label-caps">PrepTrack library</p><Resources items={lookup.data.resources} /></div>
            : <p className="text-sm text-ink-600">No matches in the local library. Try a different topic or use the optional online search.</p>}
        </section>}
      </div> : <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain p-4 scrollbar-thin" aria-label="PrepTrack AI settings">
        <AISettings />
      </div>}
    </dialog>
  </>;
}
