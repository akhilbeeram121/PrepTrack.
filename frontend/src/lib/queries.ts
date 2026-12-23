import { keepPreviousData, useMutation, useQuery, useQueryClient, type QueryClient } from "@tanstack/react-query";
import { useEffect } from "react";
import { toast } from "sonner";

import { api, ApiError } from "./api";
import type {
  AssessmentDetail,
  AssessmentList,
  AttemptDetail,
  BillingOverview,
  Budget,
  CheckoutOrder,
  Dashboard,
  DayDetail,
  Meta,
  PlanSettings,
  PracticeQuestion,
  Progress,
  QuizKind,
  QuestionBank,
  Roadmap,
  ScheduleOverview,
  Task,
  TaskStatus,
  TaskWithEvents,
  Today,
  TopicDetail,
} from "./types";

export const keys = {
  meta: ["meta"] as const,
  dashboard: ["dashboard"] as const,
  today: ["today"] as const,
  day: (date: string) => ["day", date] as const,
  schedule: ["schedule"] as const,
  progress: ["progress"] as const,
  roadmap: ["roadmap"] as const,
  topic: (id: number) => ["topic", id] as const,
  task: (id: number) => ["task", id] as const,
  assessments: ["assessments"] as const,
  assessment: (week: number, kind: QuizKind = "main") => ["assessment", week, kind] as const,
  attempt: (id: number) => ["attempt", id] as const,
  settings: ["settings"] as const,
  billing: ["billing"] as const,
};

/** Account, plan window and tracks. Changes only through settings, onboarding, reset or
 * billing writes (which refresh it) and at the day rollover (see useDayRollover). */
export function useMeta() {
  return useQuery({
    queryKey: keys.meta,
    queryFn: async () => {
      const meta = await api.get<Meta>("/meta/");
      api.rememberToken(meta.csrf_token);
      return meta;
    },
  });
}

export const useDashboard = () => useQuery({ queryKey: keys.dashboard, queryFn: () => api.get<Dashboard>("/dashboard/") });
/** The top bar's numbers; `enabled: false` where the bar is not shown (small screens). */
export const useToday = (enabled = true) => useQuery({ queryKey: keys.today, queryFn: () => api.get<Today>("/today/"), enabled });
export const useDay = (date: string) =>
  useQuery({ queryKey: keys.day(date), queryFn: () => api.get<DayDetail>(`/day/${date}/`), placeholderData: keepPreviousData });
export const useSchedule = () => useQuery({ queryKey: keys.schedule, queryFn: () => api.get<ScheduleOverview>("/schedule/") });
export const useProgress = (enabled = true) => useQuery({ queryKey: keys.progress, queryFn: () => api.get<Progress>("/progress/"), enabled });
export const useRoadmap = () => useQuery({ queryKey: keys.roadmap, queryFn: () => api.get<Roadmap>("/roadmap/") });
export const useTopic = (id: number | null) =>
  useQuery({ queryKey: keys.topic(id ?? 0), queryFn: () => api.get<TopicDetail>(`/topics/${id}/`), enabled: !!id });
export const useTask = (id: number | null) =>
  useQuery({ queryKey: keys.task(id ?? 0), queryFn: () => api.get<TaskWithEvents>(`/tasks/${id}/`), enabled: !!id });
export const useAssessments = () => useQuery({ queryKey: keys.assessments, queryFn: () => api.get<AssessmentList>("/assessments/") });
export const useAssessment = (week: number, kind: QuizKind = "main") =>
  useQuery({
    queryKey: keys.assessment(week, kind),
    queryFn: () => api.get<AssessmentDetail>(`/assessments/${week}/${kind === "optional" ? "optional/" : ""}`),
  });
export const useAttempt = (id: number | null) =>
  useQuery({ queryKey: keys.attempt(id ?? 0), queryFn: () => api.get<AttemptDetail>(`/attempts/${id}/`), enabled: !!id });
export const useSettings = () => useQuery({ queryKey: keys.settings, queryFn: () => api.get<PlanSettings>("/settings/") });
export const useBilling = () => useQuery({ queryKey: keys.billing, queryFn: () => api.get<BillingOverview>("/billing/") });
export const createOrder = (plan: string) => api.post<CheckoutOrder>("/billing/order/", { plan });
export const useQuestionBank = (params: string) =>
  useQuery({ queryKey: ["questions", params], queryFn: ({signal}) => api.get<QuestionBank>(`/practice/?${params}`, signal), placeholderData: keepPreviousData });

/** Load solved question URLs and topic facets in one request (paginating only past 100 solved). */
export function useRevisionBank() {
  const client = useQueryClient();
  const cached = client
    .getQueriesData<QuestionBank>({ queryKey: ["questions"] })
    .map(([, data]) => data)
    .find((data): data is QuestionBank => {
      if (!data?.facets?.topics || !data.stats) return false;
      if (data.stats.solved === 0) return true;
      const visible = data.items.filter((item) => item.solved);
      return new Set(visible.map((item) => item.key)).size === data.stats.solved;
    });

  const solved = useQuery({
    queryKey: ["questions", "revision-solved-urls"],
    enabled: !cached,
    queryFn: async ({ signal }) => {
      const urls: string[] = [];
      let topics: QuestionBank["facets"]["topics"] | undefined;
      for (let page = 1; ; page++) {
        const result = await api.get<QuestionBank>(
          `/practice/?sort=title&status=solved&page_size=100&page=${page}`, signal,
        );
        if (!topics) topics = result.facets.topics;
        urls.push(...result.items.map((item) => item.url));
        if (page >= result.pages) return { urls, topics };
      }
    },
  });

  return {
    topics: cached?.facets.topics ?? solved.data?.topics,
    urls: cached ? cached.items.filter((item) => item.solved).map((item) => item.url) : solved.data?.urls ?? [],
    failed: !cached && solved.isError,
    retry: () => solved.refetch(),
  };
}

type Solved = { key: string; solved?: boolean; solution?: string };

/** Practice state shows up in the bank, the planner and weekly sets; patch every copy. */
function patchQuestions(value: unknown, change: Solved): unknown {
  if (Array.isArray(value)) return value.map((v) => patchQuestions(v, change));
  if (!value || typeof value !== "object") return value;
  const record = value as Record<string, unknown>;
  if (record.key === change.key && "solved" in record) {
    return {
      ...record,
      ...(change.solved === undefined ? {} : { solved: change.solved }),
      ...(change.solution === undefined ? {} : { solution: change.solution }),
    };
  }
  let changed = false;
  const next: Record<string, unknown> = {};
  for (const [field, inner] of Object.entries(record)) {
    const patched = field === "items" || field === "assignments" || field === "groups" || field === "questions" || field === "interview_set" ? patchQuestions(inner, change) : inner;
    changed ||= patched !== inner;
    next[field] = patched;
  }
  return changed ? next : value;
}

export function useSolveQuestion() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ key, ...body }: Solved) => api.patch<PracticeQuestion>(`/practice/${encodeURIComponent(key)}/`, body),
    onMutate: (change) => {
      for (const prefix of ["questions", "day", "assessment"]) client.setQueriesData({ queryKey: [prefix] }, (old: unknown) => patchQuestions(old, change));
    },
    onError: (error) => toast.error(errorMessage(error)),
    onSettled: () => {
      // Also undoes the optimistic patch when the save failed.
      for (const prefix of ["questions", "day", "assessment", "assessments"]) client.invalidateQueries({ queryKey: [prefix] });
    },
  });
}

/** Every view that reads the schedule or progress. Task and budget changes refresh these and
 * nothing else: meta, settings, billing, the question bank, account and tutor state are left
 * alone because such changes never affect them (each API call costs database egress). */
const PLAN_KEYS = ["dashboard", "today", "day", "schedule", "progress", "roadmap", "task", "assessments", "assessment", "attempt"];

export function invalidatePlan(client: QueryClient) {
  return Promise.all(PLAN_KEYS.map((key) => client.invalidateQueries({ queryKey: [key] })));
}

const localDate = () => {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
};

/**
 * Cached views stay fresh for minutes and are not refetched on every tab switch, so this hook
 * covers the one change that happens on its own: the date. When the device's local date
 * differs from the one at the last check (the tab was hidden over midnight, or the midnight
 * timer fires) every cached view is refetched. It compares device date to device date, not
 * to the server's `today`, so a learner in another time zone isn't refetching on every focus.
 */
export function useDayRollover() {
  const client = useQueryClient();
  useEffect(() => {
    let seen = localDate();
    let timer: ReturnType<typeof setTimeout>;
    const check = () => {
      const now = localDate();
      if (now !== seen) {
        seen = now;
        client.invalidateQueries();
      }
    };
    const schedule = () => {
      const next = new Date();
      next.setHours(24, 0, 1, 0); // one second past the next local midnight
      timer = setTimeout(() => {
        check();
        schedule();
      }, next.getTime() - Date.now());
    };
    const onVisible = () => document.visibilityState === "visible" && check();
    document.addEventListener("visibilitychange", onVisible);
    schedule();
    return () => {
      document.removeEventListener("visibilitychange", onVisible);
      clearTimeout(timer);
    };
  }, [client]);
}

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  if (error instanceof Error) return error.message;
  return "Something went wrong.";
}

type TaskAction = "complete" | "reopen" | "skip" | "unskip";

export function useTaskAction() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ task, action, actual }: { task: Task; action: TaskAction; actual?: number }) =>
      api.post<Task>(`/tasks/${task.id}/${action}/`, action === "complete" && actual ? { actual_minutes: actual } : {}),
    onMutate: async ({ task, action }) => {
      // Optimistic checkbox: flip the status everywhere the task is shown.
      const status: TaskStatus = action === "complete" ? "completed" : action === "skip" ? "skipped" : "pending";
      const patch = (list: Task[] | undefined): Task[] | undefined => list?.map((t) => (t.id === task.id ? { ...t, status } : t));
      client.setQueriesData<DayDetail>({ queryKey: ["day"] }, (old) =>
        old ? { ...old, tasks: patch(old.tasks) ?? [], optional_lessons: patch(old.optional_lessons) ?? [] } : old,
      );
      client.setQueryData<Dashboard>(keys.dashboard, (old) => (old ? { ...old, today_tasks: patch(old.today_tasks) ?? [] } : old));
    },
    onSuccess: (updated, { action }) => {
      if (updated.optional && (action === "complete" || action === "reopen")) {
        toast.success(action === "complete" ? "Optional lesson done" : "Marked as not done", {
          description: "Optional work never changes your daily budget or plan progress.",
        });
      }
    },
    onError: (error) => {
      toast.error(errorMessage(error));
    },
    onSettled: () => invalidatePlan(client),
  });
}

export function useMoveTask() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ task, date, extend }: { task: Task; date: string; extend?: boolean }) =>
      api.post<Task>(`/tasks/${task.id}/move/`, { date, extend: !!extend }),
    onSuccess: () => invalidatePlan(client),
  });
}

export function useExtendToday() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ extra, pull = true }: { extra: number; pull?: boolean }) =>
      api.post<Budget>("/today/extend/", { extra_minutes: extra, pull }),
    onSuccess: () => invalidatePlan(client),
    onError: (error) => toast.error(errorMessage(error)),
  });
}

export function useSetBudget() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (minutes: number) => api.post<Budget>("/today/budget/", { minutes }),
    onSuccess: () => invalidatePlan(client),
    onError: (error) => toast.error(errorMessage(error)),
  });
}

export function useResetBudget() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => api.post<Budget>("/today/reset-budget/"),
    onSuccess: () => invalidatePlan(client),
    onError: (error) => toast.error(errorMessage(error)),
  });
}

export function usePullNext() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => api.post<Budget>("/today/pull-next/"),
    onSuccess: () => invalidatePlan(client),
    onError: (error) => toast.error(errorMessage(error)),
  });
}

export function useUpdateTask() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...body }: { id: number } & Partial<Pick<Task, "title" | "notes" | "estimated_minutes" | "actual_minutes" | "priority" | "description">>) =>
      api.patch<Task>(`/tasks/${id}/`, body),
    onSuccess: () => invalidatePlan(client),
    onError: (error) => toast.error(errorMessage(error)),
  });
}

export function useCreateTask() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (body: { title: string; estimated_minutes: number; priority: number; planned_date: string; track: string | null; description: string }) =>
      api.post<Task>("/tasks/", body),
    onSuccess: () => invalidatePlan(client),
    onError: (error) => toast.error(errorMessage(error)),
  });
}

export function useDeleteTask() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => api.delete<void>(`/tasks/${id}/`),
    onSuccess: (_data, id) => {
      // Remove the deleted task query immediately so an open TaskSheet never refetches a 404.
      client.removeQueries({ queryKey: keys.task(id) });
      return Promise.all(
        PLAN_KEYS.filter((key) => key !== "task").map((key) => client.invalidateQueries({ queryKey: [key] })),
      );
    },
    onError: (error) => toast.error(errorMessage(error)),
  });
}
