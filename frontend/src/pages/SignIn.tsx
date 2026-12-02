import type { Session, SupabaseClient } from "@supabase/supabase-js";
import { KeyRound, LogIn, Mail, UserPlus } from "lucide-react";
import { type FormEvent, useState } from "react";

import { Button, Card, Field, inputClass } from "../components/ui";

type View = "sign-in" | "sign-up" | "forgot";

const TITLES: Record<View, { title: string; subtitle: string; action: string }> = {
  "sign-in": { title: "Welcome back", subtitle: "Sign in to continue your interview plan.", action: "Sign in" },
  "sign-up": { title: "Create your account", subtitle: "Your plan, progress and notes stay private to your account.", action: "Create account" },
  forgot: { title: "Reset your password", subtitle: "We'll email you a link to choose a new password.", action: "Send reset link" },
};

export default function SignIn({ client, recovery, onRecovered }: { client: SupabaseClient; recovery: boolean; onRecovered: (session: Session) => void }) {
  const [view, setView] = useState<View>("sign-in");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);
  const copy = recovery
    ? { title: "Choose a new password", subtitle: "You opened a password reset link. Pick a new password to finish.", action: "Save new password" }
    : TITLES[view];

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setMessage(null);
    try {
      if (recovery) {
        const { error } = await client.auth.updateUser({ password });
        if (error) throw error;
        const { data } = await client.auth.getSession();
        if (data.session) onRecovered(data.session);
      } else if (view === "sign-in") {
        const { error } = await client.auth.signInWithPassword({ email: email.trim(), password });
        if (error) throw error;
      } else if (view === "sign-up") {
        const { data, error } = await client.auth.signUp({ email: email.trim(), password, options: { emailRedirectTo: window.location.origin } });
        if (error) throw error;
        if (!data.session) setMessage({ ok: true, text: "Check your email and open the confirmation link, then sign in here." });
      } else {
        const { error } = await client.auth.resetPasswordForEmail(email.trim(), { redirectTo: `${window.location.origin}/` });
        if (error) throw error;
        setMessage({ ok: true, text: "If an account exists for that email, a reset link is on its way." });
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
  }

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
            {!recovery && (
              <Field label="Email">
                <div className="relative">
                  <Mail className="pointer-events-none absolute top-1/2 left-3.5 size-4 -translate-y-1/2 text-ink-400" />
                  <input type="email" required autoComplete="email" maxLength={254} className={`${inputClass} pl-10`} value={email} onChange={(e) => setEmail(e.target.value)} />
                </div>
              </Field>
            )}
            {(recovery || view !== "forgot") && (
              <Field label={recovery ? "New password" : "Password"} hint={recovery || view === "sign-up" ? "At least 8 characters." : undefined}>
                <div className="relative">
                  <KeyRound className="pointer-events-none absolute top-1/2 left-3.5 size-4 -translate-y-1/2 text-ink-400" />
                  <input type="password" required minLength={recovery || view === "sign-up" ? 8 : 1} maxLength={72}
                    autoComplete={recovery || view === "sign-up" ? "new-password" : "current-password"} className={`${inputClass} pl-10`} value={password}
                    onChange={(e) => setPassword(e.target.value)} />
                </div>
              </Field>
            )}
            {message && (
              <p role={message.ok ? "status" : "alert"} className={`rounded-xl p-2.5 text-[12.5px] ${message.ok ? "bg-sage-soft text-ink-800" : "bg-brick-soft text-ink-800"}`}>
                {message.text}
              </p>
            )}
            <Button type="submit" variant="primary" className="w-full" loading={busy}
              icon={view === "sign-up" && !recovery ? <UserPlus className="size-4" /> : <LogIn className="size-4" />}>
              {copy.action}
            </Button>
          </form>
          {!recovery && (
            <div className="mt-5 flex flex-wrap justify-between gap-2 text-[12.5px]">
              {view === "sign-in" ? (
                <>
                  <button type="button" className="cursor-pointer font-medium text-accent-strong hover:underline" onClick={() => go("sign-up")}>Create an account</button>
                  <button type="button" className="cursor-pointer text-ink-600 hover:underline" onClick={() => go("forgot")}>Forgot password?</button>
                </>
              ) : (
                <button type="button" className="cursor-pointer font-medium text-accent-strong hover:underline" onClick={() => go("sign-in")}>Back to sign in</button>
              )}
            </div>
          )}
        </Card>
      </div>
    </main>
  );
}
