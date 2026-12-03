import { useQueryClient } from "@tanstack/react-query";
import { Crown, Lock, Sparkles } from "lucide-react";
import { type ReactNode, useEffect, useState } from "react";
import { Link } from "react-router";

import { fmtDate } from "../lib/format";
import { keys, useMeta } from "../lib/queries";
import { ButtonLink, Card } from "./ui";

/** Refreshes the account state as soon as any paid endpoint reports that the trial ended. */
export function usePaymentRequiredListener() {
  const client = useQueryClient();
  useEffect(() => {
    const refresh = () => client.invalidateQueries({ queryKey: keys.meta });
    window.addEventListener("preptrack:payment-required", refresh);
    return () => window.removeEventListener("preptrack:payment-required", refresh);
  }, [client]);
}

export function TrialBanner() {
  const { data: meta } = useMeta();
  const [hidden, setHidden] = useState(() => sessionStorage.getItem("preptrack-trial-banner") === "hidden");
  const access = meta?.account.access;
  if (!access || hidden || access.status === "free" || access.status === "local" || access.status === "pro" || access.locked) return null;
  const trial = access.status === "trial";
  return (
    <div className="mb-5 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-accent/30 bg-accent-soft/50 px-4 py-3 text-[13px] text-ink-800" data-testid="trial-banner">
      <span className="flex items-center gap-2">
        <Sparkles className="size-4 shrink-0 text-accent-strong" />
        {trial ? (
          <span>
            <span className="font-semibold">Free trial: {access.days_left} day{access.days_left === 1 ? "" : "s"} left</span>
            {access.trial_ends_at && ` (until ${fmtDate(access.trial_ends_at, "MMM d")})`}. After that, the planner, progress, assessments, interview questions and PrepTrack AI need PrepTrack Pro.
          </span>
        ) : (
          <span>
            <span className="font-semibold">Your 7-day free trial has ended.</span> Everything stays unlocked until paid plans open.
          </span>
        )}
      </span>
      <span className="flex items-center gap-2">
        <Link to="/settings#plans" className="rounded-lg bg-ink-900 px-3 py-1.5 font-medium text-sand-50 hover:bg-ink-800">See plans</Link>
        <button type="button" className="cursor-pointer px-2 py-1.5 text-ink-600 hover:text-ink-900" onClick={() => {
          sessionStorage.setItem("preptrack-trial-banner", "hidden");
          setHidden(true);
        }}>Dismiss</button>
      </span>
    </div>
  );
}

/** Paid pages after the trial (only while the lock is switched on). */
export function PaidRoute({ children, feature }: { children: ReactNode; feature: string }) {
  const { data: meta } = useMeta();
  if (!meta?.account.access.locked) return children;
  return (
    <Card className="mx-auto mt-6 max-w-lg p-8 text-center" data-testid="paywall">
      <span className="mx-auto grid size-14 place-items-center rounded-2xl bg-accent-soft text-accent-strong">
        <Lock className="size-6" />
      </span>
      <h1 className="mt-4 font-display text-2xl font-medium">Your free trial has ended</h1>
      <p className="mt-2 text-[13.5px] text-ink-600">
        {feature} is part of PrepTrack Pro. Pick the monthly (₹77) or yearly (₹399) plan to keep going. Your plan and progress are safe.
      </p>
      <ButtonLink to="/settings#plans" variant="primary" className="mt-5" icon={<Crown className="size-4" />}>
        See plans
      </ButtonLink>
      <p className="mt-3 text-[12px] text-ink-500">The dashboard, roadmap and settings stay available.</p>
    </Card>
  );
}
