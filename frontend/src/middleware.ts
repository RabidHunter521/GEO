// frontend/src/middleware.ts
// Two jobs, both security-critical:
//  1. Enforces admin login on every page and server action. Without this,
//     /auth/login is decorative — Next.js serves all routes to anonymous visitors.
//  2. Issues a per-request CSP nonce. The policy lives here rather than in
//     next.config.ts because a nonce has to be minted per response; a static
//     header can only ever say 'unsafe-inline', which defeats the point.
import { NextResponse } from "next/server"
import { auth } from "../auth"
import { isAuthenticatedAdmin } from "@/lib/session-guard"

// React Refresh compiles with eval in development; production never needs it.
const isDev = process.env.NODE_ENV !== "production"

function buildCsp(nonce: string): string {
  return [
    "default-src 'self'",
    // 'strict-dynamic' lets the nonced Next.js bootstrap load its own chunks,
    // and makes CSP3 browsers ignore the 'self' fallback here — so only scripts
    // this specific response vouched for can execute. That is what closes the
    // injected-<script> path that 'unsafe-inline' used to leave open.
    `script-src 'self' 'nonce-${nonce}' 'strict-dynamic'${isDev ? " 'unsafe-eval'" : ""}`,
    // Styles deliberately keep 'unsafe-inline'. next/font and Radix inject
    // style tags we cannot nonce, and an injected stylesheet is a far weaker
    // vector than script execution. Revisit only if a style-based leak matters.
    "style-src 'self' 'unsafe-inline'",
    // https: stays for R2-hosted client logos on the public view.
    "img-src 'self' data: https:",
    "font-src 'self' data:",
    "connect-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
  ].join("; ")
}

export default auth((req) => {
  const nonce = Buffer.from(crypto.randomUUID()).toString("base64")
  const csp = buildCsp(nonce)

  // The nonce reaches the renderer as a request header — Next.js reads it and
  // stamps its own script tags with it.
  const requestHeaders = new Headers(req.headers)
  requestHeaders.set("x-nonce", nonce)
  requestHeaders.set("Content-Security-Policy", csp)

  const proceed = () => {
    const res = NextResponse.next({ request: { headers: requestHeaders } })
    res.headers.set("Content-Security-Policy", csp)
    return res
  }

  // Read-only client view: the 256-bit share token in the URL is the
  // credential — no admin session required (or wanted) here.
  if (req.nextUrl.pathname.startsWith("/view")) {
    return proceed()
  }

  // Lead-source attribution, hit by the client's customers and form tools,
  // never by an admin: the tracked WhatsApp link (click token in the URL) and
  // the inbound webhook (per-client secret, checked by the backend).
  if (req.nextUrl.pathname.startsWith("/wa/") || req.nextUrl.pathname === "/hooks/heard-about-us") {
    return proceed()
  }

  // Free AI visibility check relay, called from the public website. The
  // backend owns the on/off switch and every limit; the relay only answers
  // the one allowed website origin.
  if (req.nextUrl.pathname.startsWith("/hooks/free-check")) {
    return proceed()
  }

  // Invite / reset links: the one-time token in the URL is the credential and
  // the invitee has no account yet. Reachable signed in or not.
  if (req.nextUrl.pathname.startsWith("/auth/invite/")) {
    return proceed()
  }

  // Not `!!req.auth`: Auth.js can hand back an error-populated auth object
  // instead of null, which an existence check reads as "logged in" and lets an
  // anonymous request straight into the admin panel. Assert a real identity.
  const isLoggedIn = isAuthenticatedAdmin(req.auth)
  const isLoginPage = req.nextUrl.pathname.startsWith("/auth/login")

  if (!isLoggedIn && !isLoginPage) {
    const loginUrl = new URL("/auth/login", req.nextUrl)
    return NextResponse.redirect(loginUrl)
  }
  if (isLoggedIn && isLoginPage) {
    return NextResponse.redirect(new URL("/home", req.nextUrl))
  }
  return proceed()
})

export const config = {
  // Everything except NextAuth's own routes and static assets. logo.png and
  // platforms/ are public brand images the login page itself renders; without
  // the exclusion an anonymous request is redirected to /auth/login and the
  // <img> receives HTML instead of a PNG.
  matcher: ["/((?!api/auth|_next/static|_next/image|favicon.ico|logo\\.png|platforms/).*)"],
}
