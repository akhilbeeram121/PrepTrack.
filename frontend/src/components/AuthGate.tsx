import type { Session, SupabaseClient } from "@supabase/supabase-js";
import { useQueryClient } from "@tanstack/react-query";
import { type ReactNode, Suspense, lazy, useEffect, useMemo, useRef, useState } from "react";

import { api } from "../lib/api";
import { AuthContext, type AuthInfo, authSetup } from "../lib/auth";
import { Button } from "./ui";

const SignIn = lazy(() => import("../pages/SignIn"));

type Gate =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "local" }
  | { kind: "signed-out"; client: SupabaseClient }
  | { kind: "recovery"; client: SupabaseClient }
  | { kind: "signed-in"; client: SupabaseClient; session: Session };

export function Splash({ error, onRetry }: { error?: string; onRetry?: () => void }) {
  return (
    <div className="grid min-h-dvh place-items-center bg-canvas px-6">
      <div className="text-center" role={error ? "alert" : "status"}>
        <p className="font-display text-3xl font-medium text-ink-900">
          PrepTrack<span className="text-accent">.</span>
        </p>
        {error ? (
          <>
            <p className="mt-3 text-sm text-ink-600">{error}</p>
            {onRetry && <Button className="mt-4" onClick={onRetry}>Try again</Button>}
          </>
        ) : (
          <p className="mt-3 text-sm text-ink-500">Loading your plan…</p>
        )}
      </div>
    </div>
  );
}

/**
 * Local mode renders the app straight away. Multi-user mode requires a Supabase session:
 * every API call then carries its access token, and switching accounts clears every cached
 * response so one learner never sees another learner's data.
 */
export function AuthGate({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [gate, setGate] = useState<Gate>({ kind: "loading" });
  const [attempt, setAttempt] = useState(0);
  const userId = useRef<string | null | undefined>(undefined);

  useEffect(() => {
    let active = true;
    let unsubscribe = () => {};
    authSetup().then(
      ({ client }) => {
        if (!active) return;
        if (!client) {
          api.useAuth(null);
          setGate({ kind: "local" });
          return;
        }
        api.useAuth({
          token: async () => (await client.auth.getSession()).data.session?.access_token ?? null,
          refresh: async () => (await client.auth.refreshSession()).data.session?.access_token ?? null,
          signedOut: () => void client.auth.signOut({ scope: "local" }),
        });
        const { data } = client.auth.onAuthStateChange((event, session) => {
          const id = session?.user.id ?? null;
          if (userId.current !== undefined && userId.current !== id) queryClient.clear();
          userId.current = id;
          if (event === "PASSWORD_RECOVERY") {
            setGate({ kind: "recovery", client });
            return;
          }
          setGate((previous) =>
            previous.kind === "recovery" && session ? previous : session ? { kind: "signed-in", client, session } : { kind: "signed-out", client },
          );
        });
        unsubscribe = () => data.subscription.unsubscribe();
      },
      (error: Error) => active && setGate({ kind: "error", message: error.message }),
    );
    return () => {
      active = false;
      unsubscribe();
    };
  }, [queryClient, attempt]);

  const info = useMemo<AuthInfo>(() => {
    if (gate.kind === "signed-in") {
      return {
        mode: "supabase",
        email: gate.session.user.email ?? null,
        signOut: async () => {
          await gate.client.auth.signOut({ scope: "local" });
        },
      };
    }
    return { mode: "local", email: null, signOut: async () => {} };
  }, [gate]);

  if (gate.kind === "loading") return <Splash />;
  if (gate.kind === "error") {
    return (
      <Splash
        error={gate.message}
        onRetry={() => {
          setGate({ kind: "loading" });
          setAttempt((n) => n + 1);
        }}
      />
    );
  }
  if (gate.kind === "signed-out" || gate.kind === "recovery") {
    const client = gate.client;
    return (
      <Suspense fallback={<Splash />}>
        <SignIn client={client} recovery={gate.kind === "recovery"} onRecovered={(session) => setGate({ kind: "signed-in", client, session })} />
      </Suspense>
    );
  }
  return <AuthContext.Provider value={info}>{children}</AuthContext.Provider>;
}
