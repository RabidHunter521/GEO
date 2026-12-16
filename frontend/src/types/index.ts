// frontend/src/types/index.ts

export type Platform =
  | "chatgpt"
  | "perplexity"
  | "gemini"
  | "claude"
  | "google_aio"
  | "google_ai_mode"

export const SCAN_PLATFORMS: Platform[] = [
  "chatgpt",
  "perplexity",
  "gemini",
  "claude",
  "google_aio",
  "google_ai_mode",
]

// Platforms that feed AI Citability. Mirrors SCORED_PLATFORMS in
// backend/app/core/constants.py: the Google surfaces are reported, not scored.
export const SCORED_PLATFORMS: Platform[] = ["chatgpt", "perplexity", "gemini", "claude"]

export const PLATFORM_LABELS: Record<Platform, string> = {
  chatgpt: "ChatGPT",
  perplexity: "Perplexity",
  gemini: "Gemini",
  claude: "Claude",
  google_aio: "Google AI Overviews",
  google_ai_mode: "Google AI Mode",
}

export interface PlatformBreakdownEntry {
  visibility: number
  queries: number
  detected: number
  status: "ok" | "unavailable"
  // false = reported but not part of AI Citability (Google surfaces).
  // Absent on breakdowns written before the flag: those were all scored.
  scored?: boolean
  // Surfaces that don't always answer (Google AI Overviews): how many of
  // `queries` showed an AI answer at all.
  answers_shown?: number
  // v1.5.0+: "discovery" = queries/detected count recommendation + local
  // questions only; "all_questions" = the client had none, so every question
  // counted. Absent on older breakdowns (every question counted).
  basis?: "discovery" | "all_questions"
}

export type PlatformBreakdown = Partial<Record<Platform, PlatformBreakdownEntry>>

export type CustomQuestionCategory = "recommendation" | "local" | "brand" | "comparison"

export interface CustomQuestion {
  text: string
  category: CustomQuestionCategory
}

export interface Client {
  id: string
  name: string
  /** Other names AI answers may use for the brand; any counts as Seen by AI. */
  brand_aliases: string[]
  /** What buyers call the business; fills {industry} in scan questions. */
  buyer_term: string | null
  /** Admin-written questions asked on every scan after the generated ones. */
  custom_questions: CustomQuestion[]
  website: string
  industry: string
  description: string | null
  target_audience: string | null
  city: string | null
  state: string | null
  country: string | null
  phone: string | null
  contact_email: string | null
  // Admin-only legal identity (SSM). Never shown in the client view.
  legal_name: string | null
  registration_number: string | null
  logo_url: string | null
  brand_authority_score: number
  brand_authority_evidence: string | null
  content_quality_score: number
  content_quality_evidence: string | null
  technical_foundations_verified: boolean
  structured_data_verified: boolean
  score_drop_threshold: number
  scan_cadence_days: number
  avg_deal_value_rm: number | null
  visitor_to_lead_pct: number
  lead_to_customer_pct: number
  enabled_platforms: Platform[]
  share_token: string | null
  share_token_created_at: string | null
  share_token_expires_at: string | null
  share_last_viewed_at: string | null
  share_view_count: number
  // GA4 property for automated AI-referral traffic sync; null = manual mode.
  ga4_property_id: string | null
  created_at: string
  archived_at: string | null
  is_prospect: boolean
  internal_notes: string | null
  // Industry intelligence pack. null = no pack reviewed yet, which keeps the
  // client on the legacy scan templates. The version is server-stamped from the
  // pack registry and is never editable by an admin.
  industry_pack: string | null
  industry_subcategory: string | null
  industry_pack_version: string | null
  // Removes this client from cohort benchmark aggregates in both directions:
  // they stop contributing to peer numbers and stop receiving a comparison.
  // Forward-looking only — does not rewrite an already-approved snapshot.
  benchmark_opt_out: boolean
  // Email the client when a win is confirmed ("ChatGPT now recommends you
  // for ..."). Off by default; wins are recorded either way.
  win_notifications_enabled: boolean
  // Run a scan automatically every scan_cadence_days (daily check, at most
  // once a day, under the same spend caps as a manual scan). Off by default.
  auto_scan_enabled: boolean
  // Service plan; decides which client-view surfaces the share link shows.
  // null = not set, which shows everything.
  plan: ClientPlan | null
}

export type ClientPlan = "basic" | "executive"

export interface ShareTokenResponse {
  share_token: string
  share_token_created_at: string
  share_token_expires_at: string | null
}

export interface ClientListItem extends Client {
  latest_overall_score: number | null
  last_scan_at: string | null
  previous_overall_score: number | null
  latest_scan_status: "pending" | "running" | "completed" | "failed" | null
  latest_scan_triggered_at: string | null
  next_scan_due: string | null
  is_scan_overdue: boolean
}

export interface Competitor {
  id: string
  client_id: string
  name: string
  website: string | null
  /** Other names for the competitor, e.g. a former name after a rebrand. */
  brand_aliases: string[]
}

// Guarantee engine — a written commitment: baseline → target by deadline.
export interface Guarantee {
  id: string
  client_id: string
  metric: string
  baseline_value: number
  target_value: number
  start_date: string
  deadline_date: string
  status: "active" | "met" | "missed" | "void"
  resolved_at: string | null
  admin_note: string | null
}

export interface GuaranteeProgress {
  id: string
  metric: string
  baseline_value: number
  target_value: number
  start_date: string
  deadline_date: string
  status: string
  current_value: number | null
  points_needed: number
  points_gained: number
  days_total: number
  days_remaining: number
  state: "met" | "on_track" | "at_risk" | "deadline_passed"
}

// Causal proof trend (admin) — optimized vs benchmark visibility per scan.
export interface CausalityPoint {
  scan_id: string
  completed_at: string
  optimized_frequency: number | null
  control_frequency: number | null
}

export interface CausalityResponse {
  points: CausalityPoint[]
}

// Benchmark query SeenBy deliberately leaves alone (causal proof).
export interface ControlQuery {
  id: string
  client_id: string
  query_text: string
  category: string
  active: boolean
  created_at: string
}

export interface GeoScore {
  id: string
  client_id: string
  scan_id: string
  ai_citability: number
  brand_authority: number
  content_quality: number
  technical_foundations: number
  structured_data: number
  overall_score: number
  platform_breakdown: PlatformBreakdown | null
  computed_at: string
}

export interface ScoreBand {
  name: "excellent" | "good" | "fair" | "developing" | "low"
  color: "green" | "yellow" | "red"
}

export interface ToolkitFiles {
  id: string
  client_id: string
  llms_txt: string
  schema_json: string
  robots_txt: string
  llms_full_txt: string | null
  generated_at: string
  llms_verified: boolean
  schema_verified: boolean
  robots_verified: boolean
  llms_full_verified: boolean
  verified_at: string | null
}

export interface VerificationResult {
  llms_verified: boolean
  schema_verified: boolean
  robots_verified: boolean
  llms_full_verified: boolean
  technical_foundations_updated: boolean
  structured_data_updated: boolean
}

export interface CompetitorQueryBreakdown {
  platform: Platform
  category: string
  query_text: string
  brand_detected: boolean
}

export interface CompetitorScore {
  id: string
  name: string
  website: string | null
  ai_citability: number
  queries: CompetitorQueryBreakdown[]
  is_winning: boolean
  platform_visibility: Partial<Record<Platform, number>>
  winning_platforms: Platform[]
}

export interface CompetitorIntelligenceResponse {
  client_ai_citability: number | null
  client_platform_visibility: Partial<Record<Platform, number>>
  competitors: CompetitorScore[]
  last_scan_at: string | null
}

// ── Win/loss analysis (admin only) ───────────────────────────────────────────

export type WinLossOutcome = "won" | "lost" | "shared" | "open"

export interface ContentBrief {
  id: string
  title: string
  angle: string
  outline: string[]
  competitors_seen: string[]
  generated_at: string
}

export interface WinLossEntry {
  result_id: string
  platform: Platform
  category: string
  query_text: string
  client_seen: boolean
  competitors_seen: string[]
  outcome: WinLossOutcome
  brief: ContentBrief | null
}

export interface WinLossResponse {
  scan_id: string | null
  last_scan_at: string | null
  summary: Partial<Record<WinLossOutcome, number>>
  entries: WinLossEntry[]
}

// ── Visibility trends ─────────────────────────────────────────────────────────

export interface TrendScanPoint {
  scan_id: string
  completed_at: string
}

export interface TrendSeries {
  competitor_id: string | null // null = the client
  name: string
  points: (number | null)[]
}

export interface CompetitorTrendsResponse {
  scans: TrendScanPoint[]
  client: TrendSeries
  competitors: TrendSeries[]
}

// ── Industry benchmark ────────────────────────────────────────────────────────

export interface IndustryBenchmark {
  industry: string
  peer_count: number
  client_score: number
  industry_average: number
  rank: number
  top_percent: number
}

// ── Scan diff ("Since last scan") ────────────────────────────────────────────

export interface ScanDiffQuery {
  platform: string
  category: string
  query_text: string
}

export interface ScanDiffResponse {
  latest_scan_id: string | null
  previous_scan_id: string | null
  latest_scan_at: string | null
  previous_scan_at: string | null
  latest_visibility: number | null
  previous_visibility: number | null
  newly_seen: ScanDiffQuery[]
  newly_unseen: ScanDiffQuery[]
  has_comparison: boolean
}

export interface ActivityLogEntry {
  id: string
  event_type: string
  note: string
  created_at: string
  // Admin-only: who caused it. null = System (background work, scripts).
  actor_name: string | null
}

export interface Report {
  id: string
  client_id: string
  r2_url: string
  period_start: string
  period_end: string
  overall_score: number
  generated_at: string
  sent_at: string | null
}

export interface ScanQueryResult {
  id: string
  scan_id: string
  platform: Platform
  competitor_id: string | null
  competitor_name: string | null
  category: string
  query_text: string
  response_text: string | null
  brand_detected: boolean
  hallucination_flagged: boolean
  recommendation_position: number | null
  // false = Google showed no AI Overview for this search (Not seen by AI,
  // nothing to quote). null/true = an answer was shown.
  answer_shown?: boolean | null
  // Benchmark row deliberately left unoptimized — labeled, never aggregated.
  is_control: boolean
  created_at: string
}

export interface ContentTopic {
  topic: string
  status: "strong" | "weak" | "missing"
}

export interface ContentEntity {
  entity: string
  covered: boolean
}

export interface ContentMetrics {
  word_count: number
  h1_count: number
  faq_count: number
  blog_count: number
  schema_present: boolean
}

export interface SuggestedContentItem {
  topic: string
  title: string
  rationale: string
}

export interface ContentAnalysis {
  id: string
  client_id: string
  status: "pending" | "running" | "completed" | "failed"
  topics_json: ContentTopic[]
  entities_json: ContentEntity[]
  suggested_content_json: SuggestedContentItem[]
  entity_coverage_score: number
  content_metrics_json: ContentMetrics
  content_quality_recommendation: string | null
  pages_crawled: number
  analyzed_at: string
}

export interface RoadmapItem {
  week: number // 1–12
  theme: string
  priority: "high" | "medium" | "low"
  target_queries: string[]
  competitors_winning: string[]
  content_type: string
  suggested_title: string
  rationale: string
  article_content: string | null
}

export interface ContentRoadmap {
  id: string
  client_id: string
  status: "pending" | "running" | "completed" | "failed"
  roadmap_json: RoadmapItem[]
  source_query_count: number
  generated_at: string
}

export interface ActionRecommendation {
  id: string
  client_id: string
  action_text: string
  dimension: "ai_citability" | "brand_authority" | "content_quality" | "technical_foundations" | "structured_data"
  estimated_impact: number
  priority: "high" | "medium" | "low"
  status: "open" | "done" | "dismissed" | "superseded"
  generated_at: string
}

// ── Command Center (admin overview) ──────────────────────────────────────────
// Mirrors backend/app/schemas/command_center.py field-for-field. Read-only
// aggregation — no fields beyond what that schema stores.

export interface MetricValue {
  // null when there is nothing stored to report — never a fabricated 0.
  value: number | null
  delta: number | null
  // Opaque display string ("Observed", "Reviewed", "Composite (v1.4.0)",
  // "Unavailable", ...). NOT the EvidenceLevel union — render directly.
  evidence_label: string
}

export interface CommandCenterMetrics {
  ai_presence: MetricValue
  accuracy: MetricValue
  growth_readiness: MetricValue
  business_impact: MetricValue
}

export interface PeriodStory {
  headline: string
  bullets: string[]
}

export interface AttentionSummary {
  accuracy_risks: number
  overdue_actions: number
  stale_scan: boolean
}

export interface DeliverySummary {
  // Deliberately three fields — no "waiting for client" state exists yet.
  in_progress: number
  ready_to_publish: number
  completed_last_30d: number
}

export interface CommandCenterAction {
  id: string
  action_text: string
  priority: "high" | "medium" | "low"
  // Includes the dimension label as a prefix, e.g. "AI Citability: estimated
  // +2.0 points to Growth Readiness".
  reason: string
}

export interface CommandCenter {
  metrics: CommandCenterMetrics
  period_story: PeriodStory
  attention: AttentionSummary
  delivery: DeliverySummary
  priority_actions: CommandCenterAction[]
}

export interface AiTrafficSnapshot {
  id: string
  client_id: string
  period: string
  ai_visitors: number
  // "manual" (admin-typed) | "ga4" (synced)
  source: "manual" | "ga4"
  // Per-referrer session counts (ga4 rows only), e.g. {"chatgpt.com": 140}
  breakdown: Record<string, number> | null
  created_at: string
  updated_at: string
}

export interface Ga4SyncReport {
  synced_periods: string[]
  skipped_manual: string[]
  error: string | null
}

export interface Scan {
  id: string
  client_id: string
  platform: string
  status: "pending" | "running" | "completed" | "failed"
  triggered_at: string
  completed_at: string | null
  results: ScanQueryResult[]
}

// ── Read-only client view (/view/[token]) ────────────────────────────────────
// Wire names are client-safe by design: seen_by_ai, ai_search_ranking,
// visibility_frequency. Never extend these with internal fields.

export interface ClientViewProfile {
  name: string
  website: string
  industry: string
  logo_url: string | null
  is_prospect: boolean
}

export interface ClientViewScore {
  overall_score: number
  ai_visibility: number
  brand_authority: number
  content_quality: number
  technical_foundations: number
  structured_data: number
  computed_at: string
  brand_authority_evidence: string[]
  content_quality_evidence: string[]
}

export interface ClientViewScorePoint {
  overall_score: number
  computed_at: string
}

export interface ClientViewTrafficPoint {
  period: string
  ai_visitors: number
  /** "manual" (typed by the SeenBy team) | "ga4" (synced from the client's property). */
  source: string
}

export interface ClientViewPlatform {
  platform_label: string
  seen_by_ai: boolean
  visibility_frequency: number | null // null = platform unavailable during latest scan
  // false = shown for reference, not yet part of the score (Google surfaces)
  in_score?: boolean
  // Google AI Overviews only: questions that showed an AI Overview at all
  ai_overviews_shown?: number | null
  questions_checked?: number | null
}

export interface ClientViewBenchmark {
  industry: string
  peer_count: number
  industry_average: number
  top_percent: number
}

export interface ClientViewTrafficValue {
  period: string
  ai_visitors: number
  est_leads: number | null
  est_pipeline_rm: number | null
  est_won_rm: number | null
  // Pre-formatted per-platform split ("ChatGPT 140 · Perplexity 60"), GA4 months only.
  breakdown_label?: string | null
}

export type RemediationStatus = "flagged" | "in_progress" | "corrected"

// Admin-side remediation item (full detail; client view uses ClientViewProgressItem).
export interface RemediationItem {
  id: string
  // "misinformation" items are spawned by a confirmed compliance finding and
  // are admin-only — the client view allowlists the other two.
  item_type: "hallucination" | "content_gap" | "misinformation"
  platform: string
  label: string
  detail: string | null
  status: RemediationStatus
  first_seen_at: string
  resolved_at: string | null
}

// --- AI misinformation compliance (admin-only) --------------------------------
// Nothing below "confirmed" reaches a client surface, and `quote` is verbatim AI
// text — these types must never be used on a /view page.
export type MisinformationStatus =
  | "suggested"
  | "confirmed"
  | "dismissed"
  | "corrected"
  | "candidate_fixed"
  | "verified_fixed"

export interface MisinformationFinding {
  id: string
  quote: string
  category: string
  category_label: string
  rule_key: string | null
  rule_text: string | null
  severity: "high" | "medium" | "low"
  explanation: string
  status: MisinformationStatus
  platform: string
  platform_label: string
  query_text: string
  detected_at: string
  reviewed_at: string | null
  resolved_at: string | null
  admin_note: string | null
}

export interface MisinformationQueue {
  findings: MisinformationFinding[]
  counts: Record<string, number>
}

export interface ClientViewProgressItem {
  item_type: "hallucination" | "content_gap"
  type_label: string
  platform_label: string | null
  label: string
  detail: string | null
  status: "flagged" | "in_progress" | "corrected"
  status_label: string
}

export interface ClientViewProofCard {
  kind: "win" | "loss"
  platform_label: string
  category: string
  excerpt: string
}

// Deterministic, plain-English period summary (Task 4). Every string is
// built server-side from stored values — never render these as HTML, and
// never add a field here that isn't already independently whitelisted
// elsewhere on this surface.
export interface ClientViewPeriodSummary {
  headline: string
  wins: string[]
  risks: string[]
  work_underway: string[]
  next_actions: string[]
}

export interface ClientViewOverview {
  profile: ClientViewProfile
  latest_score: ClientViewScore | null
  platforms: ClientViewPlatform[]
  benchmark: ClientViewBenchmark | null
  score_history: ClientViewScorePoint[]
  traffic: ClientViewTrafficPoint[]
  traffic_value: ClientViewTrafficValue | null
  change_narrative: string | null
  change_narrative_period: string | null
  has_our_work: boolean
  has_content_plan: boolean
  /** False when the client's plan doesn't include competitor monitoring. */
  show_competitors: boolean
  has_progress: boolean
  /** Whether the Reputation tab has an actual finding to show (not just locations). */
  has_reputation: boolean
  has_work_log: boolean
  improvements_last_30d: number
  fixed_this_month: number
  last_checked_at: string | null
  next_check_due: string | null
  is_stale: boolean
  proof_cards?: ClientViewProofCard[]
  causal_trend?: ClientViewCausalTrend | null
  commitment?: ClientViewCommitment | null
  period_summary: ClientViewPeriodSummary
}

export interface ClientViewScanResult {
  platform_label: string
  category: string
  query_text: string
  seen_by_ai: boolean
  ai_search_ranking: number | null
  excerpt?: string | null
  excerpt_kind?: "win" | "loss" | null
  // false only when Google showed no AI Overview for this search.
  ai_answer_shown?: boolean
  // false = from a surface not yet part of the score
  in_score?: boolean
}

export interface ClientViewScan {
  completed_at: string | null
  results: ClientViewScanResult[]
}

export interface ClientViewCompetitorQuery {
  platform_label: string
  category: string
  query_text: string
  seen_by_ai: boolean
}

export interface ClientViewCompetitor {
  name: string
  website: string | null
  visibility_frequency: number
  is_winning: boolean
  platform_visibility: Record<string, number>
  winning_platform_labels: string[]
  takeaway: string | null
  queries: ClientViewCompetitorQuery[]
}

export interface ViewHeadlineBattle {
  rival_name: string
  query_text: string
  platform_label: string
  move_title: string | null
  move_angle: string | null
}

export interface ClientViewCommitment {
  metric_label: string
  baseline: number
  target: number
  current: number | null
  deadline: string
  state: "achieved" | "in_progress" | "missed"
}

export interface ClientViewCausalTrend {
  dates: string[]
  optimized: (number | null)[]
  left_alone: (number | null)[]
}

export interface ClientViewCompetitors {
  your_visibility_frequency: number | null
  your_platform_visibility: Record<string, number>
  competitors: ClientViewCompetitor[]
  last_scan_at: string | null
  headline_battle?: ViewHeadlineBattle | null
}

export interface ClientViewTrendSeries {
  name: string
  is_you: boolean
  points: (number | null)[]
}

export interface ClientViewCompetitorTrends {
  checked_at: string[]
  series: ClientViewTrendSeries[]
}

// ── AI Mirror (day-one) ──────────────────────────────────────────────────────
// Mirrors backend/app/schemas/ai_mirror.py. The client-view shapes carry
// verbatim excerpts and counts only; the admin shapes add the full stored
// answer and the inaccuracy flag.
export type MirrorSideStatus = "seen" | "not_seen" | "no_answer" | "no_overview"

export interface ClientViewMirrorSide {
  name: string
  question: string | null
  status: MirrorSideStatus
  excerpts: string[]
}

export interface ClientViewMirrorPlatform<S extends ClientViewMirrorSide = ClientViewMirrorSide> {
  platform_label: string
  same_question: boolean
  you: S
  competitor: S
  buyer_answers_total: number
  buyer_answers_you: number
  buyer_answers_competitor: number
}

export interface ClientViewMirror<P extends ClientViewMirrorPlatform = ClientViewMirrorPlatform> {
  status: "ready" | "no_scan" | "no_competitors"
  checked_at: string | null
  competitor_name: string | null
  competitor_basis: "buyer_answers" | "visibility" | null
  platforms: P[]
}

export interface AiMirrorSide extends ClientViewMirrorSide {
  response_text: string | null
  flagged_inaccurate: boolean
}

export interface AiMirrorPlatform extends ClientViewMirrorPlatform<AiMirrorSide> {
  platform: string
}

export type AiMirrorResponse = ClientViewMirror<AiMirrorPlatform>

export interface ClientViewReport {
  id: string
  period_start: string
  period_end: string
  overall_score: number
  generated_at: string
  download_url: string
}

export interface ClientViewAction {
  action_text: string
  dimension: "ai_citability" | "brand_authority" | "content_quality" | "technical_foundations" | "structured_data"
  priority: "high" | "medium" | "low"
  generated_at: string
}

export interface ClientViewIssueGroup {
  dimension: "ai_visibility" | "brand_authority" | "content_quality" | "technical_foundations" | "structured_data"
  dimension_label: string
  issues: string[]
  /** Present only for dimensions a person reviewed; render the badge from this, never from the dimension name. */
  evidence_label: string | null
}

// Truth-health data is exposed only through the share-token view. These are
// deliberately not the admin Truth Vault types: no draft values, identifiers,
// evidence URLs, reviewer notes, approval identities, or source metadata.
export interface ClientViewLocationSummary {
  name: string
  city: string | null
  hours_summary: string | null
  service_categories: string[]
}

export interface ClientViewReviewedConflictSummary {
  summary: string
  status_label: "Open" | "Corrected" | "Resolved"
}

export interface ClientViewTruthHealth {
  locations: ClientViewLocationSummary[]
  fact_freshness: string | null
  reviewed_open_issue_count: number
  corrected_count: number
  open_issues: ClientViewReviewedConflictSummary[]
  resolved_issues: ClientViewReviewedConflictSummary[]
}

// --- Deliverables surfaced read-only on the client view ---

export interface ClientViewRoadmapItem {
  week: number
  theme: string
  priority: "high" | "medium" | "low"
  content_type: string
  suggested_title: string
  rationale: string
  target_queries: string[]
  competitors_winning: string[]
  article_content: string | null
}

export interface ClientViewRoadmap {
  items: ClientViewRoadmapItem[]
  source_query_count: number
  generated_at: string
}

export interface ClientViewTopic {
  topic: string
  status: "strong" | "weak" | "missing"
}

export interface ClientViewEntity {
  entity: string
  covered: boolean
}

export interface ClientViewSuggestedContent {
  topic: string
  title: string
  rationale: string
}

export interface ClientViewContentGaps {
  topics: ClientViewTopic[]
  entities: ClientViewEntity[]
  suggested_content: ClientViewSuggestedContent[]
  quality_recommendation: string | null
  analyzed_at: string
}

// ── Competitor Gap Matrix (/clients/gap-matrix) ───────────────────────────────

export interface GapCell {
  category: string
  client_visibility: number | null
  top_competitor_visibility: number | null
  top_competitor_name: string | null
  competitors_winning: boolean
}

export interface GapMatrixRow {
  client_id: string
  client_name: string
  cells: GapCell[]
}

export interface GapMatrixResponse {
  categories: string[]
  rows: GapMatrixRow[]
}

// ── Dimension Assessment (assisted manual scoring) ────────────────────────────

export type AssessmentDimension = "brand_authority" | "content_quality"

export interface DimensionAssessment {
  id: string
  dimension: AssessmentDimension
  suggested_score: number
  final_score: number | null
  status: "suggested" | "accepted" | "adjusted"
  evidence_bullets: string[]
  raw_narrative: string | null
  generated_at: string
  reviewed_at: string | null
  /** Evidence as the admin edited it; null = the suggestion was kept. */
  final_bullets: string[] | null
  adjustment_reason: string | null
  reviewed_by: string | null
  /** The points checklist (SCORE_VERSION v1.6.0+); null on older rows. */
  criteria: AssessmentCriterion[] | null
}

/** One item of the Brand Authority / Content Quality points checklist. */
export interface AssessmentCriterion {
  key: string
  label: string
  max: number
  /** "measured" | "recorded" | "judged" */
  basis: string
  /** Suggested points. */
  points: number
  /** Points as reviewed; null until reviewed. */
  final_points: number | null
  /** Client-safe evidence sentence. */
  evidence: string | null
  /** Admin-only: what to run or fix to measure or improve this item. */
  admin_hint: string | null
}

/** Where one manual dimension's review stands (GET .../assessments/status). */
export interface DimensionReviewStatus {
  dimension: AssessmentDimension
  score: number | null
  reviewed_at: string | null
  reviewed_by: string | null
  adjustment_reason: string | null
  evidence: string[]
  review_due: boolean
  due_reason: "never_reviewed" | "stale" | "method_changed" | null
  criteria: AssessmentCriterion[] | null
}

/** A client whose Brand Authority or Content Quality review is due. */
export interface ReviewDueItem {
  client_id: string
  client_name: string
  dimension: AssessmentDimension
  last_reviewed_at: string | null
  due_reason: "never_reviewed" | "stale" | "method_changed"
}

// ── Citation Provenance / Share-of-Source ─────────────────────────────────────

export interface SourcePresence {
  competitor_id: string
  name: string
}

export interface AcquisitionSource {
  url: string
  domain: string
  title: string | null
  citation_count: number
  competitors_present: SourcePresence[]
}

export interface BrandShare {
  competitor_id: string | null
  name: string
  sources_present: number
  share_pct: number
}

export interface DomainAnswers {
  domain: string
  answers: number
}

export interface PlatformSourceBreakdown {
  platform: Platform
  total_third_party_sources: number
  client_share_pct: number
  top_domains: DomainAnswers[]
}

export interface ShareOfSource {
  last_scan_at: string | null
  total_third_party_sources: number
  client_share: BrandShare | null
  competitor_shares: BrandShare[]
  acquisition_list: AcquisitionSource[]
  flip_targets: AcquisitionSource[]
  by_platform: PlatformSourceBreakdown[]
}

export interface ShareOfSourceHistoryPoint {
  computed_at: string
  client_share_pct: number
  total_third_party_sources: number
  // True when this point measured a different source pool from the previous
  // one (more platforms tracked, or a changed method): a new baseline.
  coverage_changed: boolean
}

export interface SiteAIReadiness {
  name: string
  website: string | null
  checked: boolean
  has_llms_txt: boolean
  blocked_ai_bots: string[]
  schema_types: string[]
  competitor_id?: string | null
}

export interface CompetitorAIReadiness {
  client: SiteAIReadiness
  competitors: SiteAIReadiness[]
}

// ── Site AI-Readiness Audit ──────────────────────────────────────────────────

export type SiteAuditStatus = "pass" | "warn" | "fail" | "unknown"

export interface SiteAuditCheck {
  id: string
  label: string
  status: SiteAuditStatus
  detail: string
  fix: string
}

export interface SiteAudit {
  id: string
  client_id: string
  checks: SiteAuditCheck[]
  passed: number
  warned: number
  failed: number
  unknown: number
  created_at: string
}

export interface SiteAuditLatest {
  audit: SiteAudit
  fixed: string[]
  regressed: string[]
  has_previous: boolean
}

export interface CompetitorSiteAudit {
  competitor_id: string
  name: string
  website: string | null
  checks: SiteAuditCheck[]
  passed: number
  warned: number
  failed: number
  unknown: number
  note: string
}

// ── Content Studio ───────────────────────────────────────────────────────────

export interface PageAuditCheck {
  id: string
  label: string
  status: "pass" | "warn" | "fail"
  detail: string
  points: number
}

export interface PageAuditSuggestion {
  section: string
  issue: string
  rewrite: string
}

export interface PageAudit {
  id: string
  client_id: string
  url: string
  score: number
  checks: PageAuditCheck[]
  suggestions: PageAuditSuggestion[]
  suggestions_failed: boolean
  created_at: string
}

export interface PageAuditListItem {
  id: string
  url: string
  score: number
  previous_score: number | null
  created_at: string
}

export type DeliverableType = "faq_pack" | "comparison_page" | "glossary"

export interface ContentDeliverable {
  id: string
  client_id: string
  type: DeliverableType
  competitor_id: string | null
  title: string
  body_md: string
  status: "draft" | "reviewed"
  generated_at: string
  reviewed_at: string | null
}

// --- Authority & Presence Tracker (Phase 4) ---
export type AuthorityAssetType =
  | "directory" | "review_platform" | "social" | "knowledge_graph" | "media" | "other"
export type AuthorityStatus = "missing" | "in_progress" | "live" | "verified"

export interface AuthorityReviewSnapshot {
  date: string
  rating: number
  count: number
}
export interface AuthorityAsset {
  id: string
  asset_key: string | null
  name: string
  asset_type: AuthorityAssetType
  url: string | null
  status: AuthorityStatus
  notes: string | null
  provenance_domain: string | null
  review_snapshots: AuthorityReviewSnapshot[]
  found_nap: { name?: string | null; phone?: string | null; address_text?: string | null } | null
  nap_mismatch: boolean
  last_checked_at: string | null
  seen_in_ai_sources: number
}
export interface AuthorityCatalogItem {
  key: string
  name: string
  type: AuthorityAssetType
  provenance_domain: string | null
  url_hint: string | null
  suggested_industries: string[]
  added: boolean
  /** "core" when the client's industry pack names this as a priority asset. */
  priority: "core" | "standard"
}
export interface AuthoritySuggestedDomain {
  domain: string
  count: number
  catalog_key: string | null
}
export interface AuthoritySummary {
  total: number
  live: number
  verified: number
  covered_top_domains: number
  total_top_domains: number
}
export interface AuthorityView {
  assets: AuthorityAsset[]
  suggested_next: AuthoritySuggestedDomain[]
  summary: AuthoritySummary
}
export interface AuthorityVerifyResponse {
  asset: AuthorityAsset
  note: string
}
export interface AddAuthorityAssetItem {
  asset_key?: string
  name?: string
  asset_type?: AuthorityAssetType
  url?: string
  provenance_domain?: string
}

// --- Client work log (Phase 5) ---
export type WorkLogCategory =
  | "technical" | "content" | "authority" | "visibility" | "correction"
export type WorkLogStatus = "suggested" | "published" | "dismissed"

export interface WorkLogEntry {
  id: string
  category: WorkLogCategory
  category_label: string
  description: string
  source: "auto" | "manual"
  status: WorkLogStatus
  entry_date: string
  created_at: string
  published_at: string | null
}

// A suggestion in the cross-client Review Queue — WorkLogEntry plus the client
// it belongs to (see WorkLogSuggestionOut in backend/app/schemas/work_log.py).
export interface WorkLogSuggestion extends WorkLogEntry {
  client_id: string
  client_name: string
}

// Public, client-safe work-log entry (whitelisted fields only — no ids,
// source, or status; see ClientViewWorkLogItem in backend/app/schemas/client_view.py).
export interface ClientViewWorkLogItem {
  description: string
  category: WorkLogCategory
  category_label: string
  entry_date: string
}

export interface ClientViewActionPlanItem {
  title: string
  status_label: string
  due_month: string | null
  client_safe_summary: string | null
  destination_url: string | null
}

export interface ClientViewCompletedWorkItem {
  title: string
  status_label: string
  due_month: string | null
  completed_month: string | null
  client_safe_summary: string | null
  destination_url: string | null
  verification_claim: string | null
}

// --- Outcome Actions (Phase 2 delivery operating system) ---
export type OutcomeActionType =
  | "content" | "technical" | "structured_data" | "fact_correction"
  | "accuracy_review" | "authority" | "local_presence"
  | "competitor_response" | "measurement"

export type OutcomeActionStatus =
  | "detected" | "recommended" | "approved_internal" | "in_progress"
  | "waiting_client" | "ready_to_publish" | "published"
  | "waiting_verification" | "verified" | "no_change" | "superseded" | "dismissed"

export interface OutcomeAction {
  id: string
  client_id: string
  scan_id: string | null
  work_log_entry_id: string | null
  content_deliverable_id: string | null
  source_kind: string
  source_ref: string | null
  title: string
  rationale: string
  action_type: OutcomeActionType
  priority: string
  priority_score: number | null
  priority_reasons: { version?: string; reasons?: string[]; inputs?: Record<string, number> } | null
  confidence: string
  status: OutcomeActionStatus
  owner: string | null
  due_date: string | null
  destination_url: string | null
  client_safe_summary: string | null
  verification_result: {
    scan_id: string
    basis: "visibility_change" | "no_change" | "query_presence"
    before_seen?: boolean | null
    after_seen?: boolean | null
    claim?: string | null
  } | null
  published_at: string | null
  verified_at: string | null
  created_at: string
  updated_at: string
}

export interface OutcomeActionListResponse {
  actions: OutcomeAction[]
  total: number
}

export interface OutcomeActionCreate {
  source_kind: string
  source_ref: string
  title: string
  rationale: string
  action_type: OutcomeActionType
  priority: string
  confidence: string
  scan_id?: string | null
  work_log_entry_id?: string | null
  content_deliverable_id?: string | null
  owner?: string | null
  due_date?: string | null
  destination_url?: string | null
  client_safe_summary?: string | null
  commercial_intent?: number | null
  visibility_gap?: number | null
  competitor_advantage?: number | null
  reputation_risk?: number | null
  demand?: number | null
  expected_influence?: number | null
  confidence_score?: number | null
  effort?: number | null
}

export interface OutcomeActionPatch {
  owner?: string | null
  due_date?: string | null
  client_safe_summary?: string | null
  destination_url?: string | null
  dismissal_reason?: string | null
  verification_result?: {
    scan_id: string
    basis: "visibility_change" | "no_change" | "query_presence"
    before_seen?: boolean | null
    after_seen?: boolean | null
    claim?: string | null
  } | null
  approval_decision?: "approved" | null
  approval_evidence?: string | null
  commercial_intent?: number | null
  visibility_gap?: number | null
  competitor_advantage?: number | null
  reputation_risk?: number | null
  demand?: number | null
  expected_influence?: number | null
  confidence_score?: number | null
  effort?: number | null
}

// --- Business locations and Truth Vault (admin only) ---
export interface OpeningPeriod {
  open: string
  close: string
}

export interface BusinessLocation {
  id: string
  client_id: string
  name: string
  slug: string
  is_primary: boolean
  active: boolean
  website: string | null
  address_line_1: string | null
  address_line_2: string | null
  city: string | null
  state: string | null
  postcode: string | null
  country: string | null
  phone: string | null
  latitude: number | null
  longitude: number | null
  service_area_json: unknown[] | Record<string, unknown> | null
  hours_json: Record<string, OpeningPeriod[]> | null
  booking_url: string | null
  created_at: string
  updated_at: string
}

export interface BusinessLocationInput {
  name?: string
  is_primary?: boolean
  website?: string | null
  address_line_1?: string | null
  address_line_2?: string | null
  city?: string | null
  state?: string | null
  postcode?: string | null
  country?: string | null
  phone?: string | null
  latitude?: number | null
  longitude?: number | null
  service_area_json?: unknown[] | Record<string, unknown> | null
  hours_json?: Record<string, OpeningPeriod[]> | null
  booking_url?: string | null
}

export interface TruthValue {
  value: string | number | boolean | unknown[] | Record<string, unknown> | null
  display_value: string
}

export type TruthFactVersionStatus = "draft" | "approved" | "retired"
export type TruthFactScope = "brand" | "location"

// Reviewer notes are intentionally not represented here. They are a private
// draft-workflow input, not a serializable contract for admin page consumers.
export interface TruthFactVersion {
  id: string
  truth_fact_id: string
  value: TruthValue
  status: TruthFactVersionStatus
  source_url: string | null
  effective_from: string | null
  effective_to: string | null
  approved_at: string | null
  approved_by: string | null
  created_at: string
}

export interface TruthFact {
  id: string
  client_id: string
  location_id: string | null
  fact_type: string
  fact_key: string
  created_at: string
  versions: TruthFactVersion[]
}

/** One pack fact worth approving, and where it stands (GET pack-fact-checklist). */
export interface PackFactChecklistItem {
  fact_type: string
  fact_key: string
  label: string
  required: boolean
  risk_sensitive: boolean
  /** Scan questions this fact fills for the client's subcategory. */
  question_count: number
  status: "approved" | "draft" | "missing"
}

export interface PreviewQuestion {
  text: string
  category: string
  counts_toward_score: boolean
  source: "pack" | "standard" | "custom"
}

export interface SkippedQuestion {
  /** Template with placeholders shown as [product]. */
  question: string
  needs: string[]
}

/** The client's own questions for the next scan. Nothing is run. */
export interface ScanPreview {
  pack_label: string | null
  questions: PreviewQuestion[]
  skipped: SkippedQuestion[]
  platform_count: number
  competitor_question_count: number
  benchmark_question_count: number
}

export interface TruthFactListResponse {
  facts: TruthFact[]
  total: number
}

export interface TruthFactDraftInput {
  value: TruthValue
  source_url?: string | null
  effective_from: string
}

// ── Answer stability — 5-state machine from repeated sampling (Phase 5) ──
export type StabilityState = "insufficient" | "emerging" | "repeated" | "stable" | "volatile"

export interface QueryStabilityEntry {
  tracked_query_id: string | null
  state: StabilityState
  score: number | null
  sample_count: number
  period_count: number
  agreement: Record<string, number>
  calculation_version: string
}

// ── Business impact evidence ladder (Phase 5) — per-currency, per-evidence-level ──
export interface ImpactSummary {
  observed_value_minor: number
  attributed_value_minor: number
  assisted_value_minor: number
  estimated_value_minor: number
  currency: string
  event_count_by_level: Record<string, number>
  window_start: string | null
  window_end: string | null
  calculation_version: string
  caveats: string[]
}

// Client-safe version (no calculation_version)
export interface ImpactSummaryPublic {
  observed_value_minor: number
  attributed_value_minor: number
  assisted_value_minor: number
  estimated_value_minor: number
  currency: string
  event_count_by_level: Record<string, number>
  window_start: string | null
  window_end: string | null
  caveats: string[]
}

// ── Benchmarks (Phase 6) ─────────────────────────────────────────────────
// Mirrors app/schemas/benchmark_comparison.py. The admin shape carries the
// cohort key and exact counts; BenchmarkComparisonPublic (the share-link
// shape) deliberately does not, and is a separate interface rather than an
// extension so a field added to the admin shape cannot reach a client surface
// by inheritance.

export interface BenchmarkComparison {
  metric_key: string
  metric_label: string
  client_value: number | null
  percentile_band: string | null
  cohort_label: string
  cohort_key?: string | null
  eligible_member_count?: number | null
  contributing_member_count?: number | null
  p25: number | null
  p50: number | null
  p75: number | null
  period_start: string
  period_end: string
  member_count_band: string | null
  calculation_version: string | null
  suppressed: boolean
  suppression_reason?: string | null
  suppression_message: string | null
  caveat: string
}

export interface BenchmarkComparisonPublic {
  metric_key: string
  metric_label: string
  client_value: number | null
  percentile_band: string | null
  cohort_label: string
  p25: number | null
  p50: number | null
  p75: number | null
  period_start: string
  period_end: string
  member_count_band: string | null
  calculation_version: string | null
  suppressed: boolean
  suppression_message: string | null
  caveat: string
}

// ── Global dashboard ─────────────────────────────────────────────────────────

export type DashboardEventTier = "attention" | "notable" | "routine"

export interface DashboardFeedItem {
  id: string
  client_id: string
  client_name: string
  event_type: string
  note: string
  created_at: string
  tier: DashboardEventTier
  category: string | null
  link_path: string
  actor_name: string | null
}

export interface DashboardFeedResponse {
  items: DashboardFeedItem[]
  total: number
  has_more: boolean
}

export interface DashboardMover {
  client_id: string
  client_name: string
  delta: number
  latest_score: number
}

export interface DashboardSummary {
  attention: {
    scans_failed: number
    platforms_unavailable: number
    scans_blocked_budget: number
    hallucinations_flagged: number
    alerts_sent: number
    share_of_source_changes: number
  }
  portfolio: {
    average_score: number | null
    average_delta: number | null
    clients_scored: number
    biggest_gainer: DashboardMover | null
    biggest_decliner: DashboardMover | null
  }
  cost: {
    total_cost_usd: number
    top_service: { service: string; cost_usd: number } | null
    unattributed_cost_usd: number
    selected_client_cost_usd: number | null
  }
}

/** Filter contract shared by the page URL, api.ts, and the server action. */
export interface DashboardFilters {
  days?: number
  startDate?: string // ISO date; must travel with endDate
  endDate?: string
  clientId?: string
  category?: string
  eventType?: string
  attentionOnly?: boolean
}

// --- Client view: measurement methodology ------------------------------------
// Published so a client can check how the score is built. Weights are served
// from backend constants, never duplicated here.

export interface ClientViewMethodologyDimension {
  key: string
  label: string
  weight_percent: number
  /** "measured" = automatic (scan or a verified check of the client's own site);
   *  "reviewed" = researched from public evidence and signed off by a person. */
  basis: "measured" | "reviewed"
  description: string
  evidence_label: string | null
  /** The points checklist for a reviewed dimension (empty otherwise). */
  criteria: { label: string; max_points: number; basis: string }[]
}

export interface ClientViewMethodology {
  score_label: string
  score_version: string
  dimensions: ClientViewMethodologyDimension[]
  measured_weight_percent: number
  reviewed_weight_percent: number
  platforms: string[]
  // Surfaces checked and shown for reference, not yet part of the score
  reported_platforms?: string[]
  reported_platforms_note?: string | null
  limitations: string[]
  version_policy: string
}

// ── Team (admin accounts) ────────────────────────────────────────────────────
export type TeamRole = "owner" | "staff"
export type TeamMemberStatus = "active" | "invited" | "deactivated"

export interface TeamMember {
  id: string
  email: string
  name: string
  role: TeamRole
  workspace_id: string
  is_active: boolean
  status: TeamMemberStatus
  last_login_at: string | null
  invite_expires_at: string | null
  created_at: string
}

export interface TeamLinkIssued {
  user: TeamMember
  // One-time setup link, shown to the owner so it can be shared by hand if
  // the email didn't go out.
  link: string
  emailed: boolean
}

// ── Lead-source attribution ──────────────────────────────────────────────
// Mirrors app/schemas/attribution.py. Admin-only: AI-matched signals reach
// the client view only as "attributed" rows on the evidence ladder.
export type AttributionChannel = "whatsapp_click" | "heard_about_us"
export type AnswerEventType = "lead" | "booking" | "call" | "purchase" | "form_submit"

export interface AttributionChannelSummary {
  total: number
  ai_attributed: number
  by_platform: Record<string, number>
}

export interface AttributionSignal {
  id: string
  channel: AttributionChannel
  occurred_at: string
  ai_platform: string | null
  match_reason: "referrer" | "utm" | "self_reported" | null
  source: "tracked_link" | "webhook" | "manual"
  raw_value: string | null
}

export interface AttributionOverview {
  whatsapp_number: string | null
  whatsapp_message: string | null
  tracking_enabled: boolean
  tracked_link_url: string
  website_snippet: string
  webhook_url: string
  webhook_secret_set: boolean
  webhook_secret_created_at: string | null
  window_days: number
  whatsapp_clicks: AttributionChannelSummary
  heard_about_us: AttributionChannelSummary
  recent: AttributionSignal[]
}

export interface AttributionSettingInput {
  whatsapp_number: string | null
  whatsapp_message: string | null
  tracking_enabled: boolean
}

export interface ManualAnswerInput {
  answer: string
  event_type: AnswerEventType
  value_minor: number
}

export interface WebhookSecretIssued {
  webhook_secret: string
  webhook_secret_created_at: string
}


// ── Placement engine (admin-only) ────────────────────────────────────────────

export type PlacementStatus = "open" | "pursuing" | "placed" | "verified" | "stale" | "dismissed"
export type PlacementCategory =
  | "listicle" | "directory" | "news" | "review" | "social" | "marketplace" | "reference" | "other"

export interface PlacementTarget {
  id: string
  url: string
  domain: string
  title: string | null
  category: PlacementCategory
  status: PlacementStatus
  answers_count: number
  platforms: Platform[]
  query_categories: string[]
  competitors: string[]
  other_businesses_listed: number | null
  client_present: boolean
  priority_score: number
  priority_reasons: string[]
  authority_asset_id: string | null
  outcome_action_id: string | null
  last_seen_at: string | null
  analyzed_at: string | null
}

export interface PlacementPageAnalysis {
  fetch_status: "ok" | "blocked" | "error"
  title?: string | null
  is_listicle?: boolean
  entries_count?: number
  entries?: string[]
  competitors_listed?: { competitor_id: string; name: string; position: number | null }[]
  other_businesses_listed?: number | null
  author?: string | null
  site_name?: string | null
  published?: string | null
  modified?: string | null
  contact?: { emails: string[]; contact_pages: string[]; submission_links: string[] }
}

export interface PlacementEmailDraft {
  id: string
  kind: "email"
  created_at: string
  ask: "add_to_list" | "story_pitch" | "inclusion"
  to: string[]
  subject: string
  body: string
  grounding_issues: string[]
  needs_edit: boolean
  edited: boolean
}

export interface PlacementChecklistDraft {
  id: string
  kind: "checklist"
  created_at: string
  fields: { label: string; value: string }[]
  gaps: string[]
  submit_at: string[]
  edited: boolean
}

export type PlacementDraft = PlacementEmailDraft | PlacementChecklistDraft

export interface PlacementTargetDetail extends PlacementTarget {
  page_analysis: PlacementPageAnalysis | null
  outreach_drafts: PlacementDraft[]
  proof_question: { query_text: string; platform: Platform } | null
}
