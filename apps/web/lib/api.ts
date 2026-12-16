export const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";
const BASE = API_BASE;
const HEADERS = { "X-Requested-With": "aakaro-web" };

export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string) {
    super(message);
  }
}

async function toError(status: number, body: unknown): Promise<ApiError> {
  const e = (body as { error?: { code?: string; message?: string } })?.error;
  return new ApiError(status, e?.code ?? "error", e?.message ?? "Something went wrong. Please try again.");
}

export async function api<T>(path: string, opts: { method?: string; json?: unknown } = {}): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    method: opts.method ?? (opts.json !== undefined ? "POST" : "GET"),
    credentials: "include",
    headers: { ...HEADERS, ...(opts.json !== undefined ? { "Content-Type": "application/json" } : {}) },
    body: opts.json !== undefined ? JSON.stringify(opts.json) : undefined,
    cache: "no-store",
  });
  if (res.status === 204) return undefined as T;
  const body = await res.json().catch(() => null);
  if (!res.ok) throw await toError(res.status, body);
  return body as T;
}

/** Multipart upload with progress (fetch cannot report upload progress). */
export function uploadWithProgress<T>(path: string, form: FormData, onProgress: (pct: number) => void): Promise<T> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${BASE}${path}`);
    xhr.withCredentials = true;
    xhr.setRequestHeader("X-Requested-With", HEADERS["X-Requested-With"]);
    xhr.upload.onprogress = (e) => e.lengthComputable && onProgress(Math.round((e.loaded / e.total) * 100));
    xhr.onerror = () => reject(new ApiError(0, "network", "Network error. Please check your connection and retry."));
    xhr.onload = async () => {
      let body: unknown = null;
      try {
        body = JSON.parse(xhr.responseText);
      } catch {}
      xhr.status >= 200 && xhr.status < 300 ? resolve(body as T) : reject(await toError(xhr.status, body));
    };
    xhr.send(form);
  });
}
