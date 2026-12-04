import "@fontsource-variable/inter";
import "@fontsource-variable/fraunces";
import "./index.css";
import "./lib/theme";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router";
import { Toaster } from "sonner";

import App from "./App";
import { ApiError } from "./lib/api";

// Every API call costs database egress on the server, so cached views are reused for a few
// minutes and are not refetched on each tab switch. Writes refresh what they change
// (invalidatePlan), and useDayRollover refreshes everything when the date changes.
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60_000,
      refetchOnWindowFocus: false,
      retry: (count, error) => !(error instanceof ApiError && error.status < 500) && count < 2,
    },
  },
});

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <App />
        <Toaster
          position="top-center"
          toastOptions={{
            classNames: {
              toast: "!rounded-2xl !border !border-sand-200 !bg-white !text-ink-900 !shadow-[var(--shadow-lift)] !font-sans",
              description: "!text-ink-600",
              actionButton: "!bg-ink-900 !text-sand-50 !rounded-lg",
            },
          }}
        />
      </BrowserRouter>
    </QueryClientProvider>
  </StrictMode>,
);
