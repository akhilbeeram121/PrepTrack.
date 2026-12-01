import { Braces, CalendarCheck, Coffee, Cpu, Layers, Mic, Sparkles, SquareTerminal } from "lucide-react";

import type { Track } from "../lib/types";

const ICONS = {
  braces: Braces,
  cpu: Cpu,
  coffee: Coffee,
  layers: Layers,
  sparkles: Sparkles,
  mic: Mic,
  terminal: SquareTerminal,
} as const;

export const WEEKLY_COLOR = "#8C8276";

type IconTrack = Pick<Track, "icon"> & { slug?: string };

export function TrackIcon({ track, className = "size-4" }: { track: IconTrack | null | undefined; className?: string }) {
  // Plans created before the Python track had its own icon stored "braces" for it.
  const name = track?.slug === "python" ? "terminal" : track?.icon;
  const Icon = track ? (ICONS[name as keyof typeof ICONS] ?? Braces) : CalendarCheck;
  return <Icon className={className} />;
}

export function TrackChip({ track, size = "md" }: { track: Track | null | undefined; size?: "sm" | "md" }) {
  const color = track?.color ?? WEEKLY_COLOR;
  return (
    <span
      className={
        size === "sm"
          ? "inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[11px] font-medium"
          : "inline-flex items-center gap-1.5 rounded-lg px-2 py-0.5 text-[11.5px] font-medium"
      }
      style={{ color, background: `${color}14`, boxShadow: `inset 0 0 0 1px ${color}22` }}
    >
      <TrackIcon track={track} className={size === "sm" ? "size-3" : "size-3.5"} />
      {track?.short_name ?? "Weekly"}
    </span>
  );
}

export function trackColor(slug: string | null | undefined, tracks: Track[] | undefined): string {
  return tracks?.find((t) => t.slug === slug)?.color ?? WEEKLY_COLOR;
}
