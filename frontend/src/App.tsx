import { type ReactNode, Suspense, lazy } from "react";
import { Route, Routes } from "react-router";

import { AppShell } from "./components/AppShell";
import { AuthGate, Splash } from "./components/AuthGate";
import PrepTrackAI from "./components/PrepTrackAI";
import { TaskActionsProvider } from "./components/TaskActions";
import { PaidRoute, usePaymentRequiredListener } from "./components/Trial";
import { ButtonLink, Card, PageSkeleton } from "./components/ui";
import { errorMessage, useDayRollover, useMeta } from "./lib/queries";
import Dashboard from "./pages/Dashboard";

const Planner = lazy(() => import("./pages/Planner"));
const Roadmap = lazy(() => import("./pages/Roadmap"));
const Schedule = lazy(() => import("./pages/Schedule"));
const Progress = lazy(() => import("./pages/Progress"));
const Assessments = lazy(() => import("./pages/Assessments"));
const Revision = lazy(()=>import("./pages/Revision"));
const Questions = lazy(() => import("./pages/Questions"));
const AssessmentDetail = lazy(() => import("./pages/AssessmentDetail"));
const SettingsPage = lazy(() => import("./pages/Settings"));
const Onboarding = lazy(() => import("./pages/Onboarding"));

function NotFound() {
  return (
    <Card className="mx-auto mt-10 max-w-md p-8 text-center">
      <p className="font-display text-5xl font-medium text-accent">404</p>
      <h1 className="mt-3 font-display text-xl font-medium">This page isn't on the roadmap</h1>
      <p className="mt-2 text-sm text-ink-600">The link may be old. Head back to your dashboard.</p>
      <ButtonLink to="/" className="mt-5" variant="primary">
        Go to dashboard
      </ButtonLink>
    </Card>
  );
}

/** A learner without a plan picks their full-stack track before anything else. */
function OnboardingGate({ children }: { children: ReactNode }) {
  const { data: meta, error, refetch } = useMeta();
  if (error && !meta) return <Splash error={errorMessage(error)} onRetry={() => refetch()} />;
  if (!meta) return <Splash />;
  if (meta.needs_onboarding) {
    return (
      <Suspense fallback={<Splash />}>
        <Onboarding meta={meta} />
      </Suspense>
    );
  }
  return children;
}

export default function App() {
  return (
    <AuthGate>
      <OnboardingGate>
        <PrepTrack />
      </OnboardingGate>
    </AuthGate>
  );
}

function PrepTrack() {
  usePaymentRequiredListener();
  useDayRollover();
  return (
    <TaskActionsProvider>
      <AppShell>
        <Suspense fallback={<PageSkeleton />}>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/planner" element={<PaidRoute feature="The daily planner"><Planner /></PaidRoute>} />
            <Route path="/planner/:date" element={<PaidRoute feature="The daily planner"><Planner /></PaidRoute>} />
            <Route path="/roadmap" element={<Roadmap />} />
            <Route path="/schedule" element={<PaidRoute feature="The smart schedule"><Schedule /></PaidRoute>} />
            <Route path="/progress" element={<PaidRoute feature="The progress tracker"><Progress /></PaidRoute>} />
            <Route path="/assessments" element={<PaidRoute feature="Weekly assessments"><Assessments /></PaidRoute>} />
            <Route path="/assessments/:week" element={<PaidRoute feature="Weekly assessments"><AssessmentDetail /></PaidRoute>} />
            <Route path="/revision" element={<PaidRoute feature="Quick Revision"><Revision /></PaidRoute>} />
            <Route path="/questions" element={<PaidRoute feature="The interview question bank"><Questions /></PaidRoute>} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="*" element={<NotFound />} />
          </Routes>
        </Suspense>
      </AppShell>
      <PrepTrackAI />
    </TaskActionsProvider>
  );
}
