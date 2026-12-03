import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import clsx from "clsx";
import {
  BadgeCheck,
  CalendarRange,
  CreditCard,
  Crown,
  Database,
  KeyRound,
  HardDrive,
  Lock,
  LogOut,
  MessageSquareText,
  Rocket,
  RotateCcw,
  Save,
  Settings as SettingsIcon,
  ShieldAlert,
  ShieldQuestion,
  ShieldCheck,
  Sparkles,
  Timer,
  User,
  UserRound,
  Wallet,
} from "lucide-react";
import { useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router";
import { toast } from "sonner";

import { Modal } from "../components/overlay";
import { Badge, Button, Card, CardHeader, ErrorState, FadeIn, Field, PageHeader, PageSkeleton, inputClass } from "../components/ui";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { fmtDate, fmtMinutes } from "../lib/format";
import { createOrder, errorMessage, useBilling, useMeta, useSettings } from "../lib/queries";
import { CheckoutClosed, pay } from "../lib/razorpay";
import type { BillingOverview, PlanSettings, SecuritySettings, Stack } from "../lib/types";
import { QuestionPicker, chosenQuestion } from "./SignIn";

const STACK_NAME: Record<Stack, string> = { python: "Python full stack", java: "Java full stack" };
const STACK_LABEL: Record<Stack, string> = { python: "Python & Django", java: "Java & Spring Boot" };

function AccountCard() {
  const auth = useAuth();
  const client = useQueryClient();
  const navigate = useNavigate();
  const security = useQuery({ queryKey: ["account", "security"], queryFn: () => api.get<SecuritySettings>("/account/security/") });
  const [pw, setPw] = useState({ current: "", next: "", confirm: "" });
  const [sq, setSq] = useState({ password: "", question: "", custom: "", answer: "" });
  const [editing, setEditing] = useState<"password" | "question" | null>(null);
  const suggestions = security.data?.suggested_questions ?? [];
  useEffect(() => {
    if (!sq.question && suggestions.length) setSq((v) => ({ ...v, question: suggestions[0] }));
  }, [suggestions, sq.question]);
  const changePassword = useMutation({
    mutationFn: async () => {
      if (pw.next !== pw.confirm) throw new Error("The two new passwords don't match.");
      await auth.changePassword(pw.current, pw.next);
    },
    onSuccess: () => {
      setPw({ current: "", next: "", confirm: "" });
      setEditing(null);
      toast.success("Password changed");
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const changeQuestion = useMutation({
    mutationFn: () => api.patch<SecuritySettings>("/account/security/", {
      current_password: sq.password, security_question: chosenQuestion(sq.question, sq.custom), security_answer: sq.answer,
    }),
    onSuccess: (next) => {
      client.setQueryData(["account", "security"], next);
      setSq({ password: "", question: suggestions[0] ?? "", custom: "", answer: "" });
      setEditing(null);
      toast.success("Security question updated");
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  return (
    <Card className="p-5 sm:p-6" data-testid="account">
      <CardHeader title="Account" subtitle={`Signed in as ${security.data?.username ?? auth.username ?? "you"}`} icon={<UserRound className="size-4" />} />
      {security.data?.security_question && (
        <p className="mt-3 text-[12.5px] text-ink-600">
          <span className="font-medium text-ink-800">Security question:</span> {security.data.security_question}
        </p>
      )}
      <div className="mt-4 flex flex-wrap gap-2">
        <Button variant="secondary" icon={<LogOut className="size-4" />} onClick={() => {
          // The next sign-in starts on the dashboard.
          navigate("/", { replace: true });
          void auth.signOut();
        }}>
          Sign out
        </Button>
        <Button variant="ghost" icon={<KeyRound className="size-4" />} onClick={() => setEditing(editing === "password" ? null : "password")}>
          Change password
        </Button>
        {security.data?.username && (
          <Button variant="ghost" icon={<ShieldQuestion className="size-4" />} onClick={() => setEditing(editing === "question" ? null : "question")}>
            Change security question
          </Button>
        )}
      </div>
      {editing === "password" && (
        <form className="mt-4 space-y-3 rounded-2xl bg-sand-50 p-4 ring-1 ring-sand-200" onSubmit={(e) => { e.preventDefault(); changePassword.mutate(); }}>
          <Field label="Current password">
            <input type="password" required autoComplete="current-password" maxLength={72} className={inputClass} value={pw.current} onChange={(e) => setPw({ ...pw, current: e.target.value })} />
          </Field>
          <Field label="New password" hint="At least 8 characters.">
            <input type="password" required minLength={8} maxLength={72} autoComplete="new-password" className={inputClass} value={pw.next} onChange={(e) => setPw({ ...pw, next: e.target.value })} />
          </Field>
          <Field label="Confirm new password">
            <input type="password" required minLength={8} maxLength={72} autoComplete="new-password" className={inputClass} value={pw.confirm} onChange={(e) => setPw({ ...pw, confirm: e.target.value })} />
          </Field>
          <Button type="submit" variant="primary" size="sm" loading={changePassword.isPending}>Save new password</Button>
        </form>
      )}
      {editing === "question" && (
        <form className="mt-4 space-y-3 rounded-2xl bg-sand-50 p-4 ring-1 ring-sand-200" onSubmit={(e) => { e.preventDefault(); changeQuestion.mutate(); }}>
          <QuestionPicker suggestions={suggestions} question={sq.question} setQuestion={(question) => setSq({ ...sq, question })}
            custom={sq.custom} setCustom={(custom) => setSq({ ...sq, custom })} />
          <Field label="Your answer" hint="Not case-sensitive.">
            <input aria-label="Your answer" required minLength={2} maxLength={100} autoComplete="off" className={inputClass} value={sq.answer} onChange={(e) => setSq({ ...sq, answer: e.target.value })} />
          </Field>
          <Field label="Current password">
            <input type="password" required autoComplete="current-password" maxLength={72} className={inputClass} value={sq.password} onChange={(e) => setSq({ ...sq, password: e.target.value })} />
          </Field>
          <Button type="submit" variant="primary" size="sm" loading={changeQuestion.isPending}>Save security question</Button>
        </form>
      )}
    </Card>
  );
}

function TrialStatus() {
  const { data: meta } = useMeta();
  const access = meta?.account.access;
  if (!access || access.status === "free" || access.status === "local") return null;
  const text =
    access.status === "pro" ? "You have PrepTrack Pro."
      : access.status === "trial" ? `Free trial: ${access.days_left} day${access.days_left === 1 ? "" : "s"} left${access.trial_ends_at ? ` (ends ${fmtDate(access.trial_ends_at, "MMM d, yyyy")})` : ""}.`
        : access.locked ? "Your free trial has ended. Choose a plan to unlock the planner, progress, assessments, interview questions and PrepTrack AI."
          : "Your free trial has ended. Everything stays unlocked until paid plans open.";
  return <p className="mt-3 text-[13px] font-medium text-ink-800" data-testid="trial-status">{text}</p>;
}

const FEEDBACK_MAX = 50;

function FeedbackCard() {
  const location = useLocation();
  const [message, setMessage] = useState("");
  const send = useMutation({
    mutationFn: () => api.post<{ detail: string }>("/feedback/", { message: message.trim(), page: location.pathname }),
    onSuccess: (reply) => {
      setMessage("");
      toast.success(reply.detail || "Thanks for your feedback, we'll look into it soon!");
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const left = FEEDBACK_MAX - message.length;
  return (
    <Card className="p-5 sm:p-6" data-testid="feedback">
      <CardHeader title="Feedback" subtitle="Is anything not working fine? Let us know here." icon={<MessageSquareText className="size-4" />} />
      <form
        className="mt-4 space-y-2"
        onSubmit={(e) => {
          e.preventDefault();
          if (message.trim().length >= 3) send.mutate();
        }}
      >
        <label htmlFor="feedback-message" className="sr-only">Your feedback</label>
        <textarea
          id="feedback-message"
          className={`${inputClass} resize-none`}
          rows={2}
          maxLength={FEEDBACK_MAX}
          placeholder="e.g. Quiz timer keeps running after submit"
          value={message}
          onChange={(e) => setMessage(e.target.value.slice(0, FEEDBACK_MAX))}
        />
        <div className="flex items-center justify-between gap-3">
          <span className={clsx("text-[11.5px] tabular", left === 0 ? "text-brick" : "text-ink-500")} aria-live="polite">
            {left} character{left === 1 ? "" : "s"} left
          </span>
          <Button type="submit" size="sm" variant="primary" disabled={message.trim().length < 3} loading={send.isPending}>
            Send feedback
          </Button>
        </div>
      </form>
    </Card>
  );
}

function ProPlans() {
  const client = useQueryClient();
  const { data: billing, isLoading } = useBilling();
  const checkout = useMutation({
    mutationFn: async (plan: string) => {
      const order = await createOrder(plan);
      const result = await pay(order, (message) => toast.error(message, { description: "You can try another payment method in the Razorpay window." }));
      return api.post<BillingOverview>("/billing/verify/", result);
    },
    onSuccess: () => {
      client.invalidateQueries();
      toast.success("Payment received. Welcome to PrepTrack Pro!");
    },
    onError: (error) => {
      if (error instanceof CheckoutClosed) return;
      toast.error(errorMessage(error));
    },
  });
  if (isLoading || !billing) return <div className="skeleton mt-4 h-40 rounded-2xl" />;
  const sub = billing.subscription;
  const monthly = billing.plans.find((p) => p.code === "monthly");
  const yearly = billing.plans.find((p) => p.code === "yearly");
  const saving = monthly && yearly ? Math.round(100 * (1 - yearly.amount / (monthly.amount * 12))) : 0;
  return (
    <>
      {sub.active && sub.current_period_end && (
        <p className="mt-4 flex items-center gap-2 rounded-2xl bg-sage-soft p-3 text-[13px] text-ink-800">
          <BadgeCheck className="size-4 shrink-0 text-sage" />
          Pro is active until <span className="font-medium">{fmtDate(sub.current_period_end, "MMM d, yyyy")}</span>. Buying again adds time after that date.
        </p>
      )}
      <p className="mt-4 flex items-start gap-2 rounded-2xl bg-amber-soft p-3 text-[12.5px] text-ink-800" data-testid="refund-policy">
        <ShieldAlert className="mt-0.5 size-4 shrink-0 text-amber" />
        <span>
          <span className="font-semibold">All payments are final.</span> PrepTrack has a strict no-refund policy: a plan can't be cancelled or refunded
          once paid.
        </span>
      </p>
      <div className="mt-4 grid gap-3 sm:grid-cols-2" data-testid="paid-plans">
        {billing.plans.map((plan) => (
          <div key={plan.code} className={clsx("flex flex-col rounded-2xl p-4 ring-1", plan.code === "yearly" ? "bg-ink-900 text-sand-50 ring-ink-900" : "bg-white ring-sand-200")}>
            <div className="flex items-center justify-between gap-2">
              <span className="text-[13px] font-semibold">{plan.label}</span>
              {plan.code === "yearly" && saving > 0 && <Badge tone="accent">Save {saving}%</Badge>}
            </div>
            <p className="mt-2 font-display text-[30px] leading-none font-medium tabular">
              {plan.price}
              <span className={clsx("ml-1 font-sans text-[13px] font-normal", plan.code === "yearly" ? "text-sand-300" : "text-ink-500")}>/ {plan.period}</span>
            </p>
            <p className={clsx("mt-2 text-[12px]", plan.code === "yearly" ? "text-sand-300" : "text-ink-500")}>
              One payment for {plan.days} days of Pro. No auto-renewal. Non-refundable.
            </p>
            <Button
              className="mt-4"
              variant={plan.code === "yearly" ? "accent" : "primary"}
              icon={<CreditCard className="size-4" />}
              disabled={!billing.configured || checkout.isPending}
              loading={checkout.isPending && checkout.variables === plan.code}
              onClick={() => checkout.mutate(plan.code)}
            >
              {sub.active ? `Extend by a ${plan.period}` : `Choose ${plan.label.toLowerCase()}`}
            </Button>
          </div>
        ))}
      </div>
      <p className="mt-3 text-[11.5px] text-ink-500">
        {billing.configured
          ? "Secure checkout by Razorpay (UPI, cards, netbanking, wallets). PrepTrack never sees your card or UPI details."
          : "Payments aren't switched on for this PrepTrack server yet."}
      </p>
    </>
  );
}

export default function SettingsPage() {
  const { data, isLoading, error, refetch } = useSettings();
  const { data: meta } = useMeta();
  const auth = useAuth();
  const client = useQueryClient();
  const navigate = useNavigate();
  const [form, setForm] = useState({ display_name: "", daily_limit_minutes: 180, deadline: "" });
  const [reset, setReset] = useState<"fresh" | "demo" | null>(null);
  const [resetStack, setResetStack] = useState<Stack>("python");
  const [confirmText, setConfirmText] = useState("");
  const hosted = (meta?.account.mode ?? auth.mode) === "supabase";

  useEffect(() => {
    if (data) setForm({ display_name: data.display_name, daily_limit_minutes: data.daily_limit_minutes, deadline: data.deadline });
  }, [data]);

  useEffect(() => {
    if (data && window.location.hash === "#plans") document.getElementById("plans")?.scrollIntoView({ behavior: "smooth", block: "start" });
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
    mutationFn: (mode: "fresh" | "demo") => api.post<PlanSettings>("/settings/reset/", { mode, confirm: confirmText, stack: resetStack }),
    onSuccess: (plan, mode) => {
      client.invalidateQueries();
      setReset(null);
      setConfirmText("");
      toast.success(mode === "fresh" ? "Your 6-month plan starts today. Good luck!" : "Demo data reloaded", { description: STACK_NAME[plan.stack] });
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
  const openReset = (mode: "fresh" | "demo") => {
    setResetStack(data.stack);
    setReset(mode);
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
        <div className="space-y-5 lg:col-span-7">
          <FadeIn>
            <Card className="p-5 sm:p-6">
              <CardHeader title="Study plan" subtitle={`Started ${fmtDate(data.start_date, "MMM d, yyyy")} · time zone ${data.timezone}`} icon={<CalendarRange className="size-4" />} />
              <div className="mt-5 flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-sand-50 p-3.5 ring-1 ring-sand-200" data-testid="stack-lock">
                <span className="min-w-0">
                  <span className="flex items-center gap-2 text-[13.5px] font-semibold text-ink-900">
                    <Lock className="size-3.5 text-ink-500" /> {STACK_NAME[data.stack]}
                  </span>
                  <span className="mt-0.5 block text-[12px] text-ink-600">
                    {STACK_LABEL[data.optional_stack]} is your optional track. The track is fixed while this plan runs; start fresh to switch.
                  </span>
                </span>
                <Button size="sm" variant="secondary" onClick={() => openReset("fresh")}>
                  Switch track…
                </Button>
              </div>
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
          {meta && meta.account.access.status !== "free" && (
            <FadeIn delay={0.04}>
              <Card className="p-5 sm:p-6" data-testid="pro-card">
                <div id="plans" className="scroll-mt-24" />
                <CardHeader title="PrepTrack Pro" subtitle="7 days free, then two simple plans paid once per period." icon={<Crown className="size-4" />} action={meta.account.access.status === "pro" ? <Badge tone="sage">Pro</Badge> : undefined} />
                <TrialStatus />
                <ProPlans />
              </Card>
            </FadeIn>
          )}
        </div>

        <div className="space-y-5 lg:col-span-5">
          {hosted && (
            <FadeIn delay={0.02}>
              <AccountCard />
            </FadeIn>
          )}
          <FadeIn delay={0.05}>
            <Card className="p-5 sm:p-6">
              <CardHeader title="Start your real plan" subtitle={data.is_demo ? "You're currently looking at demo data." : "Restart from day one."} icon={<Rocket className="size-4" />} />
              <p className="mt-4 text-[13px] leading-relaxed text-ink-600">
                Wipes all progress and lays out a fresh 26-week plan starting <span className="font-medium text-ink-900">today</span>, keeping your name and daily limit.
                You can pick the other full-stack track here.
              </p>
              <div className="mt-4 flex flex-wrap gap-2">
                <Button variant="primary" icon={<Rocket className="size-4" />} onClick={() => openReset("fresh")}>
                  Start fresh from today
                </Button>
                <Button variant="secondary" icon={<RotateCcw className="size-4" />} onClick={() => openReset("demo")}>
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
                    <span className="font-medium text-ink-900">Free to study.</span> Open-source stack. PrepTrack AI answers through FreeLLMAPI (free, one unified key)
                    or your own Gemini, Groq or OpenRouter (free tiers), OpenAI or Claude key.
                  </span>
                </li>
                <li className="flex gap-3">
                  <HardDrive className="mt-0.5 size-4 shrink-0 text-slate" />
                  {hosted ? (
                    <span>
                      <span className="font-medium text-ink-900">Private to your account.</span> Your plan, progress and notes are stored in PrepTrack's Postgres
                      database, and every request is checked against your sign-in.
                    </span>
                  ) : (
                    <span>
                      <span className="font-medium text-ink-900">Stored only on this computer</span> in a SQLite file (<code className="rounded bg-sand-100 px-1 text-[12px]">backend/db.sqlite3</code>). Copy it to back up.
                    </span>
                  )}
                </li>
                <li className="flex gap-3">
                  <Database className="mt-0.5 size-4 shrink-0 text-plum" />
                  <span>
                    {!hosted && (
                      <>
                        <span className="font-medium text-ink-900">Local-only server</span> on 127.0.0.1, so other devices on your network can't reach it.{" "}
                      </>
                    )}
                    Saved AI keys are encrypted in the database and never sent back to the browser.
                  </span>
                </li>
                <li className="flex gap-3">
                  <Sparkles className="mt-0.5 size-4 shrink-0 text-accent" />
                  <span>
                    <span className="font-medium text-ink-900">Quizzes come from a built-in question bank.</span> The interview question bank's company tags are
                    downloaded from a public GitHub dataset.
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
          <FadeIn delay={0.1}>
            <FeedbackCard />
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
        <div className="space-y-4">
          <div role="radiogroup" aria-label="Full-stack track for the new plan" className="grid grid-cols-2 gap-2">
            {data.stacks.map(({ id }) => (
              <button key={id} type="button" role="radio" aria-checked={resetStack === id} onClick={() => setResetStack(id)}
                className={clsx("cursor-pointer rounded-2xl p-3 text-left ring-1 transition", resetStack === id ? "bg-ink-900 text-sand-50 ring-ink-900" : "bg-white text-ink-800 ring-sand-200 hover:ring-sand-400")}>
                <span className="block text-[13px] font-semibold">{STACK_NAME[id]}</span>
                <span className={clsx("mt-0.5 block text-[11.5px]", resetStack === id ? "text-sand-300" : "text-ink-500")}>
                  {id === data.stack ? "Your current track" : `Switch from ${STACK_NAME[data.stack]}`}
                </span>
              </button>
            ))}
          </div>
          <Field label='Type "RESET" to confirm'>
            <input className={inputClass} value={confirmText} autoFocus onChange={(e) => setConfirmText(e.target.value)} placeholder="RESET" />
          </Field>
        </div>
      </Modal>
    </div>
  );
}
