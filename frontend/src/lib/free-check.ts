// frontend/src/lib/free-check.ts
// Pure helpers for the public free AI visibility check relay
// (/hooks/free-check). Kept free of "server-only" so they can be unit tested.

// The website that may call the relay from a browser. One origin, exact match:
// the relay is cross-origin by design (www.seenby.my -> app.seenby.my), and an
// allowlist of one keeps it from becoming an open proxy for other sites.
export const FREE_CHECK_DEFAULT_ORIGIN = "https://www.seenby.my"

export function allowedFreeCheckOrigin(
  requestOrigin: string | null,
  configured: string | undefined = process.env.FREE_CHECK_ALLOWED_ORIGIN,
): string | null {
  const allowed = (configured || FREE_CHECK_DEFAULT_ORIGIN).trim().replace(/\/$/, "")
  return requestOrigin && requestOrigin === allowed ? allowed : null
}

export function freeCheckCorsHeaders(origin: string | null): Record<string, string> {
  const headers: Record<string, string> = {
    "Cache-Control": "no-store",
    "X-Robots-Tag": "noindex, nofollow",
    Vary: "Origin",
  }
  if (origin) {
    headers["Access-Control-Allow-Origin"] = origin
    headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    headers["Access-Control-Allow-Headers"] = "Content-Type"
    headers["Access-Control-Max-Age"] = "600"
  }
  return headers
}

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i

export function isFreeCheckId(value: string): boolean {
  return UUID_RE.test(value)
}

// The visitor's address as the edge reported it, so the API's per-visitor
// limit counts visitors rather than this server.
export function visitorIp(forwardedFor: string | null, realIp: string | null): string | null {
  const first = forwardedFor?.split(",")[0]?.trim()
  const ip = first || realIp?.trim() || null
  return ip ? ip.slice(0, 64) : null
}
