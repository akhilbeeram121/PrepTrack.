import { Suspense, lazy } from "react";
import { Route, Routes } from "react-router";

import { AppShell } from "./components/AppShell";
import PrepTrackAI from "./components/PrepTrackAI";
import { TaskActionsProvider } from "./components/TaskActions";
import { ButtonLink, Card, PageSkeleton } from "./components/ui";
import Dashboard from "./pages/Dashboard";

const Planner = lazy(() => import("./pages/Planner"));
const Roadmap = lazy(() => import("./pages/Roadmap"));
const Schedule = lazy(() => import("./pages/Schedule"));
const Progress = lazy(() => import("./pages/Progress"));
const Assessments = lazy(() => import("./pages/Assessments"));
const Questions = lazy(() => import("./pages/Questions"));
const AssessmentDetail = lazy(() => import("./pages/AssessmentDetail"));
const SettingsPage = lazy(() => import("./pages/Settings"));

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

export default function App() {
  return (
    <TaskActionsProvider>
      <AppShell>
        <Suspense fallback={<PageSkeleton />}>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/planner" element={<Planner />} />
            <Route path="/planner/:date" element={<Planner />} />
            <Route path="/roadmap" element={<Roadmap />} />
            <Route path="/schedule" element={<Schedule />} />
            <Route path="/progress" element={<Progress />} />
            <Route path="/assessments" element={<Assessments />} />
            <Route path="/assessments/:week" element={<AssessmentDetail />} />
            <Route path="/questions" element={<Questions />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="*" element={<NotFound />} />
          </Routes>
        </Suspense>
      </AppShell>
      <PrepTrackAI />
    </TaskActionsProvider>
  );
}
