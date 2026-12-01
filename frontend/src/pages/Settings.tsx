import { useMutation, useQueryClient } from "@tanstack/react-query";
import { CalendarRange, Database, HardDrive, Rocket, RotateCcw, Save, Settings as SettingsIcon, ShieldCheck, Sparkles, Timer, User, Wallet } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router";
import { toast } from "sonner";

import { Modal } from "../components/overlay";
import { Badge, Button, Card, CardHeader, ErrorState, FadeIn, Field, PageHeader, PageSkeleton, inputClass } from "../components/ui";
import { api } from "../lib/api";
import { fmtDate, fmtMinutes } from "../lib/format";
import { errorMessage, useSettings } from "../lib/queries";
import type { PlanSettings } from "../lib/types";

export default function SettingsPage() {
  const { data, isLoading, error, refetch } = useSettings();
  const client = useQueryClient();
  const navigate = useNavigate();
  const [form, setForm] = useState({ display_name: "", daily_limit_minutes: 180, deadline: "" });
  const [reset, setReset] = useState<"fresh" | "demo" | null>(null);
  const [confirmText, setConfirmText] = useState("");

  useEffect(() => {
    if (data) setForm({ display_name: data.display_name, daily_limit_minutes: data.daily_limit_minutes, deadline: data.deadline });
  }, [data]);

  const save = useMutation({
    mutationFn: (body: Partial<typeof form>) => api.patch<PlanSettings>("/settings/", body),
    onSuccess: () => {
      client.invalidateQueries();
      toast.success("Settings saved", { description: "Your schedule was re-optimized with the new settings." });
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  const doReset = useMutation({
    mutationFn: (mode: "fresh" | "demo") => api.post<PlanSettings>("/settings/reset/", { mode, confirm: confirmText }),
    onSuccess: (_, mode) => {
      client.invalidateQueries();
      setReset(null);
      setConfirmText("");
      toast.success(mode === "fresh" ? "Your 6-month plan starts today. Good luck!" : "Demo data reloaded");
      navigate("/");
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  if (isLoading) return <PageSkeleton />;
  if (error || !data) return <ErrorState error={error} onRetry={() => refetch()} />;

  const changed = form.display_name !== data.display_name || form.daily_limit_minutes !== data.daily_limit_minutes || form.deadline !== data.deadline;
  const submit = () => {
    const body: Partial<typeof form> = {};
    if (form.display_name !== data.display_name) body.display_name = form.display_name;
    if (form.daily_limit_minutes !== data.daily_limit_minutes) body.daily_limit_minutes = form.daily_limit_minutes;
    if (form.deadline !== data.deadline) body.deadline = form.deadline;
    save.mutate(body);
  };

  return (
    <div className="space-y-5 lg:space-y-6">
      <PageHeader
        eyebrow={
          <>
            <SettingsIcon className="size-3.5" /> Settings
          </>
        }
        title="Make the plan yours"
        subtitle="Your name, daily study limit and deadline. Changes re-optimize the whole schedule instantly."
      />

      <div className="grid gap-5 lg:grid-cols-12 lg:gap-6">
        <FadeIn className="lg:col-span-7">
          <Card className="p-5 sm:p-6">
            <CardHeader title="Study plan" subtitle={`Started ${fmtDate(data.start_date, "MMM d, yyyy")} · time zone ${data.timezone}`} icon={<CalendarRange className="size-4" />} />
            <form
              className="mt-6 space-y-6"
              onSubmit={(e) => {
                e.preventDefault();
                submit();
              }}
            >
              <Field label="Your name" hint="Shown in greetings.">
                <div className="relative">
                  <User className="pointer-events-none absolute top-1/2 left-3.5 size-4 -translate-y-1/2 text-ink-400" />
                  <input className={`${inputClass} pl-10`} maxLength={60} value={form.display_name} onChange={(e) => setForm({ ...form, display_name: e.target.value })} />
                </div>
              </Field>
              <div>
                <div className="mb-1.5 flex items-baseline justify-between">
                  <span className="text-[12.5px] font-medium text-ink-700">Daily study limit</span>
                  <span className="font-display text-2xl font-medium tabular">{fmtMinutes(form.daily_limit_minutes)}</span>
                </div>
                <input
                  type="range"
                  min={data.min_daily_limit}
                  max={data.max_daily_limit}
                  step={15}
                  value={form.daily_limit_minutes}
                  onChange={(e) => setForm({ ...form, daily_limit_minutes: Number(e.target.value) })}
                  className="w-full"
                  aria-label="Daily study limit"
                />
                <div className="mt-1 flex justify-between text-[11.5px] text-ink-500">
                  <span>{fmtMinutes(data.min_daily_limit)}</span>
                  <span>{fmtMinutes(data.max_daily_limit)} max</span>
                </div>
                <p className="mt-2 text-[12px] text-ink-500">
                  The scheduler never plans more than this per day. To study longer on a specific day, use <span className="font-medium text-ink-800">Study more today</span>.
                </p>
              </div>
              <Field label="Final preparation deadline" hint={`Between ${fmtDate(data.min_deadline, "MMM d, yyyy")} and ${fmtDate(data.max_deadline, "MMM d, yyyy")}. Work that can't fit is flagged, never pushed past it.`}>
                <input type="date" className={inputClass} min={data.min_deadline} max={data.max_deadline} value={form.deadline} onChange={(e) => setForm({ ...form, deadline: e.target.value })} />
              </Field>
              <div className="flex justify-end gap-2">
                <Button type="button" variant="ghost" disabled={!changed} onClick={() => setForm({ display_name: data.display_name, daily_limit_minutes: data.daily_limit_minutes, deadline: data.deadline })}>
                  Discard
                </Button>
                <Button type="submit" variant="primary" icon={<Save className="size-4" />} disabled={!changed} loading={save.isPending}>
                  Save changes
                </Button>
              </div>
            </form>
          </Card>
        </FadeIn>

        <div className="space-y-5 lg:col-span-5">
          <FadeIn delay={0.05}>
            <Card className="p-5 sm:p-6">
              <CardHeader title="Start your real plan" subtitle={data.is_demo ? "You're currently looking at demo data." : "Restart from day one."} icon={<Rocket className="size-4" />} />
              <p className="mt-4 text-[13px] leading-relaxed text-ink-600">
                Wipes all progress and lays out a fresh 26-week plan starting <span className="font-medium text-ink-900">today</span>, keeping your name and daily limit.
              </p>
              <div className="mt-4 flex flex-wrap gap-2">
                <Button variant="primary" icon={<Rocket className="size-4" />} onClick={() => setReset("fresh")}>
                  Start fresh from today
                </Button>
                <Button variant="secondary" icon={<RotateCcw className="size-4" />} onClick={() => setReset("demo")}>
                  Reload demo data
                </Button>
              </div>
            </Card>
          </FadeIn>
          <FadeIn delay={0.08}>
            <Card className="p-5 sm:p-6">
              <CardHeader title="Privacy & cost" icon={<ShieldCheck className="size-4" />} />
              <ul className="mt-4 space-y-3 text-[13px] text-ink-600">
                <li className="flex gap-3">
                  <Wallet className="mt-0.5 size-4 shrink-0 text-sage" />
                  <span>
                    <span className="font-medium text-ink-900">₹0 / $0 to run.</span> Open-source stack, no subscriptions, no cloud. PrepTrack AI uses local Ollama by
                    default; an API key is optional (Gemini, Groq and OpenRouter have free tiers).
                  </span>
                </li>
                <li className="flex gap-3">
                  <HardDrive className="mt-0.5 size-4 shrink-0 text-slate" />
                  <span>
                    <span className="font-medium text-ink-900">Stored only on this computer</span> in a SQLite file (<code className="rounded bg-sand-100 px-1 text-[12px]">backend/db.sqlite3</code>). Copy it to back up.
                  </span>
                </li>
                <li className="flex gap-3">
                  <Database className="mt-0.5 size-4 shrink-0 text-plum" />
                  <span>
                    <span className="font-medium text-ink-900">Local-only server</span> on 127.0.0.1, so other devices on your network can't reach it. A saved AI key
                    stays in <code className="rounded bg-sand-100 px-1 text-[12px]">backend/.ai_settings.json</code> (owner-only) and is never sent back to the browser.
                  </span>
                </li>
                <li className="flex gap-3">
                  <Sparkles className="mt-0.5 size-4 shrink-0 text-accent" />
                  <span>
                    <span className="font-medium text-ink-900">Quizzes are generated locally</span> from a built-in question bank. The interview question bank's company
                    tags are downloaded once from a public GitHub dataset and stored on this computer.
                  </span>
                </li>
                <li className="flex gap-3">
                  <Timer className="mt-0.5 size-4 shrink-0 text-amber" />
                  <span>
                    <span className="font-medium text-ink-900">Daily limit {fmtMinutes(data.daily_limit_minutes)}</span> · <Badge>{data.is_demo ? "Demo plan" : "Your plan"}</Badge>
                  </span>
                </li>
              </ul>
            </Card>
          </FadeIn>
        </div>
      </div>

      <Modal
        open={!!reset}
        onClose={() => {
          setReset(null);
          setConfirmText("");
        }}
        size="sm"
        title={reset === "fresh" ? "Start a fresh plan from today?" : "Reload the demo data?"}
        description="This permanently erases your current tasks, progress, quiz attempts and history. It can't be undone."
        footer={
          <>
            <Button variant="ghost" onClick={() => setReset(null)}>
              Cancel
            </Button>
            <Button variant="danger" disabled={confirmText.trim().toUpperCase() !== "RESET"} loading={doReset.isPending} onClick={() => reset && doReset.mutate(reset)}>
              {reset === "fresh" ? "Erase & start fresh" : "Erase & load demo"}
            </Button>
          </>
        }
      >
        <Field label='Type "RESET" to confirm'>
          <input className={inputClass} value={confirmText} autoFocus onChange={(e) => setConfirmText(e.target.value)} placeholder="RESET" />
        </Field>
      </Modal>
    </div>
  );
}
