"use client"

import { useState, useTransition } from "react"

import { Label } from "@/components/ui/label"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import type { Client, ClientPlan } from "@/types"

import { updateClientAction } from "./actions"

// Radix Select can't hold an empty value, so "not set" gets its own token.
const NOT_SET = "not_set"
type PlanChoice = ClientPlan | typeof NOT_SET

const PLAN_HELP: Record<PlanChoice, string> = {
  not_set: "The client view shows everything, as it does today.",
  basic: "The client view hides competitor comparison and the industry benchmark.",
  executive: "The client view shows everything, including competitor comparison.",
}

/**
 * Service plan (Basic or Executive, the names on the contract and the
 * pricing page). Saves on its own because it changes what the client's share
 * link shows the moment it is saved; the server enforces it.
 */
export function PlanCard({ client }: { client: Client }) {
  const initial: PlanChoice = client.plan ?? NOT_SET
  const [value, setValue] = useState<PlanChoice>(initial)
  const [saved, setSaved] = useState<PlanChoice>(initial)
  const [error, setError] = useState<string | null>(null)
  const [pending, startTransition] = useTransition()

  function choose(next: PlanChoice) {
    setValue(next)
    setError(null)
    startTransition(async () => {
      try {
        await updateClientAction(client.id, { plan: next === NOT_SET ? null : next })
        setSaved(next)
      } catch (cause) {
        setValue(saved)
        setError(cause instanceof Error ? cause.message : "Could not save this setting.")
      }
    })
  }

  return (
    <section className="space-y-3">
      <div>
        <h2 className="font-display text-lg font-semibold tracking-tight">Plan</h2>
        <p className="mt-0.5 text-xs text-muted-foreground">
          Decides what the client sees on their share link.
        </p>
      </div>

      {error && (
        <p role="alert" className="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive">
          {error}
        </p>
      )}

      <div className="max-w-xs space-y-1">
        <Label htmlFor="s-plan">Service plan</Label>
        <Select
          value={value}
          disabled={pending}
          onValueChange={(next) => choose(next as PlanChoice)}
        >
          <SelectTrigger id="s-plan">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={NOT_SET}>Not set</SelectItem>
            <SelectItem value="basic">Basic</SelectItem>
            <SelectItem value="executive">Executive</SelectItem>
          </SelectContent>
        </Select>
        <p className="text-xs text-muted-foreground">{PLAN_HELP[value]}</p>
      </div>
    </section>
  )
}
