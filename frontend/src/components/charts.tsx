import clsx from "clsx";
import { addDays, differenceInCalendarDays, format, parseISO, startOfWeek } from "date-fns";
import { type ReactNode, useMemo, useState } from "react";
import {
  Area,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ComposedChart,
  Legend,
  Line,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { fmtDate, fmtMinutes } from "../lib/format";
import { useTheme } from "../lib/theme";
import type { BurnPoint, DaySeries, HeatCell, MonthStat, Track, TrackProgress, WeekStat, WeekdayStat } from "../lib/types";
import { WEEKLY_COLOR } from "./TrackIcon";

// SVG chart colors for each theme (matching the CSS tokens in index.css).
const LIGHT = {
  ink: "#1F1B16", accent: "#C2693E", sand: "#E4D8C5", sage: "#5E8C61", brick: "#B5483C", amber: "#C08A1E",
  tick: "#8C8276", label: "#6B6257", cursor: "rgba(239,231,218,0.45)",
};
const DARK: typeof LIGHT = {
  ink: "#F3ECE0", accent: "#D97C4E", sand: "#5F5446", sage: "#82B386", brick: "#E0705F", amber: "#DBA746",
  tick: "#978B7B", label: "#B2A694", cursor: "rgba(70,61,50,0.5)",
};
type Palette = typeof LIGHT;

export function useChartColors(): Palette {
  return useTheme() === "dark" ? DARK : LIGHT;
}

interface TooltipEntry {
  name?: string | number;
  value?: unknown;
  color?: string;
  fill?: string;
  stroke?: string;
  dataKey?: unknown;
  payload?: Record<string, unknown>;
}

export function ChartTooltip({
  active,
  payload,
  label,
  formatValue = (v) => fmtMinutes(v),
  formatLabel,
  hideZero = false,
}: {
  active?: boolean;
  payload?: ReadonlyArray<TooltipEntry>;
  label?: unknown;
  formatValue?: (value: number, name: string) => string;
  formatLabel?: (label: unknown, row?: Record<string, unknown>) => ReactNode;
  hideZero?: boolean;
}) {
  if (!active || !payload?.length) return null;
  const row = payload[0]?.payload;
  const entries = payload.filter((entry) => entry.value !== null && entry.value !== undefined && (!hideZero || Number(entry.value) !== 0));
  return (
    <div className="min-w-[160px] rounded-xl bg-white/95 px-3 py-2.5 text-[12px] shadow-[var(--shadow-lift)] ring-1 ring-sand-200 backdrop-blur">
      <div className="mb-1.5 font-semibold text-ink-900">{formatLabel ? formatLabel(label, row) : String(label ?? "")}</div>
      <div className="space-y-1">
        {entries.map((entry) => (
          <div key={String(entry.dataKey ?? entry.name)} className="flex items-center justify-between gap-4">
            <span className="flex items-center gap-1.5 text-ink-600">
              <span className="size-2 rounded-full" style={{ background: entry.color ?? entry.fill ?? entry.stroke }} />
              {String(entry.name)}
            </span>
            <span className="font-medium text-ink-900 tabular">{formatValue(Number(entry.value), String(entry.name))}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

const axisProps = (c: Palette) => ({ tickLine: false, axisLine: false, tick: { fill: c.tick, fontSize: 11 } }) as const;

/** Whole-hour ticks (in minutes) so axis labels never repeat, e.g. 0h 1h 2h 3h 4h. */
function hourTicks(maxMinutes: number, maxTicks = 6): number[] {
  const hours = Math.max(1, maxMinutes / 60);
  const step = [1, 2, 3, 5, 10, 20, 25, 50, 100, 200].find((s) => Math.ceil(hours / s) + 1 <= maxTicks) ?? 500;
  const top = Math.ceil(hours / step) * step;
  return Array.from({ length: top / step + 1 }, (_, i) => i * step * 60);
}

const hourLabel = (v: number) => `${Math.round(v / 60)}h`;

/** Planned vs completed minutes per day, with the daily limit as a reference line. */
export function DayBarsChart({ days, limit, height = 240 }: { days: DaySeries[]; limit: number; height?: number }) {
  const c = useChartColors();
  const data = days.map((d) => ({
    ...d,
    label: d.is_today ? "Today" : d.weekday,
    remaining: d.is_future || d.is_today ? Math.max(d.planned - d.completed_planned, 0) : 0,
  }));
  const ticks = hourTicks(Math.max(limit + 20, ...data.map((d) => Math.max(d.planned, d.completed))));
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} barGap={3} margin={{ top: 12, right: 4, left: -18, bottom: 0 }}>
        <CartesianGrid vertical={false} strokeDasharray="3 5" />
        <XAxis dataKey="label" {...axisProps(c)} />
        <YAxis {...axisProps(c)} width={44} ticks={ticks} domain={[0, ticks[ticks.length - 1]]} tickFormatter={hourLabel} />
        <Tooltip
          cursor={{ fill: c.cursor, radius: 8 }}
          content={<ChartTooltip formatLabel={(_, row) => fmtDate(String(row?.date ?? ""), "EEEE, MMM d")} />}
        />
        <ReferenceLine y={limit} stroke={c.accent} strokeDasharray="4 4" strokeOpacity={0.7} label={{ value: `${limit / 60}h limit`, position: "insideTopRight", fill: c.accent, fontSize: 10 }} />
        <Bar dataKey="planned" name="Planned" fill={c.sand} radius={[7, 7, 3, 3]} maxBarSize={30} />
        <Bar dataKey="completed" name="Studied" radius={[7, 7, 3, 3]} maxBarSize={30}>
          {data.map((d) => (
            <Cell key={d.date} fill={d.is_today ? c.accent : c.ink} />
          ))}
        </Bar>
        <Bar dataKey="missed" name="Missed" fill={c.brick} radius={[7, 7, 3, 3]} maxBarSize={12} />
      </BarChart>
    </ResponsiveContainer>
  );
}

/** Weekly study minutes vs the week's plan, with coverage % as a line. */
export function WeeklyTrendChart({ weeks, height = 260, showQuiz = true }: { weeks: WeekStat[]; height?: number; showQuiz?: boolean }) {
  const c = useChartColors();
  const ticks = hourTicks(Math.max(60, ...weeks.map((w) => Math.max(w.baseline_minutes, w.studied_minutes))));
  return (
    <ResponsiveContainer width="100%" height={height}>
      <ComposedChart data={weeks} margin={{ top: 12, right: 0, left: -18, bottom: 0 }}>
        <CartesianGrid vertical={false} strokeDasharray="3 5" />
        <XAxis dataKey="label" {...axisProps(c)} />
        <YAxis yAxisId="m" {...axisProps(c)} width={44} ticks={ticks} domain={[0, ticks[ticks.length - 1]]} tickFormatter={hourLabel} />
        <YAxis yAxisId="p" orientation="right" {...axisProps(c)} width={34} domain={[0, 100]} tickFormatter={(v: number) => `${v}%`} />
        <Tooltip
          cursor={{ fill: c.cursor }}
          content={
            <ChartTooltip
              formatValue={(v, name) => (name.includes("%") || name === "Quiz score" ? `${Math.round(v)}%` : fmtMinutes(v))}
              formatLabel={(label, row) => `Week ${String(label).replace("W", "")} · ${String(row?.theme ?? "")}`}
            />
          }
        />
        <Legend iconType="circle" iconSize={8} wrapperStyle={{ fontSize: 12, paddingTop: 8 }} />
        <Bar yAxisId="m" dataKey="baseline_minutes" name="Planned" fill={c.sand} radius={[7, 7, 3, 3]} maxBarSize={26} />
        <Bar yAxisId="m" dataKey="studied_minutes" name="Studied" fill={c.ink} radius={[7, 7, 3, 3]} maxBarSize={26} />
        <Line yAxisId="p" type="monotone" dataKey="coverage_percent" name="Coverage %" stroke={c.accent} strokeWidth={2.5} dot={{ r: 3, fill: c.accent }} />
        {showQuiz && <Line yAxisId="p" type="monotone" dataKey="quiz_score" name="Quiz score" stroke={c.sage} strokeWidth={2} strokeDasharray="5 4" dot={{ r: 3, fill: c.sage }} connectNulls />}
      </ComposedChart>
    </ResponsiveContainer>
  );
}

export function MonthlyChart({ months, tracks, height = 260 }: { months: MonthStat[]; tracks: Track[]; height?: number }) {
  const c = useChartColors();
  const data = months.map((m) => ({ ...m, ...m.by_track }));
  const ticks = hourTicks(Math.max(60, ...months.map((m) => m.studied_minutes)));
  return (
    <ResponsiveContainer width="100%" height={height}>
      <ComposedChart data={data} margin={{ top: 12, right: 0, left: -18, bottom: 0 }}>
        <CartesianGrid vertical={false} strokeDasharray="3 5" />
        <XAxis dataKey="title" {...axisProps(c)} tickFormatter={(v: string) => (v.length > 14 ? `${v.slice(0, 13)}…` : v)} />
        <YAxis yAxisId="m" {...axisProps(c)} width={44} ticks={ticks} domain={[0, ticks[ticks.length - 1]]} tickFormatter={hourLabel} />
        <YAxis yAxisId="p" orientation="right" {...axisProps(c)} width={34} domain={[0, 100]} tickFormatter={(v: number) => `${v}%`} />
        <Tooltip
          cursor={{ fill: c.cursor }}
          content={<ChartTooltip hideZero formatValue={(v, name) => (name.includes("%") ? `${Math.round(v)}%` : fmtMinutes(v))} />}
        />
        <Legend iconType="circle" iconSize={8} wrapperStyle={{ fontSize: 12, paddingTop: 8 }} />
        {tracks.map((t, i) => (
          <Bar key={t.slug} yAxisId="m" stackId="s" dataKey={t.slug} name={t.short_name} fill={t.color} radius={i === tracks.length - 1 ? [7, 7, 0, 0] : 0} maxBarSize={54} />
        ))}
        <Bar yAxisId="m" stackId="s" dataKey="weekly" name="Weekly" fill={WEEKLY_COLOR} maxBarSize={54} />
        <Line yAxisId="p" type="monotone" dataKey="coverage_percent" name="Coverage %" stroke={c.ink} strokeWidth={2.5} dot={{ r: 3.5, fill: c.ink }} />
      </ComposedChart>
    </ResponsiveContainer>
  );
}

/** Next N days: scheduled minutes stacked by track against each day's budget. */
export function LoadChart({ days, tracks, limit, height = 280 }: { days: DaySeries[]; tracks: Track[]; limit: number; height?: number }) {
  const c = useChartColors();
  const data = days.map((d) => ({ ...d, ...d.by_track, label: d.is_today ? "Today" : format(parseISO(d.date), "EEE d") }));
  const keys = [...tracks.map((t) => ({ key: t.slug, name: t.short_name, color: t.color })), { key: "weekly", name: "Weekly", color: WEEKLY_COLOR }];
  const ticks = hourTicks(Math.max(limit + 30, ...days.map((d) => Math.max(d.planned, d.capacity))));
  return (
    <ResponsiveContainer width="100%" height={height}>
      <ComposedChart data={data} margin={{ top: 12, right: 4, left: -18, bottom: 0 }}>
        <CartesianGrid vertical={false} strokeDasharray="3 5" />
        <XAxis dataKey="label" {...axisProps(c)} interval={days.length > 14 ? 1 : 0} angle={days.length > 10 ? -40 : 0} textAnchor={days.length > 10 ? "end" : "middle"} height={days.length > 10 ? 46 : 24} />
        <YAxis {...axisProps(c)} width={44} ticks={ticks} domain={[0, ticks[ticks.length - 1]]} tickFormatter={hourLabel} />
        <Tooltip
          cursor={{ fill: c.cursor }}
          content={<ChartTooltip hideZero formatLabel={(_, row) => `${fmtDate(String(row?.date ?? ""), "EEEE, MMM d")} · budget ${fmtMinutes(Number(row?.capacity ?? 0))}`} />}
        />
        <ReferenceLine y={limit} stroke={c.accent} strokeDasharray="4 4" label={{ value: "3h daily limit", position: "insideTopRight", fill: c.accent, fontSize: 10 }} />
        {keys.map((k, i) => (
          <Bar key={k.key} dataKey={k.key} name={k.name} stackId="load" fill={k.color} maxBarSize={28} radius={i === keys.length - 1 ? [6, 6, 0, 0] : 0} />
        ))}
        <Line type="stepAfter" dataKey="capacity" name="Budget" stroke={c.ink} strokeWidth={1.5} strokeDasharray="2 3" dot={false} />
      </ComposedChart>
    </ResponsiveContainer>
  );
}

export function BurndownChart({ points, deadline, height = 260 }: { points: BurnPoint[]; deadline: string; height?: number }) {
  const c = useChartColors();
  const data = points.map((p) => ({ ...p, label: format(parseISO(p.date), "MMM d") }));
  const ticks = hourTicks(Math.max(60, ...points.map((p) => Math.max(p.ideal, p.actual ?? 0, p.projected ?? 0))));
  return (
    <ResponsiveContainer width="100%" height={height}>
      <ComposedChart data={data} margin={{ top: 12, right: 8, left: -10, bottom: 0 }}>
        <defs>
          <linearGradient id="burnFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={c.accent} stopOpacity={0.25} />
            <stop offset="100%" stopColor={c.accent} stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid vertical={false} strokeDasharray="3 5" />
        <XAxis dataKey="label" {...axisProps(c)} minTickGap={36} />
        <YAxis {...axisProps(c)} width={50} ticks={ticks} domain={[0, ticks[ticks.length - 1]]} tickFormatter={hourLabel} />
        <Tooltip content={<ChartTooltip formatLabel={(_, row) => fmtDate(String(row?.date ?? ""), "EEE, MMM d")} />} />
        <Legend iconType="circle" iconSize={8} wrapperStyle={{ fontSize: 12, paddingTop: 8 }} />
        <Line type="linear" dataKey="ideal" name="Ideal pace" stroke={c.sand} strokeWidth={2} dot={false} strokeDasharray="6 5" />
        <Area type="monotone" dataKey="actual" name="Remaining work" stroke={c.accent} strokeWidth={2.5} fill="url(#burnFill)" dot={false} connectNulls={false} />
        <Line type="monotone" dataKey="projected" name="Your projection" stroke={c.ink} strokeWidth={2} strokeDasharray="3 4" dot={false} connectNulls />
        <ReferenceLine x={format(parseISO(deadline), "MMM d")} stroke={c.brick} strokeDasharray="3 3" label={{ value: "Deadline", position: "insideTopRight", fill: c.brick, fontSize: 10 }} />
      </ComposedChart>
    </ResponsiveContainer>
  );
}

export function TrackRadar({ tracks, height = 280 }: { tracks: TrackProgress[]; height?: number }) {
  const c = useChartColors();
  const data = tracks.map((t) => ({ ...t, label: t.short_name }));
  const max = Math.max(10, ...tracks.map((t) => Math.max(t.percent, t.expected_percent)));
  const domainMax = Math.min(100, Math.ceil((max * 1.15) / 5) * 5);
  return (
    <ResponsiveContainer width="100%" height={height}>
      <RadarChart data={data} outerRadius="72%">
        <PolarGrid stroke={c.sand} />
        <PolarAngleAxis dataKey="label" tick={{ fill: c.label, fontSize: 11.5, fontWeight: 500 }} />
        <PolarRadiusAxis domain={[0, domainMax]} tick={false} axisLine={false} />
        <Tooltip content={<ChartTooltip formatValue={(v) => `${v.toFixed(1)}%`} />} />
        <Radar dataKey="expected_percent" name="Expected by today" stroke={c.sand} fill={c.sand} fillOpacity={0.35} strokeWidth={1.5} />
        <Radar dataKey="percent" name="Completed" stroke={c.accent} fill={c.accent} fillOpacity={0.22} strokeWidth={2.5} />
        <Legend iconType="circle" iconSize={8} wrapperStyle={{ fontSize: 12 }} />
      </RadarChart>
    </ResponsiveContainer>
  );
}

export function WeekdayChart({ rows, height = 220 }: { rows: WeekdayStat[]; height?: number }) {
  const c = useChartColors();
  const data = rows.map((r) => ({ ...r, value: r.adherence_percent ?? 0 }));
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} margin={{ top: 12, right: 4, left: -18, bottom: 0 }}>
        <CartesianGrid vertical={false} strokeDasharray="3 5" />
        <XAxis dataKey="weekday" {...axisProps(c)} />
        <YAxis {...axisProps(c)} width={44} domain={[0, 100]} tickFormatter={(v: number) => `${v}%`} />
        <Tooltip
          cursor={{ fill: c.cursor }}
          content={<ChartTooltip formatValue={(v) => `${Math.round(v)}% on time`} formatLabel={(label, row) => `${String(label)} · ${Number(row?.missed_count ?? 0)} missed`} />}
        />
        <Bar dataKey="value" name="Done on time" radius={[7, 7, 3, 3]} maxBarSize={34}>
          {data.map((d) => (
            <Cell key={d.weekday} fill={d.adherence_percent === null ? c.sand : d.value >= 85 ? c.sage : d.value >= 65 ? c.amber : c.brick} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

const HEAT = ["var(--heat-0)", "var(--heat-1)", "var(--heat-2)", "var(--heat-3)", "var(--heat-4)"];

export function Heatmap({ cells, today }: { cells: HeatCell[]; today: string }) {
  const [hover, setHover] = useState<HeatCell | null>(null);
  const { columns, months } = useMemo(() => {
    if (!cells.length) return { columns: [] as (HeatCell | null)[][], months: [] as { index: number; label: string }[] };
    const first = parseISO(cells[0].date);
    const gridStart = startOfWeek(first, { weekStartsOn: 1 });
    const byDate = new Map(cells.map((c) => [c.date, c]));
    const last = parseISO(cells[cells.length - 1].date);
    const totalCols = Math.floor(differenceInCalendarDays(last, gridStart) / 7) + 1;
    const cols: (HeatCell | null)[][] = [];
    const labels: { index: number; label: string }[] = [];
    let lastMonth = -1;
    for (let c = 0; c < totalCols; c++) {
      const col: (HeatCell | null)[] = [];
      for (let r = 0; r < 7; r++) {
        const day = addDays(gridStart, c * 7 + r);
        col.push(byDate.get(format(day, "yyyy-MM-dd")) ?? null);
      }
      const monthDay = addDays(gridStart, c * 7);
      if (monthDay.getMonth() !== lastMonth) {
        labels.push({ index: c, label: format(addDays(monthDay, 6), "MMM") });
        lastMonth = monthDay.getMonth();
      }
      cols.push(col);
    }
    return { columns: cols, months: labels };
  }, [cells]);

  const count = columns.length;
  const grid = { gridTemplateColumns: `28px repeat(${count}, minmax(0, 1fr))` };
  return (
    <div>
      <div className="overflow-x-auto pb-1 no-scrollbar">
        <div className="min-w-full" style={{ minWidth: 28 + count * 14, maxWidth: 28 + count * 30 }}>
          <div className="mb-1.5 grid gap-[4px]" style={grid}>
            <span />
            {columns.map((_, c) => {
              const month = months.find((m) => m.index === c);
              return (
                <span key={c} className="overflow-visible text-[10.5px] font-medium whitespace-nowrap text-ink-500">
                  {month?.label ?? ""}
                </span>
              );
            })}
          </div>
          <div className="grid gap-[4px]" style={grid}>
            <div className="grid grid-rows-7 gap-[4px] text-[10px] text-ink-400">
              {["Mon", "", "Wed", "", "Fri", "", "Sun"].map((d, i) => (
                <span key={i} className="flex items-center">
                  {d}
                </span>
              ))}
            </div>
            {columns.map((col, c) => (
              <div key={c} className="grid grid-rows-7 gap-[4px]">
                {col.map((cell, r) =>
                  cell ? (
                    <button
                      key={r}
                      type="button"
                      onMouseEnter={() => setHover(cell)}
                      onFocus={() => setHover(cell)}
                      onMouseLeave={() => setHover(null)}
                      aria-label={`${fmtDate(cell.date)}: ${fmtMinutes(cell.minutes)} studied`}
                      className={clsx(
                        "aspect-square w-full cursor-default rounded-[5px] transition-transform hover:scale-115",
                        cell.level < 0 && "ring-1 ring-sand-200 ring-inset",
                        cell.missed_count > 0 && cell.level >= 0 && "ring-[1.5px] ring-brick/70 ring-inset",
                        cell.date === today && "outline-2 outline-offset-1 outline-ink-900",
                      )}
                      style={{ background: cell.level < 0 ? (cell.planned > 0 ? "var(--color-sand-50)" : "var(--color-white)") : HEAT[cell.level] }}
                    />
                  ) : (
                    <span key={r} className="aspect-square w-full" />
                  ),
                )}
              </div>
            ))}
          </div>
        </div>
      </div>
      <div className="mt-3 flex flex-wrap items-center justify-between gap-3 text-[11.5px] text-ink-500">
        <div className="min-h-[18px]">
          {hover ? (
            <span>
              <span className="font-medium text-ink-800">{fmtDate(hover.date, "EEEE, MMM d")}</span> ·{" "}
              {hover.level < 0
                ? `${fmtMinutes(hover.planned)} planned`
                : `${fmtMinutes(hover.minutes)} studied of ${fmtMinutes(hover.planned)} planned${hover.missed_count ? ` · ${hover.missed_count} missed` : ""}${hover.is_extended ? " · extended day" : ""}`}
            </span>
          ) : (
            "Hover a day to see details."
          )}
        </div>
        <div className="flex items-center gap-1.5">
          Less
          {HEAT.map((c) => (
            <span key={c} className="size-3 rounded-[3px]" style={{ background: c }} />
          ))}
          More
          <span className="ml-2 size-3 rounded-[3px] ring-[1.5px] ring-brick/70 ring-inset" /> Missed
        </div>
      </div>
    </div>
  );
}
