import { addDays, differenceInCalendarDays, format, isValid, parseISO } from "date-fns";

import type { ISODate } from "./types";

export function toDate(iso: ISODate): Date {
  return parseISO(iso);
}

export function iso(date: Date): ISODate {
  return format(date, "yyyy-MM-dd");
}

export function shiftDay(value: ISODate, days: number): ISODate {
  return iso(addDays(parseISO(value), days));
}

export function fmtDate(value: ISODate | null | undefined, pattern = "EEE, MMM d"): string {
  if (!value) return "—";
  const date = parseISO(value);
  return isValid(date) ? format(date, pattern) : "—";
}

export function fmtDateTime(value: string | null | undefined): string {
  if (!value) return "—";
  const date = new Date(value);
  return isValid(date) ? format(date, "MMM d, h:mm a") : "—";
}

export function relativeDay(value: ISODate | null | undefined, today: ISODate): string {
  if (!value) return "Not scheduled";
  const diff = differenceInCalendarDays(parseISO(value), parseISO(today));
  if (diff === 0) return "Today";
  if (diff === 1) return "Tomorrow";
  if (diff === -1) return "Yesterday";
  if (diff > 1 && diff < 7) return format(parseISO(value), "EEEE");
  return fmtDate(value);
}

export function daysBetween(a: ISODate, b: ISODate): number {
  return differenceInCalendarDays(parseISO(b), parseISO(a));
}

export function fmtMinutes(minutes: number | null | undefined, compact = false): string {
  const value = Math.max(0, Math.round(minutes ?? 0));
  const h = Math.floor(value / 60);
  const m = value % 60;
  if (h === 0) return `${m}${compact ? "m" : " min"}`;
  if (m === 0) return `${h}h`;
  return `${h}h ${m}m`;
}

export function fmtHours(minutes: number): string {
  const hours = minutes / 60;
  return hours >= 10 ? `${Math.round(hours)}h` : `${hours.toFixed(1).replace(/\.0$/, "")}h`;
}

export function pct(value: number | null | undefined, digits = 0): string {
  if (value === null || value === undefined) return "—";
  return `${value.toFixed(digits)}%`;
}

export function greeting(date = new Date()): string {
  const hour = date.getHours();
  if (hour < 5) return "Burning the midnight oil";
  if (hour < 12) return "Good morning";
  if (hour < 17) return "Good afternoon";
  return "Good evening";
}

export function plural(count: number, word: string, pluralWord = `${word}s`): string {
  return `${count} ${count === 1 ? word : pluralWord}`;
}

export function fmtDuration(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${m}:${s.toString().padStart(2, "0")}`;
}
