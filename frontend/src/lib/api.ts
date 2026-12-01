export class ApiError extends Error {
  status: number;
  data: Record<string, unknown> | null;

  constructor(message: string, status: number, data: Record<string, unknown> | null) {
    super(message);
    this.status = status;
    this.data = data;
  }
}

let csrfToken: string | null = null;

function readCookie(name: string): string | null {
  const match = document.cookie.split("; ").find((row) => row.startsWith(`${name}=`));
  return match ? decodeURIComponent(match.split("=")[1]) : null;
}

async function fetchCsrf(): Promise<string> {
  const res = await fetch("/api/meta/", { credentials: "same-origin", headers: { Accept: "application/json" } });
  const data = await res.json();
  csrfToken = (data?.csrf_token as string) ?? readCookie("csrftoken");
  return csrfToken ?? "";
}

async function token(): Promise<string> {
  return csrfToken ?? readCookie("csrftoken") ?? (await fetchCsrf());
}

function messageFrom(data: unknown, status: number): string {
  if (data && typeof data === "object") {
    const record = data as Record<string, unknown>;
    if (typeof record.detail === "string") return record.detail;
    const first = Object.entries(record)[0];
    if (first) {
      const [field, value] = first;
      const text = Array.isArray(value) ? value[0] : value;
      if (typeof text === "string") return field === "non_field_errors" ? text : `${field.replace(/_/g, " ")}: ${text}`;
    }
  }
  return status >= 500 ? "Something went wrong on the local server." : `Request failed (${status}).`;
}

async function request<T>(path: string, method = "GET", body?: unknown, retried = false): Promise<T> {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (method !== "GET") {
    headers["Content-Type"] = "application/json";
    headers["X-CSRFToken"] = await token();
  }
  let res: Response;
  try {
    res = await fetch(`/api${path}`, {
      method,
      headers,
      credentials: "same-origin",
      body: method === "GET" ? undefined : JSON.stringify(body ?? {}),
    });
  } catch {
    throw new ApiError("Can't reach the PrepTrack server. Is it running?", 0, null);
  }
  if (res.status === 204) return undefined as T;
  const data = await res.json().catch(() => null);
  if (res.status === 403 && !retried && typeof data?.detail === "string" && data.detail.includes("CSRF")) {
    csrfToken = null;
    await fetchCsrf();
    return request<T>(path, method, body, true);
  }
  if (!res.ok) throw new ApiError(messageFrom(data, res.status), res.status, data);
  return data as T;
}

export const api = {
  get: <T>(path: string) => request<T>(path),
  post: <T>(path: string, body?: unknown) => request<T>(path, "POST", body),
  patch: <T>(path: string, body?: unknown) => request<T>(path, "PATCH", body),
  delete: <T>(path: string) => request<T>(path, "DELETE"),
  rememberToken: (value: string) => {
    csrfToken = value;
  },
};
