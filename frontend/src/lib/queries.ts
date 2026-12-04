import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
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
  TopicDetail,
} from "./types";

export const keys = {
  meta: ["meta"] as const,
  dashboard: ["dashboard"] as const,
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

export function useMeta() {
  return useQuery({
    queryKey: keys.meta,
    queryFn: async () => {
      const meta = await api.get<Meta>("/meta/");
      api.rememberToken(meta.csrf_token);
      return meta;
    },
    refetchInterval: 5 * 60_000,
  });
}

export const useDashboard = () => useQuery({ queryKey: keys.dashboard, queryFn: () => api.get<Dashboard>("/dashboard/") });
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
  useQuery({ queryKey: ["questions", params], queryFn: () => api.get<QuestionBank>(`/practice/?${params}`), placeholderData: keepPreviousData });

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
    onError: (error) => {
      toast.error(errorMessage(error));
      client.invalidateQueries();
    },
    onSettled: () => {
      for (const prefix of ["questions", "day", "assessment", "assessments"]) client.invalidateQueries({ queryKey: [prefix] });
    },
  });
}

/** Everything depends on the schedule, so refresh all cached views after a change. */
export function useRefreshAll() {
  const client = useQueryClient();
  return () => client.invalidateQueries();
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
    onSettled: () => client.invalidateQueries(),
  });
}

export function useMoveTask() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ task, date, extend }: { task: Task; date: string; extend?: boolean }) =>
      api.post<Task>(`/tasks/${task.id}/move/`, { date, extend: !!extend }),
    onSuccess: () => client.invalidateQueries(),
  });
}

export function useExtendToday() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ extra, pull = true }: { extra: number; pull?: boolean }) =>
      api.post<Budget>("/today/extend/", { extra_minutes: extra, pull }),
    onSuccess: () => client.invalidateQueries(),
    onError: (error) => toast.error(errorMessage(error)),
  });
}

export function useSetBudget() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (minutes: number) => api.post<Budget>("/today/budget/", { minutes }),
    onSuccess: () => client.invalidateQueries(),
    onError: (error) => toast.error(errorMessage(error)),
  });
}

export function useResetBudget() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => api.post<Budget>("/today/reset-budget/"),
    onSuccess: () => client.invalidateQueries(),
    onError: (error) => toast.error(errorMessage(error)),
  });
}

export function usePullNext() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => api.post<Budget>("/today/pull-next/"),
    onSuccess: () => client.invalidateQueries(),
    onError: (error) => toast.error(errorMessage(error)),
  });
}

export function useUpdateTask() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...body }: { id: number } & Partial<Pick<Task, "title" | "notes" | "estimated_minutes" | "actual_minutes" | "priority" | "description">>) =>
      api.patch<Task>(`/tasks/${id}/`, body),
    onSuccess: () => client.invalidateQueries(),
    onError: (error) => toast.error(errorMessage(error)),
  });
}

export function useCreateTask() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (body: { title: string; estimated_minutes: number; priority: number; planned_date: string; track: string | null; description: string }) =>
      api.post<Task>("/tasks/", body),
    onSuccess: () => client.invalidateQueries(),
    onError: (error) => toast.error(errorMessage(error)),
  });
}

export function useDeleteTask() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => api.delete<void>(`/tasks/${id}/`),
    onSuccess: () => client.invalidateQueries(),
    onError: (error) => toast.error(errorMessage(error)),
  });
}
