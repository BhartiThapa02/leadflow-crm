import type { Company, User } from "./types";

export interface Session { access: string; user: User; company: Company }

// The access token lives only in memory. It disappears when the tab closes, and the
// browser gets a new one with the refresh cookie, which JavaScript can't read.
let accessToken = "";
let refreshing: Promise<Session | null> | null = null;

export class ApiError extends Error {
  constructor(message: string, public status: number) { super(message); }
}

export function keepToken(session: Session) {
  accessToken = session.access;
  return session;
}

/** Ask for a new access token. Calls at the same moment share one request. */
export function refreshSession(): Promise<Session | null> {
  refreshing ??= fetch("/api/auth/refresh/", { method: "POST" })
    .then(async (response) => (response.ok ? keepToken(await response.json()) : null))
    .catch(() => null)
    .finally(() => { refreshing = null; });
  return refreshing;
}

export async function api<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const send = () => fetch(`/api/${path}`, {
    method,
    headers: {
      ...(body === undefined ? {} : { "Content-Type": "application/json" }),
      ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  });

  let response: Response;
  try {
    response = await send();
    // The short token ran out: get a new one and try once more.
    if (response.status === 401 && accessToken && (await refreshSession())) response = await send();
  } catch {
    throw new ApiError("Can't reach LeadFlow. Check your internet and try again.", 0);
  }
  if (response.status === 204) return undefined as T;
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new ApiError(readError(data, response.status), response.status);
  return data as T;
}

/** Django sends errors in a few shapes. Turn them all into one sentence. */
function readError(data: unknown, status: number): string {
  if (status === 429) return "Too many tries. Please wait a little and try again.";
  if (data && typeof data === "object") {
    const [field, value] = Object.entries(data)[0] ?? [];
    const text = Array.isArray(value) ? String(value[0]) : typeof value === "string" ? value : "";
    if (text) return ["detail", "non_field_errors"].includes(field ?? "") ? text : `${label(field!)}: ${text}`;
  }
  return "Something went wrong. Please try again.";
}

const label = (field: string) => field[0].toUpperCase() + field.slice(1).replaceAll("_", " ");
