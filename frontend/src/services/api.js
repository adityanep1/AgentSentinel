import { createContext, useContext } from "react";
import { useQuery } from "@tanstack/react-query";
export const Session = createContext(null);
const base = import.meta.env.VITE_API_BASE || "/api/v1";
if (!/^\/api\/[a-z0-9_-]+$/i.test(base))
  throw Error("Use a same-origin API path");
export function client(token, expire) {
  return async function request(
    path,
    { body, signal, cursor, raw = false } = {},
  ) {
    if (path.includes("..") || path.includes("\\\\"))
      throw Error("Invalid resource");
    let r;
    try {
      r = await fetch(base + path, {
        signal,
        cache: "no-store",
        redirect: "error",
        method: body ? "POST" : "GET",
        headers: {
          ...(token && { Authorization: "Bearer " + token }),
          ...(body && { "Content-Type": "application/json" }),
          ...(cursor && { "Last-Event-ID": String(cursor) }),
        },
        body: body && JSON.stringify(body),
      });
    } catch (e) {
      if (signal?.aborted) throw e;
      throw Error("Service unavailable. Check the lab connection.");
    }
    if (!r.ok) {
      if (r.status === 401 && token) expire();
      const message = {
        401: "Invalid credentials or expired session.",
        403: "Access denied.",
        404: "Resource unavailable.",
        409: path.includes("compare")
          ? "Incompatible selections. Choose the same scenarios."
          : path.includes("register")
            ? "Username unavailable."
            : "This operation is unavailable in the current state.",
        422: "Check your input and try again.",
        429: "Lab limit reached. Retry in a minute.",
      };
      throw Object.assign(
        Error(
          message[r.status] || "Service unavailable. Check the lab connection.",
        ),
        { status: r.status },
      );
    }
    return raw ? r : r.json();
  };
}
export function useData(path, interval = false) {
  const api = useContext(Session);
  return useQuery({
    queryKey: [path],
    enabled: !!path,
    queryFn: ({ signal }) => api(path, { signal }),
    refetchInterval: interval,
  });
}
export async function* frames(body) {
  const reader = body.getReader(),
    decoder = new TextDecoder();
  let buffer = "";
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) return;
      buffer += decoder.decode(value, { stream: true });
      const blocks = buffer.split(/\r?\n\r?\n/);
      buffer = blocks.pop();
      for (const block of blocks) {
        const line = block.split(/\r?\n/).find((s) => s.startsWith("data:"));
        if (line) yield JSON.parse(line.slice(5));
      }
    }
  } finally {
    await reader.cancel().catch(() => {});
  }
}
export const terminal = (s) => ["completed", "failed", "cancelled"].includes(s);
export async function follow(api, path, signal, receive, recover) {
  let cursor = 0,
    delay = 500;
  while (!signal.aborted) {
    try {
      const r = await api(path + "/stream", { signal, raw: true, cursor });
      for await (const event of frames(r.body)) {
        if (signal.aborted) return;
        if (event.sequence <= cursor) continue;
        cursor = event.sequence;
        delay = 500;
        receive(event);
        if (terminal(event.status)) return;
      }
    } catch (e) {
      if (signal.aborted || [401, 403, 404].includes(e.status)) return;
    }
    if (signal.aborted) return;
    if (await recover()) return;
    await new Promise((resolve) => setTimeout(resolve, delay));
    delay = Math.min(8000, delay * 2);
  }
}
