"use client"

import { useState, useTransition } from "react"

import { Checkbox } from "@/components/ui/checkbox"
import { Label } from "@/components/ui/label"
import type { Client } from "@/types"

import { updateClientAction } from "./actions"

/**
 * Scheduled scans (CLAUDE.md §5). Saves on its own, like the win
 * notifications card, because switching it on lets scans (and their AI
 * provider spend) start without anyone pressing Run scan.
 */
export function AutoScanCard({ client }: { client: Client }) {
  const [enabled, setEnabled] = useState(client.auto_scan_enabled)
  const [saved, setSaved] = useState(client.auto_scan_enabled)
  const [error, setError] = useState<string | null>(null)
  const [pending, startTransition] = useTransition()

  function toggle(next: boolean) {
    setEnabled(next)
    setError(null)
    startTransition(async () => {
      try {
        await updateClientAction(client.id, { auto_scan_enabled: next })
        setSaved(next)
      } catch (cause) {
        setEnabled(saved)
        setError(cause instanceof Error ? cause.message : "Could not save this setting.")
      }
    })
  }

  return (
    <section className="space-y-3">
      <div>
        <h2 className="font-display text-lg font-semibold tracking-tight">Scheduled scans</h2>
        <p className="mt-0.5 text-xs text-muted-foreground">
          Scan this client automatically, so the trend keeps moving between check-ins.
        </p>
      </div>

      {error && (
        <p role="alert" className="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive">
          {error}
        </p>
      )}

      <div className="flex items-start gap-2.5">
        <Checkbox
          id="s-auto-scan"
          checked={enabled}
          disabled={pending}
          onCheckedChange={(value) => toggle(value === true)}
          className="mt-0.5"
        />
        <div className="space-y-1">
          <Label htmlFor="s-auto-scan" className="cursor-pointer font-normal">
            Run a scan every {client.scan_cadence_days} days
          </Label>
          <p className="text-xs text-muted-foreground">
            Checked once a day at 2 AM Malaysia time. A scan starts when the review cadence
            below has passed since the last score, and never more than once a day. It is
            skipped if a scan already ran in the last day or the spend cap is reached, and
            each scheduled scan is logged in Activity.
          </p>
        </div>
      </div>
    </section>
  )
}
