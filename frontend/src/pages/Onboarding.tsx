import { useMutation, useQueryClient } from "@tanstack/react-query";
import clsx from "clsx";
import { Check, Coffee, Layers, Lock, LogOut, Rocket, Sparkles } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { Button, Card, Field, inputClass } from "../components/ui";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { fmtMinutes } from "../lib/format";
import { errorMessage } from "../lib/queries";
import type { Meta, PlanSettings, Stack } from "../lib/types";

const DETAILS: Record<Stack, { title: string; main: string; optional: string; icon: typeof Layers }> = {
  python: {
    title: "Python full stack",
    main: "Python internals, collections, concurrency and async, then Django: ORM, REST APIs, auth, testing and a full project.",
    optional: "Java & Spring Boot stays available as an optional track with its own daily lessons and quizzes.",
    icon: Layers,
  },
  java: {
    title: "Java full stack",
    main: "Core Java, collections, streams, concurrency and the JVM, then Spring Boot: REST, Spring Data JPA, security, testing and a full project.",
    optional: "Python & Django stays available as an optional track with its own daily lessons and quizzes.",
    icon: Coffee,
  },
};

function timeZone(): string | undefined {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone;
  } catch {
    return undefined;
  }
}

export default function Onboarding({ meta }: { meta: Meta }) {
  const client = useQueryClient();
  const auth = useAuth();
  const [stack, setStack] = useState<Stack>("python");
  const [limit, setLimit] = useState(meta.limits.max_daily);
  const [name, setName] = useState("");
  const start = useMutation({
    mutationFn: (demo: boolean) =>
      api.post<PlanSettings>("/onboarding/", { stack, daily_limit_minutes: limit, display_name: name.trim(), timezone: timeZone(), demo }),
    onSuccess: (plan, demo) => {
      toast.success(demo ? "Demo plan loaded" : "Your 6-month plan starts today. Good luck!", { description: DETAILS[plan.stack].title });
      client.invalidateQueries();
    },
    onError: (error) => toast.error(errorMessage(error)),
  });

  return (
    <main className="min-h-dvh bg-canvas px-4 py-10 sm:py-14">
      <div className="mx-auto max-w-3xl">
        <p className="font-display text-3xl font-medium text-ink-900">
          PrepTrack<span className="text-accent">.</span>
        </p>
        <h1 className="mt-6 font-display text-[30px] leading-tight font-medium tracking-tight sm:text-[36px]">Choose your full-stack track</h1>
        <p className="mt-2 max-w-2xl text-[14px] text-ink-600">
          Both 26-week paths share pattern-wise DSA, CS fundamentals, LLD/HLD, AI and interview prep. Your choice decides the language and framework
          you're scheduled for. The other one stays fully available as an optional extra.
        </p>

        <div role="radiogroup" aria-label="Full-stack track" className="mt-6 grid gap-4 sm:grid-cols-2">
          {meta.stacks.map(({ id }) => {
            const detail = DETAILS[id];
            const active = stack === id;
            const Icon = detail.icon;
            return (
              <button key={id} type="button" role="radio" aria-checked={active} onClick={() => setStack(id)}
                className={clsx("relative flex cursor-pointer flex-col gap-3 rounded-3xl p-5 text-left ring-1 transition",
                  active ? "bg-ink-900 text-sand-50 ring-ink-900" : "bg-white text-ink-900 ring-sand-200 hover:ring-sand-400")}>
                <span className={clsx("grid size-10 place-items-center rounded-2xl", active ? "bg-white/10 text-accent-soft" : "bg-sand-100 text-ink-700")}>
                  <Icon className="size-5" />
                </span>
                <span className="font-display text-xl font-medium">{detail.title}</span>
                <span className={clsx("text-[13px] leading-relaxed", active ? "text-sand-200" : "text-ink-600")}>{detail.main}</span>
                <span className={clsx("flex items-start gap-1.5 text-[12px] leading-relaxed", active ? "text-sand-300" : "text-ink-500")}>
                  <Sparkles className="mt-0.5 size-3.5 shrink-0" /> {detail.optional}
                </span>
                {active && <Check aria-hidden="true" className="absolute top-5 right-5 size-5 text-accent-soft" />}
              </button>
            );
          })}
        </div>

        <Card className="mt-5 p-5 sm:p-6">
          <div className="grid gap-5 sm:grid-cols-2">
            <Field label="Your name (optional)" hint="Shown in greetings.">
              <input className={inputClass} maxLength={60} value={name} onChange={(e) => setName(e.target.value)} placeholder="Future FAANG Engineer" />
            </Field>
            <div>
              <div className="mb-1.5 flex items-baseline justify-between">
                <span className="text-[12.5px] font-medium text-ink-700">Daily study limit</span>
                <span className="font-display text-2xl font-medium tabular">{fmtMinutes(limit)}</span>
              </div>
              <input type="range" min={meta.limits.min_daily} max={meta.limits.max_daily} step={15} value={limit} aria-label="Daily study limit"
                onChange={(e) => setLimit(Number(e.target.value))} className="w-full" />
              <p className="mt-1 text-[11.5px] text-ink-500">The scheduler never plans more than this on a day.</p>
            </div>
          </div>
          <p className="mt-5 flex items-start gap-2 rounded-2xl bg-sand-100 p-3 text-[12.5px] text-ink-700">
            <Lock className="mt-0.5 size-4 shrink-0 text-ink-500" />
            Your track is fixed while this plan runs, so your progress stays meaningful. To switch later, start a fresh plan from Settings and pick the other track.
          </p>
          <div className="mt-5 flex flex-wrap items-center gap-2">
            <Button variant="primary" icon={<Rocket className="size-4" />} loading={start.isPending && start.variables === false} disabled={start.isPending}
              onClick={() => start.mutate(false)}>
              Start my {DETAILS[stack].title} plan
            </Button>
            <Button variant="ghost" loading={start.isPending && start.variables === true} disabled={start.isPending} onClick={() => start.mutate(true)}>
              Explore with demo data
            </Button>
            {auth.mode === "supabase" && (
              <Button variant="ghost" className="ml-auto" icon={<LogOut className="size-4" />} onClick={() => void auth.signOut()}>
                Sign out{auth.username ? ` (${auth.username})` : ""}
              </Button>
            )}
          </div>
        </Card>
      </div>
    </main>
  );
}
