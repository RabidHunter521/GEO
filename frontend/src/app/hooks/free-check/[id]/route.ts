// Poll a free AI visibility check started from the public website.
// Public by design — see middleware.ts and ../route.ts.
import { NextRequest, NextResponse } from "next/server"
import {
  allowedFreeCheckOrigin,
  freeCheckCorsHeaders,
  isFreeCheckId,
  visitorIp,
} from "@/lib/free-check"
import { getFreeCheck } from "@/lib/free-check-api"

export function OPTIONS(req: NextRequest) {
  const origin = allowedFreeCheckOrigin(req.headers.get("origin"))
  return new NextResponse(null, { status: origin ? 204 : 403, headers: freeCheckCorsHeaders(origin) })
}

export async function GET(req: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  const origin = allowedFreeCheckOrigin(req.headers.get("origin"))
  const headers = { ...freeCheckCorsHeaders(origin), "Content-Type": "application/json" }
  if (!origin || !isFreeCheckId(id)) {
    return NextResponse.json({ detail: "Not found" }, { status: 404, headers })
  }
  try {
    const upstream = await getFreeCheck(
      id,
      visitorIp(req.headers.get("x-forwarded-for"), req.headers.get("x-real-ip")),
    )
    return new NextResponse(upstream.body, { status: upstream.status, headers })
  } catch {
    return NextResponse.json({ detail: "Temporarily unavailable" }, { status: 503, headers })
  }
}
