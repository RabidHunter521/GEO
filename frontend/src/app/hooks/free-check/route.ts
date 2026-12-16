// Free AI visibility check, started from the public website (www.seenby.my).
// Relays to the backend, which owns the on/off switch and every limit. Public
// by design — see middleware.ts.
import { NextRequest, NextResponse } from "next/server"
import { allowedFreeCheckOrigin, freeCheckCorsHeaders, visitorIp } from "@/lib/free-check"
import { startFreeCheck } from "@/lib/free-check-api"

const MAX_BODY_BYTES = 4_096

export function OPTIONS(req: NextRequest) {
  const origin = allowedFreeCheckOrigin(req.headers.get("origin"))
  return new NextResponse(null, { status: origin ? 204 : 403, headers: freeCheckCorsHeaders(origin) })
}

export async function POST(req: NextRequest) {
  const origin = allowedFreeCheckOrigin(req.headers.get("origin"))
  const headers = { ...freeCheckCorsHeaders(origin), "Content-Type": "application/json" }
  if (!origin) {
    return NextResponse.json({ detail: "Not found" }, { status: 404, headers })
  }
  const body = await req.text()
  if (body.length > MAX_BODY_BYTES) {
    return NextResponse.json({ detail: "Payload too large" }, { status: 413, headers })
  }
  try {
    const upstream = await startFreeCheck(
      body,
      visitorIp(req.headers.get("x-forwarded-for"), req.headers.get("x-real-ip")),
    )
    return new NextResponse(upstream.body, { status: upstream.status, headers })
  } catch {
    return NextResponse.json({ detail: "Temporarily unavailable" }, { status: 503, headers })
  }
}
