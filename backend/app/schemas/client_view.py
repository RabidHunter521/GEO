"""Schemas for the read-only client view (/api/v1/view/{token}).

Every model here is a strict whitelist — never reuse admin schemas. Wire
field names carry the client-facing vocabulary (seen_by_ai, ai_search_ranking,
visibility_frequency) so forbidden terms can't leak into the client UI.
Structurally excluded: response_text, hallucination_flagged, contact_email,
raw_narrative and admin free-text, score_drop_threshold, estimated_impact,
internal ids. Sanitized, accepted evidence bullets are deliberately surfaced
via brand_authority_evidence and content_quality_evidence on ClientViewScore.
"""
# response_text and raw_narrative are structurally excluded from all schemas in this module.
import uuid
from datetime import date, datetime
from pydantic import BaseModel


class ClientViewProfile(BaseModel):
    name: str
    website: str
    industry: str
    logo_url: str | None = None
    # Prospects get a deliberately simplified view (overview + scan only).
    is_prospect: bool = False


class ClientViewScore(BaseModel):
    overall_score: float
    ai_visibility: float  # ai_citability on the wire as client-safe name
    brand_authority: float
    content_quality: float
    technical_foundations: float
    structured_data: float
    computed_at: datetime
    # Sanitized evidence bullets from accepted/adjusted DimensionAssessment rows.
    # raw_narrative is NEVER included — these are the admin-reviewed bullet points only.
    brand_authority_evidence: list[str] = []
    content_quality_evidence: list[str] = []


class ClientViewProofCard(BaseModel):
    """One verbatim AI answer reduced to a single client-safe sentence. The
    excerpt is competitor-redacted and never contains raw response_text."""
    kind: str            # "win" | "loss"
    platform_label: str
    category: str
    excerpt: str


class ClientViewScorePoint(BaseModel):
    overall_score: float
    computed_at: datetime


class ClientViewTrafficPoint(BaseModel):
    period: date
    ai_visitors: int
    # How this month's number was produced: "manual" (typed by the SeenBy team
    # from the client's own analytics) or "ga4" (synced from their property).
    # The chart presents these as measurement, so it has to be able to say
    # which months were hand-entered rather than implying all were measured.
    source: str = "manual"


class ClientViewPlatform(BaseModel):
    """One AI platform's visibility status. visibility_frequency is None when
    the platform was unavailable during the latest scan."""
    platform_label: str
    seen_by_ai: bool
    visibility_frequency: float | None
    # False for surfaces shown for reference but not yet part of the score
    # (Google AI Overviews / AI Mode).
    in_score: bool = True
    # Google AI Overviews only: how many of the questions checked showed an
    # AI Overview at all. None for surfaces that always answer.
    ai_overviews_shown: int | None = None
    questions_checked: int | None = None


class ClientViewBenchmark(BaseModel):
    """Anonymous industry standing — never includes rank or peer identities."""
    industry: str
    peer_count: int
    industry_average: float
    top_percent: int


class ClientViewTrafficValue(BaseModel):
    """The single revenue number for the CEO, from the latest month's AI-referral
    visitors. RM fields are None unless the admin has set a deal value."""
    period: date
    ai_visitors: int
    est_leads: int | None = None
    est_pipeline_rm: int | None = None
    est_won_rm: int | None = None
    at_risk_leads: int | None = None
    at_risk_pipeline_rm: int | None = None
    at_risk_won_rm: int | None = None
    # Formatted per-platform split ("ChatGPT 140 · Perplexity 60") for GA4-synced
    # months; None for manual months. Pre-formatted server-side — whitelisted.
    breakdown_label: str | None = None


class ClientViewProgressItem(BaseModel):
    """One tracked remediation item, client-safe: the question, the platform, the
    competitors winning it, and where it is in the Flagged -> In progress ->
    Corrected loop. Raw AI responses are never included."""
    item_type: str          # hallucination | content_gap
    type_label: str         # friendly: "Inaccurate AI answer" | "Competitor winning"
    platform_label: str | None = None
    label: str              # the question asked
    detail: str | None = None  # competitors seen, for content gaps
    status: str             # flagged | in_progress | corrected
    status_label: str       # "Flagged" | "In progress" | "Corrected"


class ClientViewWorkLogItem(BaseModel):
    """One published work-log entry, client-safe. Whitelisted fields only —
    never source, status, ids, or internal notes (CLAUDE.md §8-9)."""
    description: str
    category: str
    category_label: str
    entry_date: date


class ClientViewActionPlanItem(BaseModel):
    """Client-safe delivery action summary."""
    title: str
    status_label: str
    due_month: str | None = None
    client_safe_summary: str | None = None
    destination_url: str | None = None


class ClientViewCompletedWorkItem(BaseModel):
    """Client-safe verified action proof."""
    title: str
    status_label: str
    due_month: str | None = None
    completed_month: str | None = None
    client_safe_summary: str | None = None
    destination_url: str | None = None
    verification_claim: str | None = None


class ClientViewCommitment(BaseModel):
    """Whitelisted commitment block. state is COLLAPSED for clients:
    "achieved" | "in_progress" | "missed" — internal pace states
    (at_risk/deadline_passed) and admin_note never leave the server."""
    metric_label: str
    baseline: int
    target: int
    current: float | None = None
    deadline: date
    state: str


class ClientViewCausalTrend(BaseModel):
    """Whitelisted causal-proof series: 'queries we optimized' vs 'queries we
    left alone'. Dates + two frequency arrays only — nothing internal."""
    dates: list[datetime]
    optimized: list[float | None]
    left_alone: list[float | None]


class ClientViewPeriodSummary(BaseModel):
    """A deterministic, plain-English summary of the reporting period.

    Every sentence STRUCTURE here is assembled server-side by
    client_period_summary_service.build_client_period_summary — no LLM call
    happens in that module. Each list is capped at 3 items. Sourced only
    from rows that are already independently client-safe elsewhere on this
    surface: GeoScore, published WorkLogEntry rows, client-safe
    RemediationItem rows (never "misinformation"), open ActionRecommendation
    rows, and redacted proof-card excerpts. Never response_text, never an
    internal event key.

    Caveats, not a guarantee this schema can make: `wins` (via
    `_work_log_wins`) interpolates WorkLogEntry.description verbatim, which
    can be admin-typed free text when source="manual" — already client-visible
    verbatim on the Progress tab via the same published_entries() call, so
    this is not new exposure. `next_actions` interpolates
    ActionRecommendation.action_text verbatim, and that field IS free text —
    Claude-generated and auto-published with no admin review
    (app/services/action_center_service.py). That is pre-existing behavior
    already surfaced by /actions on this same route; unchanged here.
    """
    headline: str
    wins: list[str] = []
    risks: list[str] = []
    work_underway: list[str] = []
    next_actions: list[str] = []


class ClientViewOverview(BaseModel):
    profile: ClientViewProfile
    latest_score: ClientViewScore | None
    platforms: list[ClientViewPlatform] = []
    benchmark: ClientViewBenchmark | None = None
    score_history: list[ClientViewScorePoint]
    traffic: list[ClientViewTrafficPoint]
    # Latest-month AI-referral pipeline value (the one money number).
    traffic_value: ClientViewTrafficValue | None = None
    # "What changed this month" narrative from the latest delivered report
    change_narrative: str | None = None
    change_narrative_period: str | None = None
    # Whether deliverable tabs have any content yet — drives tab visibility.
    has_our_work: bool = False
    has_content_plan: bool = False
    # False when the client's plan doesn't include competitor monitoring (or
    # for prospects): the view hides its links and /competitors 404s.
    show_competitors: bool = True
    # Whether the remediation loop has any tracked items (drives the progress card).
    has_progress: bool = False
    # Whether the Reputation tab has an actual FINDING to show — a reviewed
    # accuracy issue, a reviewed factual conflict, or a brand-authority /
    # technical / structured-data issue. Deliberately NOT satisfied by having
    # business locations on file: a client's own verified address and opening
    # hours read back to them is table stakes, not a finding, and a tab that
    # only ever contains that reads as an empty tab.
    has_reputation: bool = False
    # Whether any work-log entry has been PUBLISHED (drives the Progress tab).
    # Distinct from has_progress, which is the remediation loop.
    has_work_log: bool = False
    # Count of published work-log entries in the last 30 days.
    improvements_last_30d: int = 0
    # Count of remediation items corrected within the current calendar month —
    # the "items we fixed this month" proof-of-work stat on the overview hero.
    fixed_this_month: int = 0
    # Verbatim AI-answer proof cards — best wins + best loss from the latest
    # completed scan. Populated for non-prospects only; always [] for prospects.
    # response_text is structurally excluded: only the finished excerpt travels.
    proof_cards: list[ClientViewProofCard] = []
    # Freshness: when the score was last computed, and the next check-in date
    # derived from the client's review cadence. is_stale flags an aged score so
    # the UI shows "next check due ~<date>" instead of a bare old date.
    last_checked_at: datetime | None = None
    next_check_due: date | None = None
    is_stale: bool = False
    # Causal proof chart — present only once >=2 scans carry benchmark
    # ("left alone") data; None hides the section entirely.
    causal_trend: ClientViewCausalTrend | None = None
    # Visibility commitment (guarantee), collapsed per the client-state rule;
    # None hides the card (no guarantee, void, or unresolved deadline_passed).
    commitment: ClientViewCommitment | None = None
    # Deterministic plain-English period summary — rendered right after the
    # hero, above the detailed proof/score/remediation sections (Task 4).
    period_summary: ClientViewPeriodSummary


class ClientViewScanResult(BaseModel):
    platform_label: str = "Gemini"
    category: str
    query_text: str
    seen_by_ai: bool
    ai_search_ranking: int | None
    excerpt: str | None = None
    excerpt_kind: str | None = None  # "win" | "loss" | None
    # False only when Google showed no AI Overview for this search: the row
    # still reads Not seen by AI, but the page says why instead of quoting.
    ai_answer_shown: bool = True
    # False for surfaces not yet part of the score, so "seen in X of Y"
    # headlines count the same questions the score does.
    in_score: bool = True


class ClientViewScan(BaseModel):
    completed_at: datetime | None
    results: list[ClientViewScanResult]


class ClientViewCompetitorQuery(BaseModel):
    platform_label: str = "Gemini"
    category: str
    query_text: str
    seen_by_ai: bool


class ClientViewCompetitor(BaseModel):
    name: str
    website: str | None
    visibility_frequency: float
    is_winning: bool
    # Keyed by platform label; winning_platform_labels = where this competitor beats the client
    platform_visibility: dict[str, float] = {}
    winning_platform_labels: list[str] = []
    # One-line "so what" — where this competitor is seen by AI relative to you.
    # Derived deterministically from the scan breakdown (no raw AI responses).
    takeaway: str | None = None
    queries: list[ClientViewCompetitorQuery]


class ClientViewHeadlineBattle(BaseModel):
    rival_name: str
    query_text: str
    platform_label: str
    move_title: str | None = None
    move_angle: str | None = None


class ClientViewCompetitors(BaseModel):
    your_visibility_frequency: float | None
    your_platform_visibility: dict[str, float] = {}
    competitors: list[ClientViewCompetitor]
    last_scan_at: str | None
    headline_battle: ClientViewHeadlineBattle | None = None


class ClientViewReport(BaseModel):
    id: uuid.UUID
    period_start: datetime
    period_end: datetime
    overall_score: float
    generated_at: datetime
    download_url: str


class ClientViewAction(BaseModel):
    action_text: str
    dimension: str
    priority: str
    generated_at: datetime


class ClientViewIssueGroup(BaseModel):
    dimension: str
    dimension_label: str
    issues: list[str]
    # DIMENSION_EVIDENCE_LABEL for dimensions a person actually reviewed, None
    # for measured ones. Sent from the server so the view renders the badge from
    # data rather than asserting human review for a hardcoded dimension name.
    evidence_label: str | None = None


class ClientViewLocationSummary(BaseModel):
    """Public location data deliberately limited to client-safe business details."""

    name: str
    city: str | None = None
    hours_summary: str | None = None
    service_categories: list[str] = []


class ClientViewReviewedConflictSummary(BaseModel):
    """A reviewed truth conflict without its AI quote, evidence, or reviewer data."""

    summary: str
    status_label: str


class ClientViewTruthHealth(BaseModel):
    """Strict-whitelist health summary for approved business truth only."""

    locations: list[ClientViewLocationSummary] = []
    fact_freshness: datetime | None = None
    reviewed_open_issue_count: int
    corrected_count: int
    open_issues: list[ClientViewReviewedConflictSummary] = []
    resolved_issues: list[ClientViewReviewedConflictSummary] = []


class ClientViewTrendSeries(BaseModel):
    name: str
    is_you: bool
    points: list[float | None]  # visibility frequency per checked date


class ClientViewCompetitorTrends(BaseModel):
    """Dates only — scan ids and internal ids never reach this surface."""
    checked_at: list[datetime]  # oldest → newest
    series: list[ClientViewTrendSeries]


# --- Deliverables surfaced read-only on the client view ----------------------
# Each is a strict whitelist of an admin-side artifact. Internal fields
# (entity_coverage_score, content_metrics, raw verification timing details,
# non-whitelisted activity events) are structurally excluded.


class ClientViewToolkit(BaseModel):
    """AI Readiness files prepared for the client, with live-verification status.
    The file bodies are publishable assets — safe to show with copy/download."""
    llms_txt: str
    schema_json: str
    robots_txt: str
    llms_verified: bool
    schema_verified: bool
    robots_verified: bool
    verified_at: datetime | None = None
    generated_at: datetime


class ClientViewRoadmapItem(BaseModel):
    week: int
    theme: str
    priority: str
    content_type: str
    suggested_title: str
    rationale: str
    target_queries: list[str] = []
    competitors_winning: list[str] = []
    # Full article draft, shown read-only when the SeenBy team has generated it.
    article_content: str | None = None


class ClientViewRoadmap(BaseModel):
    items: list[ClientViewRoadmapItem]
    source_query_count: int
    generated_at: datetime


class ClientViewTopic(BaseModel):
    topic: str
    status: str  # strong | weak | missing


class ClientViewEntity(BaseModel):
    entity: str
    covered: bool


class ClientViewSuggestedContent(BaseModel):
    topic: str
    title: str
    rationale: str


class ClientViewContentGaps(BaseModel):
    topics: list[ClientViewTopic]
    entities: list[ClientViewEntity]
    suggested_content: list[ClientViewSuggestedContent]
    quality_recommendation: str | None = None
    analyzed_at: datetime


class ClientViewActivity(BaseModel):
    """One client-meaningful activity event. `kind` is a stable key for the UI
    icon; `label` is the friendly headline; `note` is the persisted detail."""
    kind: str
    label: str
    note: str
    created_at: datetime


class ClientViewMethodologyCriterion(BaseModel):
    """One item of a reviewed dimension's points checklist."""
    label: str
    max_points: int
    basis: str


class ClientViewMethodologyDimension(BaseModel):
    """One scored dimension, with how it is produced stated plainly."""
    key: str
    label: str
    weight_percent: int
    basis: str  # "measured" | "reviewed"
    description: str
    evidence_label: str | None = None
    criteria: list[ClientViewMethodologyCriterion] = []


class ClientViewMethodology(BaseModel):
    """How the score is built. Published so a client can check the method
    rather than take the number on trust."""
    score_label: str
    score_version: str
    dimensions: list[ClientViewMethodologyDimension]
    measured_weight_percent: int
    reviewed_weight_percent: int
    platforms: list[str]
    # Surfaces checked and shown for reference, not yet part of the score.
    reported_platforms: list[str] = []
    reported_platforms_note: str | None = None
    limitations: list[str]
    version_policy: str
