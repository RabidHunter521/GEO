// frontend/src/app/view/[token]/page.tsx
// Read-only overview, sequenced as a narrative: where you stand → what
// changed → the breakdown → what we're working on → trends. Zero mutations.
import Link from "next/link"
import { notFound } from "next/navigation"
import { AlertCircle, ArrowRight, Radar, Sparkles } from "lucide-react"
import {
  getViewOverview,
  getViewActions,
  getViewIssues,
  getViewScan,
  getViewProgress,
  getViewQueryStability,
  getViewBusinessImpact,
  getViewBenchmarks,
  getViewMirror,
} from "@/lib/view-api"
import { ScoreBadge } from "@/components/score/ScoreBadge"
import { ScoreRing } from "@/components/score/ScoreRing"
import { ScoreHistoryChart } from "@/components/view/ScoreHistoryChart"
import { CausalTrendChart } from "@/components/clients/CausalTrendChart"
import { AiTrafficChart } from "@/components/view/AiTrafficChart"
import { AiPipelineValueCard } from "@/components/view/AiPipelineValueCard"
import { ClientProgressList } from "@/components/view/ClientProgressList"
import { PeriodSummary } from "@/components/view/PeriodSummary"
import { ProofCardList } from "@/components/view/ProofCardList"
import { AiMirrorTeaser } from "@/components/mirror/AiMirrorTeaser"
import { DimensionInfo } from "@/components/view/DimensionInfo"
import { PlatformIcon } from "@/components/view/PlatformIcon"
import { SectionHeading } from "@/components/view/SectionHeading"
import { IndustryBenchmarkCard } from "@/components/IndustryBenchmarkCard"
import { ClientBenchmarkCard } from "@/components/benchmarks/ClientBenchmarkCard"
import { StabilityCard } from "@/components/measurement/StabilityCard"
import { ImpactSummaryCard } from "@/components/measurement/ImpactSummaryCard"
import { PRODUCT_LANGUAGE } from "@/lib/product-language"
import { getScoreBand, getScoreColor, type ScoreColor } from "@/lib/score-utils"
import { cn, joinWithAnd, parseDateOnly } from "@/lib/utils"
import type { ClientViewScore } from "@/types"

const DIMENSIONS = [
  {
    key: "ai_visibility", label: "AI Presence", weight: "40%", manual: false,
    description:
      "Measures how often your brand is seen or recommended in observed AI answers across the tracked buyer-query set.",
  },
  {
    key: "brand_authority", label: "Brand Authority", weight: "20%", manual: true,
    description:
      "Evaluates your brand's credibility, reputation, and trustworthiness across the web based on brand presence, backlinks, reviews, and industry recognition.",
  },
  {
    key: "content_quality", label: "Content Quality", weight: "20%", manual: true,
    description:
      "Assesses how well your website content answers user questions through accuracy, depth, relevance, freshness, and expertise.",
  },
  {
    key: "technical_foundations", label: "Technical Foundations", weight: "10%", manual: false,
    description:
      "Reviews the technical health of your website, including page speed, crawlability, mobile experience, security, and accessibility.",
  },
  {
    key: "structured_data", label: "Structured Data", weight: "10%", manual: false,
    description:
      "Measures the implementation and quality of schema markup that helps search engines and AI systems better understand your content, products, services, and business information.",
  },
] as const

type DimKey = typeof DIMENSIONS[number]["key"]

const BAND_LABEL: Record<string, string> = {
  excellent: "Excellent",
  good: "Good",
  fair: "Fair",
  developing: "Developing",
  low: "Needs attention",
}

// Band chip on the hero — colored to match the 3-band traffic light so the
// label reinforces the ring color instead of floating as neutral text.
const BAND_CHIP: Record<ScoreColor, string> = {
  green: "bg-score-strong-bg text-score-strong",
  yellow: "bg-score-watch-bg text-score-watch-fg",
  red: "bg-score-low-bg text-score-low-fg",
}

// Score-aware breakdown bar fill — a row of identical violet bars hides which
// dimensions are weak; coloring by score lets a client read strength at a glance.
const BAR_CLASS: Record<ScoreColor, string> = {
  green: "bar-strong",
  yellow: "bar-watch",
  red: "bar-low",
}

// Platform tile accent — keyed to the same 3-band traffic light as the score
// ring, not just "was the brand seen at all". A 39% platform and a 50%
// platform both cleared the seen/not-seen boolean but neither cleared the
// green threshold; painting both green overstated how well they're doing.
const PLATFORM_ACCENT_CLASS: Record<ScoreColor, string> = {
  green: "bg-score-strong",
  yellow: "bg-score-watch",
  red: "bg-score-low",
}
const PLATFORM_TEXT_CLASS: Record<ScoreColor, string> = {
  green: "text-score-strong",
  yellow: "text-score-watch-fg",
  red: "text-score-low-fg",
}

const PRIORITY_CLASS: Record<string, string> = {
  high: "bg-score-low-bg text-score-low-fg border-score-low/25",
  medium: "bg-score-watch-bg text-score-watch-fg border-score-watch/30",
  low: "bg-muted text-muted-foreground border-border",
}

export default async function ViewOverviewPage({
  params,
}: {
  params: Promise<{ token: string }>
}) {
  const { token } = await params
  const [overview, actions, issues, scan, progress, stability, impact, benchmarks] =
    await Promise.all([
      getViewOverview(token),
      getViewActions(token),
      getViewIssues(token),
      getViewScan(token),
      getViewProgress(token),
      getViewQueryStability(token).catch(() => null),
      getViewBusinessImpact(token).catch(() => null),
      getViewBenchmarks(token).catch(() => null),
    ])
  if (!overview) notFound()

  // The Phase 6 card only earns its place once an approved snapshot actually
  // produced a published comparison. An all-suppressed response means the
  // cohort is not publishable yet, and in that state the legacy industry card
  // still tells the client something true — so it stays until then.
  const hasApprovedBenchmarks = Boolean(
    benchmarks && benchmarks.some((item) => !item.suppressed),
  )

  // Prospects get a stripped-down overview: just the score hero and the
  // per-platform visibility. The deeper breakdown, benchmark, action plan and
  // trends are reserved for converted clients (who have manual + competitor data).
  const isProspect = overview.profile.is_prospect
  // Clients only: the mirror endpoint returns the uniform 404 for prospects.
  const mirror = isProspect ? null : await getViewMirror(token).catch(() => null)

  const score = overview.latest_score
  const band = score ? getScoreBand(score.overall_score) : null
  const scoreColor = score ? getScoreColor(score.overall_score) : null
  // Name the platforms actually queried for this client rather than hardcoding
  // all four — a prospect may only run on a couple.
  // The score sentence names only the platforms the score counts.
  const platformNames = joinWithAnd(
    overview.platforms.filter((p) => p.in_score !== false).map((p) => p.platform_label),
  )

  // Plain-English headline derived from existing data.
  // Headlines count what the score counts: Google surfaces are shown for
  // reference but are not yet part of the score.
  const scoredResults = scan ? scan.results.filter((r) => r.in_score !== false) : []
  const seenCount = scoredResults.filter((r) => r.seen_by_ai).length
  const totalCount = scoredResults.length
  const scoredPlatforms = overview.platforms.filter((p) => p.in_score !== false)
  const seenPlatforms = scoredPlatforms.filter((p) => p.seen_by_ai).length
  let headline = ""
  if (score) {
    if (totalCount > 0) {
      headline = `You're seen by AI in ${seenCount} of ${totalCount} buyer questions`
    } else if (scoredPlatforms.length > 0) {
      headline = `You're seen by AI on ${seenPlatforms} of ${scoredPlatforms.length} AI platforms`
    } else {
      headline = band ? BAND_LABEL[band.name] : ""
    }
    if (!isProspect && overview.benchmark) {
      headline += ` — top ${overview.benchmark.top_percent}% of ${overview.benchmark.industry}`
    }
  }

  return (
    <div className="space-y-6">
      {/* 1. Hero — score + plain-English headline + freshness. Elevated above
          the rest with atmosphere and a soft glow so it reads as THE headline. */}
      <section
        className="reveal relative overflow-hidden rounded-2xl border bg-card bg-hero-wash p-6 shadow-brand-lg sm:p-8"
        style={{ animationDelay: "0ms" }}
      >
        <span
          aria-hidden
          className="pointer-events-none absolute -right-20 -top-24 h-64 w-64 rounded-full bg-primary/10 blur-3xl"
        />
        <div className="relative flex flex-col gap-6 sm:flex-row sm:items-center">
          <ScoreRing score={score ? score.overall_score : null} size={148} />
          <div className="flex-1">
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5">
              <p className="text-xs font-semibold uppercase tracking-[0.14em] text-muted-foreground">
                Your {PRODUCT_LANGUAGE.readiness}
              </p>
              {band && scoreColor && (
                <span
                  className={cn(
                    "rounded-full px-2.5 py-0.5 text-xs font-semibold",
                    BAND_CHIP[scoreColor],
                  )}
                >
                  {BAND_LABEL[band.name]}
                </span>
              )}
            </div>
            {score ? (
              <>
                <p className="mt-2 text-balance font-display text-2xl font-semibold leading-snug text-foreground sm:text-[1.7rem]">
                  {headline}
                </p>
                <p className="mt-1.5 text-sm leading-relaxed text-muted-foreground">
                  A five-part readiness composite. {PRODUCT_LANGUAGE.presence} records
                  observed recommendations and appearances in answers
                  {platformNames ? ` across ${platformNames}` : ""}.
                </p>
                <p className="mt-3 text-xs text-muted-foreground">
                  Last updated{" "}
                  {new Date(score.computed_at).toLocaleDateString("en-MY", {
                    day: "numeric",
                    month: "short",
                    year: "numeric",
                  })}
                  {/* Older than the freshness window: reassure with the next
                      scheduled check-in instead of leaving a bare stale date. */}
                  {overview.is_stale && overview.next_check_due && (
                    <span className="ml-1.5 inline-flex items-center rounded-full bg-primary/5 px-2 py-0.5 font-medium text-primary">
                      Next visibility check due{" "}
                      {parseDateOnly(overview.next_check_due).toLocaleDateString("en-MY", {
                        day: "numeric",
                        month: "short",
                      })}
                    </span>
                  )}
                </p>
                {!isProspect && overview.fixed_this_month > 0 && (
                  <p className="mt-3 inline-flex items-center gap-1.5 rounded-full bg-score-strong-bg px-3 py-1 text-xs font-semibold text-score-strong">
                    <Sparkles className="h-3.5 w-3.5" />
                    {overview.fixed_this_month} item
                    {overview.fixed_this_month === 1 ? "" : "s"} we fixed this month
                  </p>
                )}
              </>
            ) : (
              <>
                <p className="mt-2 flex items-center gap-2 font-display text-2xl font-semibold leading-snug text-foreground">
                  <Radar className="h-6 w-6 shrink-0 text-primary" />
                  Your first scan is being prepared
                </p>
                <p className="mt-1.5 text-sm leading-relaxed text-muted-foreground">
                  Your SeenBy team is setting up your first AI visibility scan.
                  Results will appear here soon.
                </p>
              </>
            )}
            {/* Outside the score branch on purpose: a month-one client has
                delivered work before their first scan completes, and that is
                exactly when the proof-of-work link matters most. */}
            {!isProspect && overview.improvements_last_30d > 0 && (
              <p className="mt-3">
                <Link
                  href={`/view/${token}/progress`}
                  className="text-sm text-primary underline-offset-4 hover:underline"
                >
                  {overview.improvements_last_30d} improvement
                  {overview.improvements_last_30d === 1 ? "" : "s"} delivered in the last 30 days
                </Link>
              </p>
            )}
          </div>
        </div>
      </section>

      {/* 1.5 Period summary — deterministic, plain-English recap. Renders
          immediately after the hero; every sentence below is built
          server-side from stored evidence (client_period_summary_service).
          The detailed sections below (proof cards, breakdown, remediation)
          are what "View evidence" links here point back into. */}
      {!isProspect && (
        <PeriodSummary
          summary={overview.period_summary}
          hasEvidence={Boolean(overview.proof_cards && overview.proof_cards.length > 0)}
          hasProgress={Boolean(progress && progress.length > 0)}
          hasActions={Boolean(actions && actions.length > 0)}
        />
      )}

      {/* 2. What Changed — promoted: the most human, most flattering piece */}
      {!isProspect && overview.change_narrative && (
        <section
          className="reveal rounded-xl border border-primary/15 bg-primary/5 p-5"
          style={{ animationDelay: "60ms" }}
        >
          <h2 className="mb-2 flex items-center gap-2 text-sm font-semibold uppercase tracking-wide text-muted-foreground">
            <Sparkles className="h-4 w-4 text-primary" />
            What Changed
            {overview.change_narrative_period ? ` — ${overview.change_narrative_period}` : ""}
          </h2>
          <p className="text-sm leading-relaxed text-foreground">{overview.change_narrative}</p>
        </section>
      )}

      {/* 2.25 Straight from AI — verbatim proof (clients only). id targeted
          by the period summary's "View evidence" link on Wins. */}
      {!isProspect && overview.proof_cards && overview.proof_cards.length > 0 && (
        <section id="proof-cards" className="reveal scroll-mt-4" style={{ animationDelay: "120ms" }}>
          <ProofCardList cards={overview.proof_cards} />
        </section>
      )}

      {/* 2.3 AI Mirror — the client next to their top competitor (clients only) */}
      {!isProspect && <AiMirrorTeaser token={token} mirror={mirror} />}

      {/* 2.35 Our commitment — the guarantee, collapsed to client-safe states */}
      {!isProspect && overview.commitment && (
        <section
          className="reveal rounded-xl border bg-card p-4"
          style={{ animationDelay: "130ms" }}
        >
          <p className="text-xs font-semibold uppercase tracking-[0.14em] text-muted-foreground">
            Our commitment
          </p>
          <p className="mt-2 text-sm text-foreground">
            We committed to lifting your {overview.commitment.metric_label.toLowerCase()} from{" "}
            <span className="font-semibold">{overview.commitment.baseline}</span> to{" "}
            <span className="font-semibold">{overview.commitment.target}</span> by{" "}
            {parseDateOnly(overview.commitment.deadline).toLocaleDateString("en-MY", {
              day: "numeric",
              month: "short",
              year: "numeric",
            })}
            {overview.commitment.current !== null && (
              <>
                . Today:{" "}
                <span className="font-semibold tabular-nums">
                  {overview.commitment.current.toFixed(0)}
                </span>
              </>
            )}
            .
          </p>
          {overview.commitment.state === "achieved" && (
            <p className="mt-1.5 text-sm font-medium text-score-strong">
              Target achieved.
            </p>
          )}
          {overview.commitment.state === "missed" && (
            <p className="mt-1.5 text-sm text-muted-foreground">
              We fell short of this one — your SeenBy team has been in touch
              about what happens next.
            </p>
          )}
        </section>
      )}

      {/* 2.4 Causal proof — optimized vs left-alone queries (clients only) */}
      {!isProspect && overview.causal_trend && (
        <section className="reveal" style={{ animationDelay: "135ms" }}>
          <SectionHeading>Queries we optimized vs. queries we left alone</SectionHeading>
          <CausalTrendChart
            dates={overview.causal_trend.dates}
            optimized={overview.causal_trend.optimized}
            leftAlone={overview.causal_trend.left_alone}
          />
        </section>
      )}

      {/* 2.5 What it's worth — the one money number (clients only) */}
      {!isProspect && overview.traffic_value && (
        <section className="reveal" style={{ animationDelay: "150ms" }}>
          <AiPipelineValueCard value={overview.traffic_value} />
        </section>
      )}

      {/* 3. Where you stand — benchmark + per-platform visibility.
          Phase 6 cohort comparison wins whenever an approved snapshot exists.
          The legacy card is the fallback, not a supplement: showing both would
          put an exact peer count next to a deliberately banded one. The
          fallback never synthesises a cohort — it only renders the industry
          standing the API already computed. */}
      {!isProspect && hasApprovedBenchmarks && (
        <section className="reveal" style={{ animationDelay: "180ms" }}>
          <ClientBenchmarkCard comparisons={benchmarks!} />
        </section>
      )}
      {!isProspect && !hasApprovedBenchmarks && overview.benchmark && (
        <section className="reveal" style={{ animationDelay: "180ms" }}>
          <IndustryBenchmarkCard
            industry={overview.benchmark.industry}
            topPercent={overview.benchmark.top_percent}
            peerCount={overview.benchmark.peer_count}
            industryAverage={overview.benchmark.industry_average}
          />
        </section>
      )}

      {overview.platforms.length > 0 && (
        <section className="reveal" style={{ animationDelay: "210ms" }}>
          <SectionHeading
            action={
              overview.show_competitors ? (
                <Link
                  href={`/view/${token}/competitors`}
                  className="inline-flex shrink-0 items-center gap-1 text-xs font-medium text-primary hover:underline"
                >
                  See how you compare to competitors
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              ) : undefined
            }
          >
            Seen by AI — by Platform
          </SectionHeading>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {overview.platforms.map((p) => {
              const unavailable = p.visibility_frequency === null
              const scoreColor = unavailable ? null : getScoreColor(p.visibility_frequency!)
              return (
                <div
                  key={p.platform_label}
                  className={cn(
                    "card-lift relative overflow-hidden rounded-xl border p-4",
                    unavailable ? "bg-muted/30" : "bg-card",
                  )}
                >
                  <span
                    aria-hidden
                    className={cn(
                      "absolute inset-x-0 top-0 h-0.5",
                      unavailable ? "bg-transparent" : PLATFORM_ACCENT_CLASS[scoreColor!],
                    )}
                  />
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex min-w-0 items-center gap-2">
                      <PlatformIcon label={p.platform_label} />
                      <p className="truncate text-sm font-medium">{p.platform_label}</p>
                    </div>
                    {unavailable ? (
                      <span className="rounded-full bg-muted px-2 py-0.5 text-xs text-muted-foreground">
                        Checking soon
                      </span>
                    ) : p.seen_by_ai ? (
                      <span className="rounded-full bg-score-strong-bg px-2 py-0.5 text-xs font-medium text-score-strong">
                        Seen by AI
                      </span>
                    ) : (
                      <span className="rounded-full bg-muted px-2 py-0.5 text-xs text-muted-foreground">
                        Not seen by AI
                      </span>
                    )}
                  </div>
                  <p
                    className={cn(
                      "mt-2 font-display text-2xl font-bold tabular-nums",
                      !unavailable && PLATFORM_TEXT_CLASS[scoreColor!],
                    )}
                  >
                    {unavailable ? "—" : `${Math.round(p.visibility_frequency!)}%`}
                  </p>
                  <p className="text-xs text-muted-foreground">
                    {unavailable
                      ? "This platform will be checked on the next scan"
                      : "visibility frequency"}
                  </p>
                  {!unavailable && p.ai_overviews_shown != null && p.questions_checked != null && (
                    <p className="mt-1 text-xs text-muted-foreground">
                      Google showed an AI Overview for {p.ai_overviews_shown} of{" "}
                      {p.questions_checked} questions
                    </p>
                  )}
                  {p.in_score === false && (
                    <p className="mt-2 text-xs font-medium text-muted-foreground">
                      Shown for reference · not yet part of your score
                    </p>
                  )}
                </div>
              )
            })}
          </div>
        </section>
      )}

      {/* 4. Score breakdown — the 5 dimensions (clients only) */}
      {!isProspect && (
        <section className="reveal" style={{ animationDelay: "240ms" }}>
          <SectionHeading>Score Breakdown</SectionHeading>
          {/* A score the client cannot inspect is a number they have to take on
              trust. The method is published; link to it from the score itself. */}
          <p className="-mt-2 mb-3 text-sm text-muted-foreground">
            <Link
              href={`/view/${token}/methodology`}
              className="underline underline-offset-4 hover:text-foreground"
            >
              How this score is measured
            </Link>
          </p>
          <div className="grid gap-3 sm:grid-cols-2">
            {DIMENSIONS.map((dim) => {
              const raw = score ? (score[dim.key as DimKey & keyof ClientViewScore] as number) : null
              const pct = raw !== null ? Math.max(0, Math.min(100, raw)) : 0
              const barClass = raw !== null ? BAR_CLASS[getScoreColor(raw)] : "bar-primary"
              // The server sends evidence bullets only for an assessment an admin
              // accepted, so their presence is the review actually having happened.
              // dim.manual alone says "this dimension is reviewable", not "reviewed" —
              // gating the badge on it stamped "Reviewed by SeenBy" on the default
              // score of 0 that an unassessed client carries.
              const evidence =
                dim.key === "brand_authority"
                  ? score?.brand_authority_evidence ?? []
                  : dim.key === "content_quality"
                    ? score?.content_quality_evidence ?? []
                    : []
              const reviewed = dim.manual && evidence.length > 0
              return (
                <div key={dim.key} className="card-lift rounded-xl border bg-card p-4">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <DimensionInfo label={dim.label} description={dim.description} />
                      <p className="mt-0.5 text-xs text-muted-foreground">
                        {dim.weight} weight
                        {reviewed && (
                          <span className="ml-1.5 italic">· Based on public evidence · Reviewed by SeenBy</span>
                        )}
                        {dim.manual && !reviewed && (
                          <span className="ml-1.5 italic">· Not yet reviewed</span>
                        )}
                      </p>
                    </div>
                    <ScoreBadge score={raw} showBand className="shrink-0" />
                  </div>
                  <div className="mt-3 h-1.5 w-full overflow-hidden rounded-full bg-muted">
                    <div
                      className={cn("h-full rounded-full transition-all", barClass)}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                  {dim.key === "brand_authority" && score && (score.brand_authority_evidence ?? []).length > 0 && (
                    <ul className="ml-4 mt-1 list-disc text-sm text-muted-foreground">
                      {(score.brand_authority_evidence ?? []).map((b, i) => (
                        <li key={i}>{b}</li>
                      ))}
                    </ul>
                  )}
                  {dim.key === "content_quality" && score && (score.content_quality_evidence ?? []).length > 0 && (
                    <ul className="ml-4 mt-1 list-disc text-sm text-muted-foreground">
                      {(score.content_quality_evidence ?? []).map((b, i) => (
                        <li key={i}>{b}</li>
                      ))}
                    </ul>
                  )}
                </div>
              )
            })}
          </div>
        </section>
      )}

      {/* 5. What we're working on — condensed issues + top next steps (clients
          only). id targeted by the period summary's "View evidence" link on
          Next Actions. */}
      {!isProspect && ((issues && issues.length > 0) || (actions && actions.length > 0)) && (
        <section
          id="working-on"
          className="reveal scroll-mt-4 rounded-xl border bg-card p-5"
          style={{ animationDelay: "270ms" }}
        >
          <SectionHeading
            action={
              overview.has_content_plan ? (
                <Link
                  href={`/view/${token}/content-plan`}
                  className="inline-flex shrink-0 items-center gap-1 text-xs font-medium text-primary hover:underline"
                >
                  See the full plan
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              ) : undefined
            }
          >
            What We&apos;re Working On
          </SectionHeading>

          {issues && issues.length > 0 && (
            <ul className="mt-3 space-y-1.5">
              {issues.flatMap((group) =>
                group.issues.slice(0, 1).map((issue) => (
                  <li
                    key={`${group.dimension}-${issue}`}
                    className="flex items-start gap-2 text-sm text-muted-foreground"
                  >
                    <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-score-watch-fg" />
                    {issue}
                  </li>
                )),
              )}
            </ul>
          )}

          {actions && actions.length > 0 && (
            <ul className="mt-3 space-y-2">
              {actions.slice(0, 3).map((a, i) => (
                <li
                  key={`${a.generated_at}-${i}`}
                  className="flex items-start gap-3 rounded-md border bg-background p-3"
                >
                  <span
                    className={cn(
                      "mt-0.5 shrink-0 rounded-full border px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide",
                      PRIORITY_CLASS[a.priority] ?? PRIORITY_CLASS.low,
                    )}
                  >
                    {a.priority}
                  </span>
                  <p className="text-sm">{a.action_text}</p>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}

      {/* 5.5 What we're fixing — remediation loop with status (clients only).
          id targeted by the period summary's "View evidence" link on Risks
          and Work Underway. */}
      {!isProspect && progress && progress.length > 0 && (
        <section id="progress" className="reveal scroll-mt-4" style={{ animationDelay: "300ms" }}>
          <ClientProgressList items={progress} />
        </section>
      )}

      {/* 5.75 Measurement — stability + impact (clients only, only if data) */}
      {!isProspect && ((stability && stability.length > 0) || (impact && impact.length > 0)) && (
        <section className="reveal" style={{ animationDelay: "315ms" }}>
          <SectionHeading>Measurement</SectionHeading>
          <div className="grid gap-3 sm:grid-cols-2">
            {stability && stability.length > 0 && (
              <StabilityCard entries={stability} />
            )}
            {impact && impact.length > 0 && (
              <ImpactSummaryCard summaries={impact} />
            )}
          </div>
        </section>
      )}

      {/* 6. Trends — score history + AI traffic (clients only) */}
      {!isProspect && (
        <section className="reveal space-y-6" style={{ animationDelay: "330ms" }}>
          <ScoreHistoryChart points={overview.score_history} />
          <AiTrafficChart points={overview.traffic} />
        </section>
      )}
    </div>
  )
}
