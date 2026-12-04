/** Upcoming DSA contests, worked out in the browser from each platform's fixed weekly slots.
 *
 * The server's security policy only lets the browser talk to PrepTrack itself, so contest
 * times aren't fetched live. LeetCode and CodeChef run on fixed slots (Indian Standard Time,
 * which has no daylight saving), so their next contest is exact. Codeforces announces rounds
 * about a week ahead with no fixed slot, so it only links to the schedule.
 */
import { isSameDay } from "date-fns";

export type Platform = "leetcode" | "codechef" | "codeforces";

export interface ContestSeries {
  name: string;
  /** One past start of the series, as a UTC timestamp. */
  anchor: number;
  periodDays: number;
  durationMinutes: number;
}

export interface PlatformInfo {
  id: Platform;
  label: string;
  short: string;
  /** The platform's contests page. */
  url: string;
  series: ContestSeries[];
  note?: string;
}

export interface Contest {
  platform: Platform;
  name: string;
  start: Date;
  end: Date;
  url: string;
}

export type ContestState = "live" | "soon" | "today" | "upcoming";

const IST_OFFSET = 5.5 * 60 * 60 * 1000;
const DAY = 24 * 60 * 60 * 1000;
export const SOON_MS = 2 * 60 * 60 * 1000;

/** A wall-clock time in India (month is 1-based) as a UTC timestamp. */
export const ist = (year: number, month: number, day: number, hour: number, minute = 0): number =>
  Date.UTC(year, month - 1, day, hour, minute) - IST_OFFSET;

export const PLATFORMS: PlatformInfo[] = [
  {
    id: "leetcode",
    label: "LeetCode",
    short: "LC",
    url: "https://leetcode.com/contest/",
    series: [
      // Every Sunday, 8:00 AM IST, 90 minutes.
      { name: "Weekly Contest", anchor: ist(2024, 6, 2, 8), periodDays: 7, durationMinutes: 90 },
      // Alternate Saturdays, 8:00 PM IST, 90 minutes; the series began on 1 June 2019.
      { name: "Biweekly Contest", anchor: ist(2019, 6, 1, 20), periodDays: 14, durationMinutes: 90 },
    ],
  },
  {
    id: "codechef",
    label: "CodeChef",
    short: "CC",
    url: "https://www.codechef.com/contests",
    // Starters: every Wednesday, 8:00 PM IST, usually 2 hours.
    series: [{ name: "Starters", anchor: ist(2024, 6, 5, 20), periodDays: 7, durationMinutes: 120 }],
  },
  {
    id: "codeforces",
    label: "Codeforces",
    short: "CF",
    url: "https://codeforces.com/contests",
    series: [],
    note: "Rounds are announced about a week ahead; there's no fixed weekly slot.",
  },
];

export const platformInfo = (id: Platform): PlatformInfo => PLATFORMS.find((p) => p.id === id) ?? PLATFORMS[0];

/** The first contest of the platform that hasn't ended yet (a running one comes first). */
export function nextContest(platform: PlatformInfo, now: Date = new Date()): Contest | null {
  const t = now.getTime();
  let best: Contest | null = null;
  for (const series of platform.series) {
    const period = series.periodDays * DAY;
    const duration = series.durationMinutes * 60 * 1000;
    const k = Math.max(0, Math.floor((t - series.anchor - duration) / period) + 1);
    const start = series.anchor + k * period;
    if (!best || start < best.start.getTime()) {
      best = { platform: platform.id, name: series.name, start: new Date(start), end: new Date(start + duration), url: platform.url };
    }
  }
  return best;
}

export function contestState(contest: Contest, now: Date = new Date()): ContestState {
  if (now >= contest.start && now < contest.end) return "live";
  if (contest.start.getTime() - now.getTime() <= SOON_MS) return "soon";
  if (isSameDay(contest.start, now)) return "today";
  return "upcoming";
}

/** "2d 5h", "5h 12m", "42m" or "<1m". */
export function fmtCountdown(ms: number): string {
  const minutes = Math.max(0, Math.floor(ms / 60000));
  const days = Math.floor(minutes / 1440);
  const hours = Math.floor((minutes % 1440) / 60);
  const mins = minutes % 60;
  if (days > 0) return `${days}d ${hours}h`;
  if (hours > 0) return `${hours}h ${mins}m`;
  return mins > 0 ? `${mins}m` : "<1m";
}
