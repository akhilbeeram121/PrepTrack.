import type { SupabaseClient } from "@supabase/supabase-js";
import { createContext, useContext } from "react";

import type { AuthConfig } from "./types";

export interface AuthInfo {
  mode: "local" | "supabase";
  username: string | null;
  signOut: () => Promise<void>;
  /** Re-checks the password, then sets a new one (signed-in learners only). */
  changePassword: (current: string, next: string) => Promise<void>;
}

export const AuthContext = createContext<AuthInfo>({
  mode: "local",
  username: null,
  signOut: async () => {},
  changePassword: async () => {},
});
export const useAuth = () => useContext(AuthContext);

export type AuthSetup = { config: AuthConfig; client: SupabaseClient | null };
let setup: Promise<AuthSetup> | null = null;

/** Usernames are stored in Supabase Auth as <username>@<login domain>; no email is ever sent there. */
export function loginEmail(config: AuthConfig, username: string): string {
  return `${username.trim().toLowerCase()}@${config.login_domain}`;
}

export function usernameOf(email: string | undefined | null, metadata?: Record<string, unknown>): string | null {
  if (typeof metadata?.username === "string") return metadata.username;
  return email ? email.split("@")[0] : null;
}

/**
 * How this PrepTrack server signs learners in. The Supabase library is only downloaded
 * when the server runs in multi-user mode; local mode needs no sign-in at all.
 */
export function authSetup() {
  setup ??= (async () => {
    let config: AuthConfig;
    try {
      const response = await fetch("/api/auth/config/", { credentials: "same-origin", headers: { Accept: "application/json" } });
      if (!response.ok) throw new Error(String(response.status));
      config = (await response.json()) as AuthConfig;
    } catch {
      setup = null; // allow a retry
      throw new Error("Can't reach the PrepTrack server. Is it running?");
    }
    if (config.mode !== "supabase" || !config.supabase_url || !config.supabase_anon_key) return { config, client: null };
    const { createClient } = await import("@supabase/supabase-js");
    // Sign-in traffic goes to PrepTrack's own domain (/api/auth/v1/…), which relays it to
    // Supabase Auth: some ISPs block supabase.co in the browser. The session is stored under
    // the key Supabase would have used for the real project URL, so existing sign-ins survive.
    const projectRef = new URL(config.supabase_url).hostname.split(".")[0];
    const client = createClient(`${window.location.origin}/api`, config.supabase_anon_key, {
      auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: false, storageKey: `sb-${projectRef}-auth-token` },
    });
    return { config, client };
  })();
  return setup;
}
