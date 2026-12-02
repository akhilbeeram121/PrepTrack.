import type { SupabaseClient } from "@supabase/supabase-js";
import { createContext, useContext } from "react";

import type { AuthConfig } from "./types";

export interface AuthInfo {
  mode: "local" | "supabase";
  email: string | null;
  signOut: () => Promise<void>;
}

export const AuthContext = createContext<AuthInfo>({ mode: "local", email: null, signOut: async () => {} });
export const useAuth = () => useContext(AuthContext);

let setup: Promise<{ config: AuthConfig; client: SupabaseClient | null }> | null = null;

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
    const client = createClient(config.supabase_url, config.supabase_anon_key, {
      auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true },
    });
    return { config, client };
  })();
  return setup;
}
