import clsx from "clsx";
import { format } from "date-fns";
import { ExternalLink, Trophy } from "lucide-react";
import { useEffect, useState } from "react";

import { type ContestState, type Platform, PLATFORMS, contestState, fmtCountdown, nextContest, platformInfo } from "../lib/contests";

const STORAGE_KEY = "preptrack-contest-platform";

const STYLE: Record<ContestState | "none", { card: string; status: string }> = {
  none: { card: "bg-white ring-sand-200", status: "text-ink-500" },
  upcoming: { card: "bg-white ring-sand-200", status: "text-ink-600" },
  today: { card: "bg-sun-soft ring-sun/40", status: "text-sun" },
  soon: { card: "bg-tangerine-soft ring-tangerine/50", status: "text-tangerine" },
  live: { card: "bg-brick-soft ring-brick/50", status: "text-brick" },
};

function readPlatform(): Platform {
  const saved = localStorage.getItem(STORAGE_KEY);
  return PLATFORMS.some((p) => p.id === saved) ? (saved as Platform) : "leetcode";
}

/** Sidebar card: the next LeetCode / CodeChef / Codeforces contest, coloured by how close it is. */
export function ContestCard({ className }: { className?: string }) {
  const [platform, setPlatform] = useState<Platform>(readPlatform);
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const tick = setInterval(() => setNow(new Date()), 30_000);
    return () => clearInterval(tick);
  }, []);
  const info = platformInfo(platform);
  const contest = nextContest(info, now);
  const state: ContestState | "none" = contest ? contestState(contest, now) : "none";
  const style = STYLE[state];
  const choose = (next: Platform) => {
    setPlatform(next);
    localStorage.setItem(STORAGE_KEY, next);
  };

  let status = info.note ?? "";
  if (contest) {
    const minutes = Math.round((contest.end.getTime() - contest.start.getTime()) / 60000);
    const length = minutes % 60 ? `${Math.floor(minutes / 60)}h ${minutes % 60}m` : `${minutes / 60}h`;
    status =
      state === "live"
        ? `Live now · ends in ${fmtCountdown(contest.end.getTime() - now.getTime())}`
        : state === "soon"
          ? `Starts in ${fmtCountdown(contest.start.getTime() - now.getTime())} · ${length}`
          : state === "today"
            ? `Today · in ${fmtCountdown(contest.start.getTime() - now.getTime())} · ${length}`
            : `In ${fmtCountdown(contest.start.getTime() - now.getTime())} · ${length} long`;
  }

  return (
    <div className={clsx("rounded-2xl p-4 shadow-[var(--shadow-soft)] ring-1 transition-colors", style.card, className)} data-testid="contest-card" data-state={state}>
      <div className="flex items-center justify-between gap-2">
        <span className="label-caps flex items-center gap-1.5 whitespace-nowrap">
          <Trophy className="size-3.5 text-accent" /> Next contest
        </span>
        <div role="tablist" aria-label="Contest platform" className="inline-flex shrink-0 rounded-lg bg-ink-900/[0.06] p-0.5">
          {PLATFORMS.map((option) => {
            const active = option.id === platform;
            return (
              <button
                key={option.id}
                type="button"
                role="tab"
                aria-selected={active}
                aria-label={option.label}
                title={option.label}
                onClick={() => choose(option.id)}
                className={clsx(
                  "cursor-pointer rounded-md px-1 py-0.5 text-[10.5px] font-semibold transition-colors",
                  active ? "bg-white text-ink-900 shadow-[var(--shadow-soft)]" : "text-ink-500 hover:text-ink-800",
                )}
              >
                {option.short}
              </button>
            );
          })}
        </div>
      </div>
      <a href={info.url} target="_blank" rel="noopener noreferrer" className="group mt-2.5 block" aria-label={`Open the ${info.label} contests page`}>
        <p className="text-[12.5px] leading-snug font-semibold text-ink-900">
          {info.label}
          {contest && <span className="font-medium text-ink-600"> · {contest.name}</span>}
        </p>
        <p className="mt-0.5 text-[12px] text-ink-700 tabular">{contest ? format(contest.start, "EEE, MMM d · h:mm a") : "No fixed slot"}</p>
        <p className={clsx("mt-1 text-[11.5px] leading-snug font-medium", style.status)}>{status}</p>
        <span className="mt-2 inline-flex items-center gap-1 text-[11.5px] font-medium text-accent-strong group-hover:underline">
          {contest ? "Contest page" : "See the schedule"} <ExternalLink className="size-3" />
        </span>
      </a>
    </div>
  );
}
