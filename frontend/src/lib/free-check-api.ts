// frontend/src/lib/free-check-api.ts
// SERVER-ONLY relay to the backend's public free AI visibility check. No admin
// credential is ever sent; the backend decides whether the check is on and
// enforces every limit.
import "server-only"

const BASE = process.env.API_BASE_URL ?? "http://localhost:8000"

export interface Upstream {
  status: number
  body: string
}

function headersFor(ip: string | null): Record<string, string> {
  const headers: Record<string, string> = { "Content-Type": "application/json" }
  if (ip) headers["X-Forwarded-For"] = ip
  return headers
}

export async function startFreeCheck(body: string, ip: string | null): Promise<Upstream> {
  const res = await fetch(`${BASE}/api/v1/public/audit`, {
    method: "POST",
    headers: headersFor(ip),
    body,
    cache: "no-store",
    signal: AbortSignal.timeout(10000),
  })
  return { status: res.status, body: await res.text() }
}

export async function getFreeCheck(id: string, ip: string | null): Promise<Upstream> {
  const res = await fetch(`${BASE}/api/v1/public/audit/${encodeURIComponent(id)}`, {
    headers: headersFor(ip),
    cache: "no-store",
    signal: AbortSignal.timeout(5000),
  })
  return { status: res.status, body: await res.text() }
}
