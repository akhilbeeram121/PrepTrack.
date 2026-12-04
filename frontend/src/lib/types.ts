export type ISODate = string;

export type TrackSlug = "dsa" | "core" | "python" | "java" | "design" | "ai" | "interview";
export type Stack = "python" | "java";

export interface Track {
  slug: TrackSlug;
  name: string;
  short_name: string;
  color: string;
  icon: string;
  description: string;
}

export interface VideoLink {
  title: string;
  url: string;
  site: string;
  channel: string;
}

export interface TopicBrief {
  id: number;
  slug: string;
  name: string;
  week: number;
  month: number;
  gfg_url?: string | null;
  videos?: VideoLink[];
}

export interface LinkItem {
  title: string;
  url: string;
  site?: string;
  difficulty?: string;
  topic?: string;
  track?: TrackSlug | null;
}

export type TaskStatus = "pending" | "completed" | "skipped";
export type TaskKind = "learn" | "practice" | "revise" | "project" | "mock" | "assessment" | "review" | "custom";

export interface Task {
  id: number;
  title: string;
  description: string;
  kind: TaskKind;
  kind_label: string;
  estimated_minutes: number;
  actual_minutes: number | null;
  priority: 1 | 2 | 3 | 4;
  priority_label: string;
  status: TaskStatus;
  planned_date: ISODate;
  scheduled_date: ISODate | null;
  completed_on: ISODate | null;
  completed_at: string | null;
  pinned: boolean;
  not_before: ISODate | null;
  missed_count: number;
  reschedule_count: number;
  is_custom: boolean;
  /** The other stack's lesson: complete any day, never counted in budgets or progress. */
  optional: boolean;
  is_revision: boolean;
  assessment_week: number | null;
  links: LinkItem[];
  notes: string;
  topic: TopicBrief | null;
  track: Track | null;
}

export interface TaskEvent {
  id: number;
  type: string;
  type_label: string;
  from_date: ISODate | null;
  to_date: ISODate | null;
  occurred_on: ISODate;
  created_at: string;
  note: string;
  task: { id: number; title: string; estimated_minutes: number; priority: number; track: Track | null };
}

export interface TaskWithEvents extends Task {
  events: TaskEvent[];
}

export interface PlanInfo {
  display_name: string;
  start_date: ISODate;
  deadline: ISODate;
  daily_limit: number;
  day_number: number;
  total_days: number;
  current_week: number;
  total_weeks: number;
  current_month: number;
  month_title: string;
  week_theme: string;
  days_left: number;
  time_elapsed_percent: number;
  is_demo: boolean;
  plan_over: boolean;
  not_started: boolean;
  stack: Stack;
  optional_stack: Stack;
}

export interface StackChoice {
  id: Stack;
  label: string;
}

export interface Access {
  /** free: the PrepTrack Pro switch is off, nothing about trials or plans exists. local: single-learner mode, always free. */
  status: "free" | "local" | "trial" | "expired" | "pro";
  trial_days: number;
  trial_ends_at: string | null;
  days_left: number | null;
  /** The paid-feature lock is switched on (Razorpay checkout works). */
  enforced: boolean;
  locked: boolean;
}

export interface Account {
  mode: "local" | "supabase";
  username: string | null;
  email: string | null;
  access: Access;
}

export interface Meta {
  app: { name: string; tagline: string };
  today: ISODate;
  csrf_token?: string;
  account: Account;
  stacks: StackChoice[];
  needs_onboarding: boolean;
  plan: PlanInfo | null;
  tracks: Track[];
  optional_tracks: Track[];
  limits: { min_daily: number; max_daily: number; max_extended_day: number };
}

/** Planner screens render only after onboarding, so their meta always has a plan. */
export type ReadyMeta = Meta & { plan: PlanInfo };

export interface DaySeries {
  date: ISODate;
  weekday: string;
  capacity: number;
  planned: number;
  completed: number;
  completed_planned: number;
  completed_count: number;
  scheduled: number;
  scheduled_count: number;
  missed: number;
  missed_count: number;
  by_track: Record<string, number>;
  is_today: boolean;
  is_future: boolean;
  is_extended: boolean;
}

export interface Completion {
  percent: number;
  completed_minutes: number;
  total_minutes: number;
  completed_tasks: number;
  total_tasks: number;
}

export interface StatusCounts {
  completed: number;
  pending: number;
  skipped: number;
  missed: number;
  missed_open: number;
  missed_events: number;
  overdue: number;
  postponed: number;
  postponed_minutes: number;
  postponed_by_you: number;
  rescheduled: number;
}

export interface TrackProgress extends Track {
  total_minutes: number;
  completed_minutes: number;
  expected_minutes: number;
  percent: number;
  expected_percent: number;
  lag_minutes: number;
  ahead_minutes: number;
  total_tasks: number;
  completed_tasks: number;
  missed_events: number;
  overflow_minutes: number;
  quiz_accuracy: number | null;
}

export interface Insight {
  id: string;
  tone: "positive" | "warning" | "critical" | "info";
  title: string;
  detail: string;
  action: { label: string; to: string } | null;
}

export interface Projection {
  status: "on_track" | "tight" | "at_risk";
  remaining_minutes: number;
  available_minutes: number;
  buffer_minutes: number;
  days_left: number;
  required_daily_minutes: number;
  pace_daily_minutes: number;
  projected_finish: ISODate | null;
  scheduled_finish: ISODate | null;
  overflow_count: number;
  overflow_minutes: number;
  deadline: ISODate;
}

export interface WeekStat {
  week: number;
  label: string;
  start: ISODate;
  end: ISODate;
  theme: string;
  baseline_minutes: number;
  covered_minutes: number;
  coverage_percent: number;
  studied_minutes: number;
  missed_minutes: number;
  missed_count: number;
  adherence_percent: number | null;
  quiz_score: number | null;
  by_track: Record<string, number>;
  is_current: boolean;
}

/** Today's budget line: what's done, what's still scheduled and what's free. */
export interface TodaySummary {
  capacity: number;
  default_limit: number;
  is_extended: boolean;
  planned_minutes: number;
  completed_minutes: number;
  completed_planned_minutes: number;
  scheduled_minutes: number;
  completed_tasks: number;
  pending_tasks: number;
  free_minutes: number;
}

/** GET /today/: the top bar's numbers, a few hundred bytes instead of the dashboard. */
export interface Today extends TodaySummary {
  today: ISODate;
  streak_days: number;
}

export interface Dashboard {
  today: ISODate;
  plan: PlanInfo;
  completion: Completion;
  counts: StatusCounts;
  today_summary: TodaySummary;
  study: {
    today_minutes: number;
    avg_7d: number;
    total_minutes: number;
    active_days: number;
    streak_days: number;
    best_streak: number;
  };
  this_week: DaySeries[];
  last_7_days: DaySeries[];
  weekly_trend: WeekStat[];
  tracks: TrackProgress[];
  today_tasks: Task[];
  upcoming: DaySeries[];
  assessment: { week: number; status: AssessmentStatus; best_score: number | null; due_date: ISODate | null };
  projection: Projection;
  insights: Insight[];
  focus: FocusArea[];
  week_topics: { id: number; name: string; track: Track; percent: number; status: TopicProgress["status"] }[];
}

export interface DayDetail {
  date: ISODate;
  today: ISODate;
  weekday: string;
  week: number;
  week_theme: string;
  is_today: boolean;
  is_past: boolean;
  is_future: boolean;
  in_plan: boolean;
  capacity: number;
  default_limit: number;
  is_extended: boolean;
  used_minutes: number;
  scheduled_minutes: number;
  free_minutes: number;
  tasks: Task[];
  missed: (Task & { missed_on: ISODate })[];
  snapshot: {
    planned_minutes: number;
    completed_minutes: number;
    missed_minutes: number;
    planned_count: number;
    completed_count: number;
    missed_count: number;
  } | null;
  week_strip: DaySeries[];
  next_up: Task[];
  plan_start: ISODate;
  deadline: ISODate;
  assignments: AssignmentGroup[];
  assignment_stats: { total: number; solved: number };
  assignment_review: boolean;
  optional_stack: Stack;
  optional_label: string;
  optional_lessons: Task[];
  optional_reason: string;
  optional_assignments: AssignmentGroup[];
  optional_assignment_stats: { total: number; solved: number };
}

export interface Budget {
  capacity: number;
  default_limit: number;
  used_minutes: number;
  scheduled_minutes: number;
  free_minutes: number;
  is_extended: boolean;
  pulled?: Task[];
}

export interface ScheduleOverview {
  today: ISODate;
  plan: PlanInfo;
  budget: Budget;
  days: DaySeries[];
  health: Projection;
  overflow: Task[];
  backlog: Task[];
  postponed: Task[];
  events: TaskEvent[];
}

export interface TopicProgress {
  id: number;
  slug: string;
  name: string;
  week: number;
  month: number;
  track: Track;
  total_tasks: number;
  completed_tasks: number;
  pending_tasks: number;
  total_minutes: number;
  completed_minutes: number;
  percent: number;
  lag_minutes: number;
  missed_events: number;
  open_missed: number;
  postponed_by_you: number;
  overflow_minutes: number;
  quiz_accuracy: number | null;
  quiz_questions: number;
  status: "done" | "behind" | "in_progress" | "upcoming" | "not_started";
  first_planned: ISODate;
  next_scheduled: ISODate | null;
  summary?: string;
  optional?: boolean;
}

export interface FocusArea {
  topic_id: number;
  topic: string;
  track: Track;
  week: number;
  score: number;
  severity: number;
  reasons: string[];
  suggestion: string;
}

export interface MonthStat {
  month: number;
  label: string;
  title: string;
  baseline_minutes: number;
  covered_minutes: number;
  studied_minutes: number;
  missed_minutes: number;
  coverage_percent: number;
  avg_quiz_score: number | null;
  by_track: Record<string, number>;
  weeks: number;
}

export interface HeatCell {
  date: ISODate;
  minutes: number;
  planned: number;
  missed_count: number;
  is_extended: boolean;
  level: number;
}

export interface WeekdayStat {
  weekday: string;
  days: number;
  planned_minutes: number;
  missed_minutes: number;
  missed_count: number;
  adherence_percent: number | null;
}

export interface BurnPoint {
  date: ISODate;
  ideal: number;
  actual: number | null;
  projected: number | null;
}

export interface Progress {
  today: ISODate;
  plan: PlanInfo;
  completion: Completion;
  counts: StatusCounts;
  projection: Projection;
  weekly: WeekStat[];
  monthly: MonthStat[];
  heatmap: HeatCell[];
  tracks: TrackProgress[];
  topics: TopicProgress[];
  weekday: WeekdayStat[];
  burndown: BurnPoint[];
  focus: FocusArea[];
  insights: Insight[];
  leftover_tasks: Task[];
  quiz_history: { week: number; score_percent: number; submitted_on: ISODate; attempt_id: number }[];
}

export interface RoadmapWeek {
  week: number;
  theme: string;
  start: ISODate;
  end: ISODate;
  status: "done" | "current" | "behind" | "upcoming";
  percent: number;
  total_minutes: number;
  completed_minutes: number;
  topics: TopicProgress[];
  optional_topics: TopicProgress[];
}

export interface RoadmapMonth {
  month: number;
  title: string;
  subtitle: string;
  start: ISODate;
  end: ISODate;
  percent: number;
  is_current: boolean;
  weeks: RoadmapWeek[];
}

export interface Roadmap {
  today: ISODate;
  plan: PlanInfo;
  tracks: Track[];
  optional_tracks: Track[];
  months: RoadmapMonth[];
}

export interface TopicDetail extends TopicBrief {
  summary: string;
  track: Track;
  importance: number;
  optional: boolean;
  resources: LinkItem[];
  videos: VideoLink[];
  practice_links: LinkItem[];
  percent: number;
  total_minutes: number;
  completed_minutes: number;
  quiz_accuracy: number | null;
  question_count: number;
  tasks: Task[];
  today: ISODate;
}

export type AssessmentStatus = "locked" | "open" | "completed";
export type QuizKind = "main" | "optional";

export interface AssessmentListItem {
  week: number;
  kind: QuizKind;
  title: string;
  theme: string;
  start: ISODate;
  end: ISODate;
  status: AssessmentStatus;
  attempts: number;
  best_score: number | null;
  last_score: number | null;
  last_attempt_id: number | null;
  question_count: number;
  topics: { id: number; name: string; track: TrackSlug }[];
  weak_topics: string[];
  interview_set: { total: number; solved: number };
  /** The other stack's quiz for the same week (only on main items). */
  optional?: AssessmentListItem;
}

export interface QuizStats {
  taken: number;
  average: number | null;
  best: number | null;
  weak_topics: { topic_id: number; name: string; correct: number; total: number; percent: number }[];
}

export interface AssessmentList {
  today: ISODate;
  current_week: number;
  stack: Stack;
  optional_stack: Stack;
  items: (AssessmentListItem & { optional: AssessmentListItem })[];
  stats: QuizStats;
  optional_stats: QuizStats;
}

export interface TopicBreakdown {
  topic_id: number;
  topic_name: string;
  track: TrackSlug;
  correct: number;
  total: number;
  percent: number;
}

export interface AttemptSummary {
  id: number;
  week: number;
  kind: QuizKind;
  score_percent: number;
  correct_count: number;
  total_count: number;
  duration_seconds: number;
  submitted_at: string;
  submitted_on: ISODate;
  topic_breakdown: TopicBreakdown[];
  weak_topics: TopicBreakdown[];
}

export interface QuizQuestion {
  id: number;
  prompt: string;
  options: string[];
  topic_id: number;
  topic_name: string;
  track: TrackSlug;
  difficulty: string;
}

export interface AssessmentDetail {
  week: number;
  kind: QuizKind;
  stack: Stack;
  optional_stack: Stack;
  theme: string;
  title: string;
  start: ISODate;
  end: ISODate;
  status: AssessmentStatus;
  today: ISODate;
  unlocks_on?: ISODate;
  generation?: number;
  generated_at?: string;
  topics: { id: number; name: string; track: Track }[];
  questions: QuizQuestion[];
  mock_links: LinkItem[];
  attempts: AttemptSummary[];
  revision_tasks: Task[];
  interview_set: InterviewSet;
}

export interface QuestionResult {
  question_id: number;
  prompt: string;
  options: string[];
  chosen_index: number | null;
  correct_index: number;
  is_correct: boolean;
  explanation: string;
  topic_id: number;
  topic_name: string;
  track: TrackSlug;
}

export interface AttemptDetail extends AttemptSummary {
  title: string;
  results: QuestionResult[];
  revision_tasks: Task[];
}

export interface PlanSettings {
  display_name: string;
  stack: Stack;
  optional_stack: Stack;
  stacks: StackChoice[];
  start_date: ISODate;
  deadline: ISODate;
  daily_limit_minutes: number;
  min_daily_limit: number;
  max_daily_limit: number;
  is_demo: boolean;
  timezone: string;
  today: ISODate;
  min_deadline: ISODate;
  max_deadline: ISODate;
}

// ----------------------------------------------------------------------------- interview practice

export type Difficulty = "Easy" | "Medium" | "Hard";
export type QuestionOrigin = "report" | "tagged";
export type QuestionPick = "expected" | "asked";
export type QuestionSort = "company" | "topic" | "expected" | "difficulty" | "title";

export interface PracticeQuestion {
  key: string;
  title: string;
  url: string;
  site: string;
  difficulty: Difficulty;
  origin: QuestionOrigin;
  evidence: string;
  companies: string[];
  company_scores: Record<string, number>;
  recency: Record<string, string>;
  expected: number | null;
  premium: boolean | null;
  topics: string[];
  topic_slug: string;
  topic: string;
  category: string;
  track: TrackSlug;
  tags: string[];
  prompt: string | null;
  hint: string | null;
  gfg_url: string | null;
  solved: boolean;
  solution: string;
  group?: string | null;
  score?: number | null;
  pick?: QuestionPick;
  primary?: boolean;
}

export interface QuestionDataset {
  installed: boolean;
  imported_at: string | null;
  problems: number;
  premium_checked: boolean;
  source_url: string;
  source_name: string;
  command: string;
}

export interface QuestionBank {
  items: PracticeQuestion[];
  groups: Record<string, number>;
  total: number;
  questions: number;
  page: number;
  pages: number;
  page_size: number;
  facets: {
    companies: { name: string; count: number }[];
    topics: { slug: string; name: string; category: string; week: number; count: number }[];
    categories: { name: string; count: number }[];
    difficulties: { name: Difficulty; count: number }[];
  };
  stats: { total: number; solved: number; reports: number; tagged: number };
  dataset: QuestionDataset;
  recency_labels: Record<string, string>;
  /** Filters as the server applied them (another stack's topic opens this stack's match). */
  applied: { topic: string; category: string };
}

export interface AssignmentGroup {
  topic_slug: string;
  topic_name: string;
  gfg_url: string | null;
  questions: PracticeQuestion[];
}

export interface InterviewSet {
  total: number;
  solved: number;
  kind?: QuizKind;
  groups: AssignmentGroup[];
}

// ----------------------------------------------------------------------------- PrepTrack AI

export interface AIStatus {
  provider: string;
  provider_label: string;
  model: string;
  label: string;
  state: string;
  detail: string;
  /** FreeLLMAPI: the provider/model its router actually used. */
  routed_via?: string;
}

export interface AutoModel {
  id: string;
  label: string;
}

export interface AIProvider {
  id: string;
  label: string;
  cost: string;
  key_url: string;
  model: string;
  default_model: string;
  has_key: boolean;
  key_hint: string;
  key_source: "" | "saved" | "environment";
  base_url?: string;
  default_base_url?: string;
  install_url?: string;
  repo_url?: string;
  auto_models?: AutoModel[];
}

export interface AIConfig {
  provider: string;
  providers: AIProvider[];
  storage: string;
  hosted: boolean;
}

export interface AIProbe {
  ok: boolean;
  status: AIStatus;
  models: string[];
  config: AIConfig;
}

// ----------------------------------------------------------------------------- sign-in and billing

export interface AuthConfig {
  mode: "local" | "supabase";
  supabase_url: string | null;
  supabase_anon_key: string | null;
  login_domain: string | null;
}

export interface SecuritySettings {
  username: string | null;
  security_question: string | null;
  suggested_questions: string[];
}

export interface BillingPlan {
  code: "monthly" | "yearly";
  label: string;
  amount: number;
  days: number;
  price: string;
  period: string;
}

export interface BillingOverview {
  configured: boolean;
  currency: string;
  refundable: boolean;
  plans: BillingPlan[];
  subscription: { active: boolean; plan_code: string; current_period_end: string | null };
  payments: { plan_code: string; amount: number; currency: string; paid_at: string | null; period_end: string | null; payment_id: string | null }[];
}

export interface CheckoutOrder {
  key_id: string;
  order_id: string;
  amount: number;
  currency: string;
  name: string;
  description: string;
  prefill: { email: string };
}
