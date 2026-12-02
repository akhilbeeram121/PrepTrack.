import type { SupabaseClient } from "@supabase/supabase-js";
import { ArrowLeft, KeyRound, LogIn, ShieldQuestion, User, UserPlus } from "lucide-react";
import { type FormEvent, type ReactNode, useEffect, useState } from "react";

import { Button, Card, Field, inputClass } from "../components/ui";
import { loginEmail } from "../lib/auth";
import type { AuthConfig } from "../lib/types";

type View = "sign-in" | "sign-up" | "forgot";
const CUSTOM = "__custom__";

/** Public account endpoints (no sign-in yet), so they bypass the signed-in API client. */
async function publicPost<T>(path: string, body: unknown): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`/api${path}`, {
      method: "POST",
      credentials: "same-origin",
      headers: { Accept: "application/json", "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  } catch {
    throw new Error("Can't reach the PrepTrack server. Is it running?");
  }
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const detail = data?.detail ?? (data && Object.values(data)[0]);
    throw new Error(typeof detail === "string" ? detail : Array.isArray(detail) ? String(detail[0]) : `Request failed (${res.status}).`);
  }
  return data as T;
}

function IconInput({ icon, ...props }: { icon: ReactNode } & React.InputHTMLAttributes<HTMLInputElement>) {
  return (
    <div className="relative">
      <span className="pointer-events-none absolute top-1/2 left-3.5 -translate-y-1/2 text-ink-400">{icon}</span>
      <input {...props} className={`${inputClass} pl-10`} />
    </div>
  );
}

export function QuestionPicker({ suggestions, question, setQuestion, custom, setCustom }: {
  suggestions: string[];
  question: string;
  setQuestion: (value: string) => void;
  custom: string;
  setCustom: (value: string) => void;
}) {
  return (
    <>
      <Field label="Security question" hint="Used to reset your password if you forget it.">
        <select aria-label="Security question" className={inputClass} value={question} onChange={(e) => setQuestion(e.target.value)}>
          {suggestions.map((q) => <option key={q} value={q}>{q}</option>)}
          <option value={CUSTOM}>Write my own question…</option>
        </select>
      </Field>
      {question === CUSTOM && (
        <Field label="Your question">
          <input aria-label="Your question" className={inputClass} maxLength={200} required minLength={8} value={custom}
            onChange={(e) => setCustom(e.target.value)} placeholder="e.g. What was my first phone?" />
        </Field>
      )}
    </>
  );
}

export function useSuggestedQuestions() {
  const [list, setList] = useState<string[]>([]);
  useEffect(() => {
    fetch("/api/auth/questions/", { headers: { Accept: "application/json" } })
      .then((r) => r.json())
      .then((d) => setList(Array.isArray(d?.suggested_questions) ? d.suggested_questions : []))
      .catch(() => setList([]));
  }, []);
  return list;
}

export const chosenQuestion = (question: string, custom: string) => (question === CUSTOM ? custom.trim() : question);

export default function SignIn({ client, config }: { client: SupabaseClient; config: AuthConfig }) {
  const suggestions = useSuggestedQuestions();
  const [view, setView] = useState<View>("sign-in");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [question, setQuestion] = useState("");
  const [custom, setCustom] = useState("");
  const [answer, setAnswer] = useState("");
  const [recovery, setRecovery] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);
  useEffect(() => {
    if (!question && suggestions.length) setQuestion(suggestions[0]);
  }, [suggestions, question]);

  const signIn = async (name: string, secret: string) => {
    const { error } = await client.auth.signInWithPassword({ email: loginEmail(config, name), password: secret });
    if (error) throw new Error(error.message === "Invalid login credentials" ? "Wrong username or password." : error.message);
  };

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setMessage(null);
    try {
      const name = username.trim().toLowerCase();
      if (view === "sign-in") {
        await signIn(name, password);
      } else if (view === "sign-up") {
        if (password !== confirm) throw new Error("The two passwords don't match.");
        await publicPost("/auth/signup/", {
          username: name, password, security_question: chosenQuestion(question, custom), security_answer: answer,
        });
        await signIn(name, password);
      } else if (!recovery) {
        const found = await publicPost<{ security_question: string }>("/auth/recovery/question/", { username: name });
        setRecovery(found.security_question);
      } else {
        if (password !== confirm) throw new Error("The two passwords don't match.");
        await publicPost("/auth/recovery/reset/", { username: name, security_answer: answer, new_password: password });
        await signIn(name, password);
      }
    } catch (error) {
      setMessage({ ok: false, text: error instanceof Error && error.message ? error.message : "That didn't work. Please try again." });
    } finally {
      setBusy(false);
    }
  }

  function go(next: View) {
    setView(next);
    setMessage(null);
    setRecovery(null);
    setPassword("");
    setConfirm("");
    setAnswer("");
  }

  const copy = {
    "sign-in": { title: "Welcome back", subtitle: "Sign in with your username to continue your interview plan.", action: "Sign in", icon: <LogIn className="size-4" /> },
    "sign-up": { title: "Create your account", subtitle: "Pick a username and password. Your plan, progress and notes stay private to you.", action: "Create account", icon: <UserPlus className="size-4" /> },
    forgot: recovery
      ? { title: "Answer your security question", subtitle: "Then choose a new password.", action: "Reset password & sign in", icon: <KeyRound className="size-4" /> }
      : { title: "Forgot your password?", subtitle: "Enter your username to see your security question.", action: "Continue", icon: <ShieldQuestion className="size-4" /> },
  }[view];
  const newPassword = view === "sign-up" || (view === "forgot" && !!recovery);

  return (
    <main className="grid min-h-dvh place-items-center bg-canvas px-4 py-10">
      <div className="w-full max-w-sm">
        <p className="mb-6 text-center font-display text-3xl font-medium text-ink-900">
          PrepTrack<span className="text-accent">.</span>
        </p>
        <Card className="p-6">
          <h1 className="font-display text-2xl font-medium tracking-tight">{copy.title}</h1>
          <p className="mt-1 text-[13px] text-ink-600">{copy.subtitle}</p>
          <form className="mt-5 space-y-4" onSubmit={submit}>
            <Field label="Username">
              <IconInput aria-label="Username" icon={<User className="size-4" />} required autoComplete="username" autoCapitalize="none" spellCheck={false}
                minLength={3} maxLength={30} pattern="[A-Za-z0-9][A-Za-z0-9._\-]{1,28}[A-Za-z0-9]" title="3–30 letters, numbers, dots, dashes or underscores"
                value={username} disabled={view === "forgot" && !!recovery} onChange={(e) => setUsername(e.target.value)} />
            </Field>
            {view === "forgot" && recovery && (
              <>
                <p className="rounded-xl bg-sand-100 p-3 text-[13px] text-ink-800" data-testid="security-question">{recovery}</p>
                <Field label="Your answer">
                  <input aria-label="Your answer" className={inputClass} required maxLength={100} autoComplete="off" value={answer} onChange={(e) => setAnswer(e.target.value)} />
                </Field>
              </>
            )}
            {(view !== "forgot" || recovery) && (
              <Field label={view === "forgot" ? "New password" : "Password"} hint={newPassword ? "At least 8 characters." : undefined}>
                <IconInput aria-label={view === "forgot" ? "New password" : "Password"} icon={<KeyRound className="size-4" />} type="password" required minLength={newPassword ? 8 : 1} maxLength={72}
                  autoComplete={newPassword ? "new-password" : "current-password"} value={password} onChange={(e) => setPassword(e.target.value)} />
              </Field>
            )}
            {newPassword && (
              <Field label="Confirm password">
                <IconInput aria-label="Confirm password" icon={<KeyRound className="size-4" />} type="password" required minLength={8} maxLength={72} autoComplete="new-password"
                  value={confirm} onChange={(e) => setConfirm(e.target.value)} />
              </Field>
            )}
            {view === "sign-up" && (
              <>
                <QuestionPicker suggestions={suggestions} question={question} setQuestion={setQuestion} custom={custom} setCustom={setCustom} />
                <Field label="Your answer" hint="Not case-sensitive. Pick something only you know.">
                  <input aria-label="Your answer" className={inputClass} required minLength={2} maxLength={100} autoComplete="off" value={answer}
                    onChange={(e) => setAnswer(e.target.value)} />
                </Field>
              </>
            )}
            {message && (
              <p role={message.ok ? "status" : "alert"} className={`rounded-xl p-2.5 text-[12.5px] ${message.ok ? "bg-sage-soft text-ink-800" : "bg-brick-soft text-ink-800"}`}>
                {message.text}
              </p>
            )}
            <Button type="submit" variant="primary" className="w-full" loading={busy} icon={copy.icon}>
              {copy.action}
            </Button>
          </form>
          <div className="mt-5 flex flex-wrap justify-between gap-2 text-[12.5px]">
            {view === "sign-in" ? (
              <>
                <button type="button" className="cursor-pointer font-medium text-accent-strong hover:underline" onClick={() => go("sign-up")}>Create an account</button>
                <button type="button" className="cursor-pointer text-ink-600 hover:underline" onClick={() => go("forgot")}>Forgot password?</button>
              </>
            ) : (
              <button type="button" className="inline-flex cursor-pointer items-center gap-1 font-medium text-accent-strong hover:underline" onClick={() => go("sign-in")}>
                <ArrowLeft className="size-3.5" /> Back to sign in
              </button>
            )}
          </div>
        </Card>
      </div>
    </main>
  );
}
