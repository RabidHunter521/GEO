import { describe, it, expect } from "vitest"
import {
  allowedFreeCheckOrigin,
  freeCheckCorsHeaders,
  isFreeCheckId,
  visitorIp,
} from "../free-check"

describe("allowedFreeCheckOrigin", () => {
  it("accepts only the website by default", () => {
    expect(allowedFreeCheckOrigin("https://www.seenby.my", undefined)).toBe("https://www.seenby.my")
  })

  it.each([
    ["no origin", null],
    ["apex without www", "https://seenby.my"],
    ["http", "http://www.seenby.my"],
    ["look-alike suffix", "https://www.seenby.my.evil.com"],
    ["other site", "https://example.com"],
  ])("rejects %s", (_label, origin) => {
    expect(allowedFreeCheckOrigin(origin, undefined)).toBeNull()
  })

  it("uses the configured origin, ignoring a trailing slash", () => {
    expect(allowedFreeCheckOrigin("https://preview.seenby.my", "https://preview.seenby.my/")).toBe(
      "https://preview.seenby.my",
    )
    expect(allowedFreeCheckOrigin("https://www.seenby.my", "https://preview.seenby.my")).toBeNull()
  })
})

describe("freeCheckCorsHeaders", () => {
  it("sends CORS headers only for an allowed origin", () => {
    expect(freeCheckCorsHeaders("https://www.seenby.my")["Access-Control-Allow-Origin"]).toBe(
      "https://www.seenby.my",
    )
    expect(freeCheckCorsHeaders(null)["Access-Control-Allow-Origin"]).toBeUndefined()
    expect(freeCheckCorsHeaders(null)["Cache-Control"]).toBe("no-store")
  })
})

describe("isFreeCheckId", () => {
  it("accepts a uuid and nothing else", () => {
    expect(isFreeCheckId("8dc6cb9d-d5b0-4a20-bd2c-c65792e0292d")).toBe(true)
    expect(isFreeCheckId("../clients")).toBe(false)
    expect(isFreeCheckId("8dc6cb9d-d5b0-4a20-bd2c-c65792e0292d/x")).toBe(false)
  })
})

describe("visitorIp", () => {
  it("takes the first forwarded address, then x-real-ip", () => {
    expect(visitorIp("1.2.3.4, 10.0.0.1", null)).toBe("1.2.3.4")
    expect(visitorIp(null, " 5.6.7.8 ")).toBe("5.6.7.8")
    expect(visitorIp(null, null)).toBeNull()
  })
})
