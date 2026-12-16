from app.core.time import utcnow
"""Read-only client view API — unauthenticated, gated by a 256-bit share token.

The token in the URL is the credential. Invalid, revoked, and archived all
return a uniform 404 so responses never reveal which state applies. Every
endpoint is read-only and serializes through the client_view whitelist
schemas; raw AI responses and internal fields never reach this surface.
"""
import ipaddress
from datetime import date, datetime, timedelta
from urllib.parse import urlparse

import structlog
from fastapi import APIRouter, Depends, Header, HTTPException, Path, Query, Response
from sqlalchemy.orm import Session
from sqlalchemy import desc, or_

from app.core.constants import (
    PLAN_FEATURE_BENCHMARK,
    PLAN_FEATURE_COMPETITORS,
    PLAN_FEATURE_CONTENT_PLAN,
    PLATFORM_LABELS,
    CLIENT_VIEW_STALE_AFTER_DAYS,
    REMEDIATION_STATUS_LABELS,
    SCORED_PLATFORMS,
)
from app.core.database import get_db
from app.core.rate_limit import rate_limit
from app.models.client import Client
from app.services.plan_service import plan_allows
from app.models.competitor import Competitor
from app.models.scan import Scan
from app.models.scan_query_result import ScanQueryResult, has_answer
from app.models.geo_score import GeoScore
from app.models.report import Report
from app.models.action_recommendation import ActionRecommendation
from app.models.ai_traffic_snapshot import AiTrafficSnapshot
from app.models.toolkit_files import ToolkitFiles
from app.models.content_roadmap import ContentRoadmap
from app.models.content_analysis import ContentAnalysis
from app.models.activity_log import ActivityLog
from app.models.outcome_action import OutcomeAction
from app.models.remediation_item import RemediationItem
from app.models.business_location import BusinessLocation
from app.models.misinformation_finding import MisinformationFinding
from app.models.truth_fact import TruthFact, TruthFactVersion
from app.schemas.business_impact import ImpactSummaryPublic
from app.schemas.benchmark_comparison import BenchmarkComparisonPublic
from app.services import benchmark_comparison_service
from app.services import methodology_service
from app.services import share_link_service
from app.services.benchmark_period import default_benchmark_period
from app.schemas.client_view import (
    ClientViewBenchmark,
    ClientViewMethodology,
    ClientViewCausalTrend,
    ClientViewCommitment,
    ClientViewCompetitorTrends,
    ClientViewPlatform,
    ClientViewProfile,
    ClientViewProofCard,
    ClientViewScore,
    ClientViewTrendSeries,
    ClientViewScorePoint,
    ClientViewTrafficPoint,
    ClientViewOverview,
    ClientViewScanResult,
    ClientViewScan,
    ClientViewCompetitorQuery,
    ClientViewCompetitor,
    ClientViewCompetitors,
    ClientViewHeadlineBattle,
    ClientViewReport,
    ClientViewAction,
    ClientViewIssueGroup,
    ClientViewLocationSummary,
    ClientViewReviewedConflictSummary,
    ClientViewTruthHealth,
    ClientViewToolkit,
    ClientViewRoadmap,
    ClientViewRoadmapItem,
    ClientViewContentGaps,
    ClientViewTopic,
    ClientViewEntity,
    ClientViewSuggestedContent,
    ClientViewActivity,
    ClientViewTrafficValue,
    ClientViewProgressItem,
    ClientViewWorkLogItem,
    ClientViewActionPlanItem,
    ClientViewCompletedWorkItem,
)
from app.schemas.query_stability import QueryStabilityResponse
from app.schemas.ai_mirror import ClientViewMirror
from app.services import ai_mirror_service
from app.services import business_impact_service
from app.services import query_stability_service
from app.services.assessment_service import latest_reviewed
from app.services.client_period_summary_service import build_client_period_summary
from app.services.benchmark_service import compute_industry_benchmark
from app.services.revenue_service import estimate_pipeline, estimate_value_at_risk
from app.services.remediation_service import get_remediation_items
from app.services.competitor_intelligence_service import (
    compute_competitor_intelligence,
    compute_competitor_trends,
    competitor_takeaway,
)
from app.services.issue_detection_service import detect_client_issues
from app.services.proof_card_service import select_proof_cards, result_excerpt
from app.services.causality_service import compute_causal_trend
from app.services.ga4_traffic_service import format_breakdown
from app.services.guarantee_service import get_client_commitment
from app.services.headline_battle_service import select_headline_battle
from app.services.r2_service import presigned_pdf_url

SCORE_HISTORY_LIMIT = 12


def _platform_label(platform: str) -> str:
    return PLATFORM_LABELS.get(platform, platform.title())


def _view_platforms(platform_breakdown: dict | None) -> list[ClientViewPlatform]:
    """Whitelist the GeoScore platform breakdown for the client-facing surface."""
    if not platform_breakdown:
        return []
    platforms = []
    for platform, entry in platform_breakdown.items():
        unavailable = entry.get("status") != "ok"
        shown = entry.get("answers_shown")
        platforms.append(ClientViewPlatform(
            platform_label=_platform_label(platform),
            seen_by_ai=entry.get("detected", 0) > 0,
            visibility_frequency=None if unavailable else entry.get("visibility", 0.0),
            in_score=entry.get("scored", True),
            ai_overviews_shown=None if unavailable else shown,
            questions_checked=None if unavailable or shown is None else entry.get("queries"),
        ))
    return platforms


# Dimensions the Reputation page renders (its REPUTATION_DIMENSIONS set in
# frontend/src/app/view/[token]/reputation/page.tsx). ai_visibility lives on
# Visibility and content_quality on the Action Plan, so neither counts as a
# reason to show the Reputation tab.
_REPUTATION_ISSUE_DIMENSIONS = frozenset(
    {"brand_authority", "technical_foundations", "structured_data"}
)


# Client-facing label for each remediation kind (never the internal item_type).
_REMEDIATION_TYPE_LABELS: dict[str, str] = {
    "hallucination": "Inaccurate AI answer",
    "content_gap": "Competitor winning",
}

_ACTION_STATUS_LABELS: dict[str, str] = {
    "detected": "Detected",
    "recommended": "Recommended",
    "approved_internal": "Approved",
    "in_progress": "In progress",
    "waiting_client": "Waiting for approval",
    "ready_to_publish": "Ready to publish",
    "published": "Published",
    "waiting_verification": "Checking results",
    "verified": "Verified",
    "no_change": "No verified change",
}

# Delivery items clients only see once won (verified): placement outreach is
# in-flight work with third parties (placement engine, decision 3).
_HIDDEN_UNTIL_VERIFIED_KINDS = ("placement",)

_PUBLIC_ACTION_PLAN_STATUSES = {
    "approved_internal",
    "in_progress",
    "waiting_client",
    "ready_to_publish",
    "published",
    "waiting_verification",
}


def _client_proof_cards(client: Client, db: Session) -> list[ClientViewProofCard]:
    """Verbatim win/loss proof cards from the latest completed scan's
    client-owned results. Always [] for a prospect.

    Shared by the /overview `proof_cards` field and the period summary
    builder (client_period_summary_service.build_client_period_summary) so
    the two can never quote a different scan or a different card set on a
    tie — computed once per request, not re-derived (Task 4 review, I4).
    """
    if client.is_prospect:
        return []
    latest_scan = (
        db.query(Scan)
        .filter(Scan.client_id == client.id, Scan.status == "completed")
        .order_by(desc(Scan.completed_at), desc(Scan.id))
        .first()
    )
    if not latest_scan:
        return []
    scan_results = (
        db.query(ScanQueryResult)
        .filter(
            ScanQueryResult.scan_id == latest_scan.id,
            ScanQueryResult.competitor_id.is_(None),
            ScanQueryResult.hallucination_flagged.is_(False),
            ScanQueryResult.is_control.is_(False),
        )
        .all()
    )
    competitor_names = [
        c.name
        for c in db.query(Competitor).filter(Competitor.client_id == client.id).all()
    ]
    return [
        ClientViewProofCard(
            kind=pc.kind,
            platform_label=_platform_label(pc.platform),
            category=pc.category,
            excerpt=pc.excerpt,
        )
        for pc in select_proof_cards(scan_results, client.name, competitor_names)
    ]


def _accepted_bullets(db: Session, client_id, dimension: str) -> list[str]:
    """Evidence bullets of the latest assessment an admin accepted or adjusted.

    [] when the dimension has never been reviewed. A newer, unreviewed
    suggestion does not hide them. raw_narrative is never returned.
    """
    row = latest_reviewed(client_id, dimension, db)
    return row.shown_bullets if row is not None else []


def _safe_public_url(value: str | None) -> str | None:
    if not value:
        return None
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc or not parsed.hostname:
        return None
    hostname = parsed.hostname.lower()
    if hostname == "localhost" or hostname.endswith(".local"):
        return None
    try:
        address = ipaddress.ip_address(hostname)
    except ValueError:
        return value
    if address.is_private or address.is_loopback or address.is_link_local:
        return None
    return value


def _month_label(value: date | datetime | None) -> str | None:
    if value is None:
        return None
    return value.strftime("%B %Y")


_WEEKDAY_SHORT_NAMES = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_WEEKDAY_KEYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
_REVIEWED_TRUTH_CONFLICT_SUMMARY = (
    "A reviewed AI answer conflicts with verified business information."
)


def _hours_summary(hours_json: dict | None) -> str | None:
    """Render validated opening hours into a compact client-safe sentence.

    Stored JSON is never passed through directly.  If legacy data is malformed,
    omit the summary rather than surfacing arbitrary internal JSON.
    """
    if not isinstance(hours_json, dict) or set(hours_json) != set(_WEEKDAY_KEYS):
        return None

    daily: list[str] = []
    for key in _WEEKDAY_KEYS:
        periods = hours_json.get(key)
        if not isinstance(periods, list):
            return None
        rendered_periods: list[str] = []
        for period in periods:
            if not isinstance(period, dict):
                return None
            opening, closing = period.get("open"), period.get("close")
            if not isinstance(opening, str) or not isinstance(closing, str):
                return None
            rendered_periods.append(f"{opening}–{closing}")
        daily.append(", ".join(rendered_periods) if rendered_periods else "Closed")

    groups: list[tuple[int, int, str]] = []
    start = 0
    for index in range(1, len(daily) + 1):
        if index == len(daily) or daily[index] != daily[start]:
            groups.append((start, index - 1, daily[start]))
            start = index
    return "; ".join(
        f"{_WEEKDAY_SHORT_NAMES[start]}: {value}"
        if start == end
        else f"{_WEEKDAY_SHORT_NAMES[start]}–{_WEEKDAY_SHORT_NAMES[end]}: {value}"
        for start, end, value in groups
    )


def _service_categories(value_json: object) -> list[str]:
    """Accept only the intended, display-safe category values from a fact."""
    if not isinstance(value_json, dict):
        return []
    value = value_json.get("value")
    values = value if isinstance(value, list) else [value]
    return [item.strip() for item in values if isinstance(item, str) and item.strip()]


def _verification_claim(action: OutcomeAction) -> str | None:
    result = action.verification_result if isinstance(action.verification_result, dict) else {}
    claim = result.get("claim")
    return claim if isinstance(claim, str) and claim.strip() else None


logger = structlog.get_logger()


def require_share_client(
    token: str = Path(...),
    db: Session = Depends(get_db),
) -> Client:
    # Length is validated here (not via Path min/max) so an out-of-range token
    # returns the same uniform 404 as a non-matching one — a 422 would reveal
    # that the token was the "wrong length" vs "valid length, no match".
    if not 20 <= len(token) <= 64:
        raise HTTPException(status_code=404, detail="Not found")
    client = db.query(Client).filter(Client.share_token == token).first()
    if (
        not client
        or client.archived_at is not None
        or share_link_service.share_link_is_expired(client)
    ):
        raise HTTPException(status_code=404, detail="Not found")
    return client


def require_non_prospect_share_client(
    client: Client = Depends(require_share_client),
) -> Client:
    """Prospects get a deliberately limited view (overview + scan only).
    Every other surface returns the uniform 404 so the link reveals no more."""
    if client.is_prospect:
        raise HTTPException(status_code=404, detail="Not found")
    return client


def _require_plan_feature(feature: str):
    """Share-link dependency for a surface the client's plan may switch off
    (core.constants.PLAN_FEATURES). Not on the plan returns the same uniform
    404 as a prospect, so the link reveals nothing about what it is missing."""

    def dependency(client: Client = Depends(require_non_prospect_share_client)) -> Client:
        if not plan_allows(client, feature):
            raise HTTPException(status_code=404, detail="Not found")
        return client

    return dependency


require_competitors_share_client = _require_plan_feature(PLAN_FEATURE_COMPETITORS)
require_benchmark_share_client = _require_plan_feature(PLAN_FEATURE_BENCHMARK)
require_content_plan_share_client = _require_plan_feature(PLAN_FEATURE_CONTENT_PLAN)


def _view_headers(response: Response) -> None:
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Robots-Tag"] = "noindex, nofollow"
    response.headers["Referrer-Policy"] = "no-referrer"


# Per-IP budget across the whole view surface. A normal page load hits several
# endpoints, so 120/min/IP leaves ample room for real use while throttling abuse
# of a leaked link. Fails open if Redis is down (see rate_limit).
_view_rate_limit = rate_limit("client_view", max_requests=120, window_seconds=60)

# The delivery timeline grows for the life of the account and this endpoint is
# reachable with only a share token, so the response has to be bounded. Newest
# first, so the cap drops the oldest history rather than recent work.
_MAX_PUBLIC_WORK_LOG_ROWS = 200

router = APIRouter(
    prefix="/view/{token}",
    tags=["client-view"],
    dependencies=[Depends(_view_headers), Depends(_view_rate_limit)],
)


@router.post("/visit", status_code=204)
def record_visit(
    client: Client = Depends(require_share_client),
    db: Session = Depends(get_db),
    x_seenby_admin_preview: str | None = Header(default=None),
):
    """Called by the view shell on each page render so the admin can see when
    the client last opened their link. Admin previews send the preview header
    and are not counted. Best-effort: a failure never breaks the client view."""
    if x_seenby_admin_preview:
        return Response(status_code=204)
    try:
        share_link_service.record_share_view(client, db)
    except Exception:  # noqa: BLE001 — tracking must never break the view
        db.rollback()
        logger.warning("share_view_record_failed", client_id=str(client.id))
    return Response(status_code=204)


@router.get("/overview", response_model=ClientViewOverview)
def get_overview(
    client: Client = Depends(require_share_client),
    db: Session = Depends(get_db),
):
    history = (
        db.query(GeoScore)
        .filter(GeoScore.client_id == client.id)
        .order_by(desc(GeoScore.computed_at), desc(GeoScore.id))
        .limit(SCORE_HISTORY_LIMIT)
        .all()
    )
    latest = history[0] if history else None

    traffic = (
        db.query(AiTrafficSnapshot)
        .filter(AiTrafficSnapshot.client_id == client.id)
        .order_by(AiTrafficSnapshot.period)
        .all()
    )

    benchmark = (
        compute_industry_benchmark(client, db)
        if plan_allows(client, PLAN_FEATURE_BENCHMARK)
        else None
    )

    latest_report = (
        db.query(Report)
        .filter(Report.client_id == client.id, Report.change_narrative.isnot(None))
        .order_by(desc(Report.generated_at))
        .first()
    )

    # Cheap existence checks so the client view can hide deliverable tabs that
    # have no content yet (a brand-new client never sees an empty tab).
    has_toolkit = (
        db.query(ToolkitFiles.id).filter(ToolkitFiles.client_id == client.id).first() is not None
    )
    has_activity = (
        db.query(ActivityLog.id)
        .filter(
            ActivityLog.client_id == client.id,
            ActivityLog.event_type.in_(list(_CLIENT_ACTIVITY_LABELS.keys())),
        )
        .first()
        is not None
    )
    has_roadmap = (
        db.query(ContentRoadmap.id)
        .filter(ContentRoadmap.client_id == client.id, ContentRoadmap.status == "completed")
        .first()
        is not None
    )
    has_gaps = (
        db.query(ContentAnalysis.id)
        .filter(ContentAnalysis.client_id == client.id, ContentAnalysis.status == "completed")
        .first()
        is not None
    )
    has_action_plan = (
        db.query(OutcomeAction.id)
        .filter(
            OutcomeAction.client_id == client.id,
            OutcomeAction.status.in_(_PUBLIC_ACTION_PLAN_STATUSES),
            OutcomeAction.source_kind.notin_(_HIDDEN_UNTIL_VERIFIED_KINDS),
        )
        .first()
        is not None
    )

    # Latest-month AI-referral pipeline value (the one money number). traffic is
    # ordered period-ascending, so the last element is the most recent month.
    traffic_value = None
    if traffic:
        latest_traffic = traffic[-1]
        est = estimate_pipeline(latest_traffic.ai_visitors, client)
        # f from the latest score's AI visibility (fraction). latest may be None
        # when no score exists yet — then at-risk is None too.
        vis_f = (latest.ai_citability / 100.0) if latest else None
        at_risk = estimate_value_at_risk(latest_traffic.ai_visitors, vis_f, client)
        traffic_value = ClientViewTrafficValue(
            period=latest_traffic.period,
            ai_visitors=latest_traffic.ai_visitors,
            est_leads=est.est_leads if est else None,
            est_pipeline_rm=est.est_pipeline_rm if est else None,
            est_won_rm=est.est_won_rm if est else None,
            at_risk_leads=at_risk.missed_leads if at_risk else None,
            at_risk_pipeline_rm=at_risk.missed_pipeline_rm if at_risk else None,
            at_risk_won_rm=at_risk.missed_won_rm if at_risk else None,
            breakdown_label=format_breakdown(latest_traffic.breakdown),
        )

    # Freshness — driven by the client's review cadence (a reminder; nothing
    # auto-scans). Stale only flips once the score is older than the threshold.
    last_checked_at = latest.computed_at if latest else None
    next_check_due = None
    is_stale = False
    if last_checked_at:
        next_check_due = (last_checked_at + timedelta(days=client.scan_cadence_days)).date()
        is_stale = (utcnow() - last_checked_at).days >= CLIENT_VIEW_STALE_AFTER_DAYS

    # Same allowlist as /progress below — an item type the client can't see on
    # the Progress tab must not light up the overview either (spec 8 §4).
    has_progress = (
        db.query(RemediationItem.id)
        .filter(
            RemediationItem.client_id == client.id,
            RemediationItem.item_type.in_(_REMEDIATION_TYPE_LABELS.keys()),
        )
        .first()
        is not None
    )

    # Does the Reputation tab have an actual finding to show? Mirrors exactly
    # what that page renders as a finding — reviewed accuracy items, reviewed
    # factual conflicts, and the three reputation dimensions' issue groups.
    # Business locations are deliberately excluded: a client's own verified
    # address and hours are theirs already, so a tab containing only that is
    # an empty tab wearing a label.
    has_reputation = False
    if not client.is_prospect:
        has_accuracy_items = (
            db.query(RemediationItem.id)
            .filter(
                RemediationItem.client_id == client.id,
                RemediationItem.item_type == "hallucination",
            )
            .first()
            is not None
        )
        has_reviewed_conflicts = (
            db.query(MisinformationFinding.id)
            .filter(
                MisinformationFinding.client_id == client.id,
                MisinformationFinding.truth_fact_id.isnot(None),
                MisinformationFinding.status.in_(
                    ("confirmed", "corrected", "verified_fixed")
                ),
            )
            .first()
            is not None
        )
        # Same source of truth as /issues, so the flag and the page can never
        # disagree about whether there is anything to read.
        has_reputation_issues = any(
            group["dimension"] in _REPUTATION_ISSUE_DIMENSIONS
            for group in detect_client_issues(client, db)
        )
        has_reputation = (
            has_accuracy_items or has_reviewed_conflicts or has_reputation_issues
        )

    from app.services import work_log_service
    _since_date = (utcnow() - timedelta(days=30)).date()
    improvements_last_30d = work_log_service.published_count_since(client.id, db, _since_date)
    has_work_log = work_log_service.has_published(client.id, db)
    has_verified_work = (
        db.query(OutcomeAction.id)
        .filter(OutcomeAction.client_id == client.id, OutcomeAction.status == "verified")
        .first()
        is not None
    )

    # Proof of work: how many tracked issues we've corrected this calendar month.
    month_start = utcnow().replace(
        day=1, hour=0, minute=0, second=0, microsecond=0
    )
    fixed_this_month = (
        db.query(RemediationItem)
        .filter(
            RemediationItem.client_id == client.id,
            RemediationItem.status == "corrected",
            RemediationItem.resolved_at >= month_start,
            RemediationItem.item_type.in_(_REMEDIATION_TYPE_LABELS.keys()),
        )
        .count()
    )

    # Verbatim proof cards (non-prospects only) — built from the latest completed
    # scan's client-owned results. Compute-on-read; response_text stays server-side.
    # Shared with build_client_period_summary below (see _client_proof_cards).
    proof_cards = _client_proof_cards(client, db)

    # Visibility commitment — collapsed client-safe state, or hidden.
    commitment = None
    if not client.is_prospect:
        cc = get_client_commitment(client.id, db)
        if cc is not None:
            commitment = ClientViewCommitment(
                metric_label=cc.metric_label,
                baseline=cc.baseline,
                target=cc.target,
                current=cc.current,
                deadline=cc.deadline,
                state=cc.state,
            )

    # Causal proof chart — only meaningful once two scans carry benchmark data.
    causal_trend = None
    if not client.is_prospect:
        trend = compute_causal_trend(client.id, db)
        control_points = [p for p in trend.points if p.control_frequency is not None]
        if len(control_points) >= 2:
            causal_trend = ClientViewCausalTrend(
                dates=[p.completed_at for p in trend.points],
                optimized=[p.optimized_frequency for p in trend.points],
                left_alone=[p.control_frequency for p in trend.points],
            )

    return ClientViewOverview(
        profile=ClientViewProfile(
            name=client.name,
            website=client.website,
            industry=client.industry,
            logo_url=client.logo_url,
            is_prospect=client.is_prospect,
        ),
        latest_score=ClientViewScore(
            overall_score=latest.overall_score,
            ai_visibility=latest.ai_citability,
            brand_authority=latest.brand_authority,
            content_quality=latest.content_quality,
            technical_foundations=latest.technical_foundations,
            structured_data=latest.structured_data,
            computed_at=latest.computed_at,
            brand_authority_evidence=_accepted_bullets(db, client.id, "brand_authority"),
            content_quality_evidence=_accepted_bullets(db, client.id, "content_quality"),
        ) if latest else None,
        platforms=_view_platforms(latest.platform_breakdown) if latest else [],
        benchmark=ClientViewBenchmark(
            industry=benchmark.industry,
            peer_count=benchmark.peer_count,
            industry_average=benchmark.industry_average,
            top_percent=benchmark.top_percent,
        ) if benchmark else None,
        score_history=[
            ClientViewScorePoint(overall_score=s.overall_score, computed_at=s.computed_at)
            for s in reversed(history)  # oldest → newest for charting
        ],
        traffic=[
            ClientViewTrafficPoint(
                period=t.period, ai_visitors=t.ai_visitors, source=t.source
            )
            for t in traffic
        ],
        change_narrative=latest_report.change_narrative if latest_report else None,
        # period_end (the month the report was generated for) matches the PDF's
        # own period label, which is derived from the same end-of-window date —
        # keeps the client view and the PDF showing the same month (#23).
        change_narrative_period=(
            latest_report.period_end.strftime("%B %Y") if latest_report else None
        ),
        has_our_work=has_toolkit or has_activity,
        has_content_plan=(
            (has_roadmap or has_gaps or has_action_plan)
            and plan_allows(client, PLAN_FEATURE_CONTENT_PLAN)
        ),
        show_competitors=(
            not client.is_prospect and plan_allows(client, PLAN_FEATURE_COMPETITORS)
        ),
        traffic_value=traffic_value,
        has_progress=has_progress,
        has_reputation=has_reputation,
        has_work_log=has_work_log or has_verified_work,
        improvements_last_30d=improvements_last_30d,
        fixed_this_month=fixed_this_month,
        proof_cards=proof_cards,
        last_checked_at=last_checked_at,
        next_check_due=next_check_due,
        is_stale=is_stale,
        causal_trend=causal_trend,
        commitment=commitment,
        period_summary=build_client_period_summary(client, db, history, proof_cards),
    )


@router.get("/truth-health", response_model=ClientViewTruthHealth)
def get_truth_health(
    client: Client = Depends(require_non_prospect_share_client),
    db: Session = Depends(get_db),
):
    """Approved business facts and human-reviewed factual conflicts only.

    This is intentionally built from dedicated public schemas, not the Truth
    Vault admin response.  In particular, no fact or version identifiers,
    drafts, audit data, sources, reviewer data, raw AI quotes, severity, or
    internal conflict reasoning can cross this route boundary.
    """
    locations = (
        db.query(BusinessLocation)
        .filter(BusinessLocation.client_id == client.id, BusinessLocation.active.is_(True))
        .order_by(BusinessLocation.is_primary.desc(), BusinessLocation.name, BusinessLocation.id)
        .all()
    )
    location_ids = [location.id for location in locations]
    effective_at = utcnow()
    approved_rows = (
        db.query(TruthFact, TruthFactVersion)
        .join(TruthFactVersion, TruthFactVersion.truth_fact_id == TruthFact.id)
        .filter(
            TruthFact.client_id == client.id,
            TruthFactVersion.status == "approved",
            TruthFactVersion.effective_from <= effective_at,
            or_(
                TruthFactVersion.effective_to.is_(None),
                TruthFactVersion.effective_to >= effective_at,
            ),
            or_(
                TruthFact.location_id.is_(None),
                TruthFact.location_id.in_(location_ids) if location_ids else False,
            ),
        )
        .order_by(TruthFact.location_id, TruthFact.fact_type, TruthFact.fact_key)
        .all()
    )

    brand_categories: list[str] = []
    location_categories: dict[object, list[str]] = {}
    freshness_values: list[datetime] = []
    for fact, version in approved_rows:
        if version.approved_at is not None:
            freshness_values.append(version.approved_at)
        elif version.effective_from is not None:
            freshness_values.append(version.effective_from)
        if fact.fact_key != "service_categories":
            continue
        categories = _service_categories(version.value_json)
        if fact.location_id is None:
            brand_categories.extend(categories)
        else:
            location_categories.setdefault(fact.location_id, []).extend(categories)

    def categories_for(location_id) -> list[str]:
        # Preserve the owner-entered order while dropping duplicates across
        # brand and location scopes. This has no fallback to draft values.
        return list(dict.fromkeys([*brand_categories, *location_categories.get(location_id, [])]))

    reviewed_rows = (
        db.query(MisinformationFinding.status)
        .filter(
            MisinformationFinding.client_id == client.id,
            MisinformationFinding.truth_fact_id.isnot(None),
            MisinformationFinding.status.in_(("confirmed", "corrected", "verified_fixed")),
        )
        .all()
    )
    open_issues = [
        ClientViewReviewedConflictSummary(
            summary=_REVIEWED_TRUTH_CONFLICT_SUMMARY,
            status_label="Open",
        )
        for (status,) in reviewed_rows
        if status == "confirmed"
    ]
    resolved_issues = [
        ClientViewReviewedConflictSummary(
            summary=_REVIEWED_TRUTH_CONFLICT_SUMMARY,
            status_label="Resolved",
        )
        for (status,) in reviewed_rows
        if status == "verified_fixed"
    ]

    return ClientViewTruthHealth(
        locations=[
            ClientViewLocationSummary(
                name=location.name,
                city=location.city,
                hours_summary=_hours_summary(location.hours_json),
                service_categories=categories_for(location.id),
            )
            for location in locations
        ],
        fact_freshness=max(freshness_values, default=None),
        reviewed_open_issue_count=len(open_issues),
        corrected_count=sum(status == "corrected" for (status,) in reviewed_rows),
        open_issues=open_issues,
        resolved_issues=resolved_issues,
    )


@router.get("/progress", response_model=list[ClientViewProgressItem])
def get_progress(
    client: Client = Depends(require_non_prospect_share_client),
    db: Session = Depends(get_db),
):
    """The remediation loop, client-safe: tracked hallucinations and competitor-won
    queries with their Flagged -> In progress -> Corrected status. Proof of the
    work behind the retainer."""
    # Allowlist by type, not "everything stored": misinformation items are
    # spawned by the compliance workflow, whose only client surface is the
    # monthly PDF until Premium gating exists (spec 8 §4). A new item_type must
    # be added to _REMEDIATION_TYPE_LABELS deliberately before clients see it.
    items = [
        i for i in get_remediation_items(client.id, db, include_corrected=True)
        if i.item_type in _REMEDIATION_TYPE_LABELS
    ]
    return [
        ClientViewProgressItem(
            item_type=i.item_type,
            type_label=_REMEDIATION_TYPE_LABELS[i.item_type],
            platform_label=_platform_label(i.platform) if i.platform else None,
            label=i.label,
            detail=i.detail,
            status=i.status,
            status_label=REMEDIATION_STATUS_LABELS.get(i.status, i.status.title()),
        )
        for i in items
    ]


@router.get("/work-log", response_model=list[ClientViewWorkLogItem])
def get_work_log(
    client: Client = Depends(require_non_prospect_share_client),
    db: Session = Depends(get_db),
):
    """Published work-log entries — the client-safe delivery timeline.

    Status is filtered in the service query, so a `suggested` or `dismissed`
    row can never reach a client even if the schema changed (spec §3.5).

    Bounded: this is an unauthenticated share-link endpoint, and the timeline
    grows for the life of the account. Newest first, so the cap only ever drops
    the oldest history.
    """
    from app.core.constants import WORK_LOG_CATEGORY_LABELS
    from app.services import work_log_service
    return [
        ClientViewWorkLogItem(
            description=e.description,
            category=e.category,
            category_label=WORK_LOG_CATEGORY_LABELS.get(e.category, e.category.title()),
            entry_date=e.entry_date,
        )
        for e in work_log_service.published_entries(
            client.id, db, limit=_MAX_PUBLIC_WORK_LOG_ROWS
        )
    ]


@router.get("/action-plan", response_model=list[ClientViewActionPlanItem])
def get_action_plan(
    client: Client = Depends(require_content_plan_share_client),
    db: Session = Depends(get_db),
):
    actions = (
        db.query(OutcomeAction)
        .filter(
            OutcomeAction.client_id == client.id,
            OutcomeAction.status.in_(_PUBLIC_ACTION_PLAN_STATUSES),
            OutcomeAction.source_kind.notin_(_HIDDEN_UNTIL_VERIFIED_KINDS),
        )
        .order_by(OutcomeAction.due_date.is_(None), OutcomeAction.due_date, desc(OutcomeAction.created_at))
        .all()
    )
    return [
        ClientViewActionPlanItem(
            title=action.title,
            status_label=_ACTION_STATUS_LABELS.get(
                action.status, action.status.replace("_", " ").title()
            ),
            due_month=_month_label(action.due_date),
            client_safe_summary=action.client_safe_summary,
            destination_url=_safe_public_url(action.destination_url),
        )
        for action in actions
    ]


@router.get("/completed-work", response_model=list[ClientViewCompletedWorkItem])
def get_completed_work(
    client: Client = Depends(require_non_prospect_share_client),
    db: Session = Depends(get_db),
):
    actions = (
        db.query(OutcomeAction)
        .filter(OutcomeAction.client_id == client.id, OutcomeAction.status == "verified")
        .order_by(desc(OutcomeAction.verified_at), desc(OutcomeAction.updated_at))
        .all()
    )
    return [
        ClientViewCompletedWorkItem(
            title=action.title,
            status_label=_ACTION_STATUS_LABELS.get(action.status, "Verified"),
            due_month=_month_label(action.due_date),
            completed_month=_month_label(action.verified_at),
            client_safe_summary=action.client_safe_summary,
            destination_url=_safe_public_url(action.destination_url),
            verification_claim=_verification_claim(action),
        )
        for action in actions
    ]


@router.get("/scan", response_model=ClientViewScan)
def get_scan(
    client: Client = Depends(require_share_client),
    db: Session = Depends(get_db),
):
    latest_scan = (
        db.query(Scan)
        .filter(Scan.client_id == client.id, Scan.status == "completed")
        .order_by(desc(Scan.completed_at), desc(Scan.id))
        .first()
    )
    if not latest_scan:
        return ClientViewScan(completed_at=None, results=[])

    # Client's own queries only; flagged answers are known-bad and never shown.
    # Control (benchmark) rows stay off this list — the causal chart is their
    # only client-facing surface.
    results = (
        db.query(ScanQueryResult)
        .filter(
            ScanQueryResult.scan_id == latest_scan.id,
            ScanQueryResult.competitor_id.is_(None),
            ScanQueryResult.hallucination_flagged.is_(False),
            ScanQueryResult.is_control.is_(False),
        )
        .order_by(ScanQueryResult.category, ScanQueryResult.created_at)
        .all()
    )
    competitor_names = (
        [c.name for c in db.query(Competitor).filter(Competitor.client_id == client.id).all()]
        if not client.is_prospect
        else []
    )
    view_results = []
    for r in results:
        kind, excerpt = (
            result_excerpt(r, client.name, competitor_names)
            if not client.is_prospect
            else (None, None)
        )
        view_results.append(
            ClientViewScanResult(
                platform_label=_platform_label(r.platform),
                category=r.category,
                query_text=r.query_text,
                seen_by_ai=r.brand_detected,
                ai_search_ranking=r.recommendation_position,
                excerpt=excerpt,
                excerpt_kind=kind,
                ai_answer_shown=has_answer(r),
                in_score=r.platform in SCORED_PLATFORMS,
            )
        )
    return ClientViewScan(completed_at=latest_scan.completed_at, results=view_results)


@router.get("/competitors", response_model=ClientViewCompetitors)
def get_competitors(
    client: Client = Depends(require_competitors_share_client),
    db: Session = Depends(get_db),
):
    intel = compute_competitor_intelligence(client.id, db)
    battle = select_headline_battle(client.id, db)
    headline_battle = (
        ClientViewHeadlineBattle(
            rival_name=battle.rival_name,
            query_text=battle.query_text,
            platform_label=battle.platform_label,
            move_title=battle.move_title,
            move_angle=battle.move_angle,
        )
        if battle else None
    )
    return ClientViewCompetitors(
        your_visibility_frequency=intel.client_ai_citability,
        your_platform_visibility={
            _platform_label(p): v for p, v in intel.client_platform_visibility.items()
        },
        competitors=[
            ClientViewCompetitor(
                name=c.name,
                website=c.website,
                visibility_frequency=c.ai_citability,
                is_winning=c.is_winning,
                platform_visibility={
                    _platform_label(p): v for p, v in c.platform_visibility.items()
                },
                winning_platform_labels=[_platform_label(p) for p in c.winning_platforms],
                takeaway=competitor_takeaway(c),
                queries=[
                    ClientViewCompetitorQuery(
                        platform_label=_platform_label(q.platform),
                        category=q.category,
                        query_text=q.query_text,
                        seen_by_ai=q.brand_detected,
                    )
                    for q in c.queries
                ],
            )
            for c in intel.competitors
        ],
        last_scan_at=intel.last_scan_at,
        headline_battle=headline_battle,
    )


@router.get("/competitors/trends", response_model=ClientViewCompetitorTrends)
def get_competitor_trends(
    client: Client = Depends(require_competitors_share_client),
    db: Session = Depends(get_db),
):
    trends = compute_competitor_trends(client.id, db)
    return ClientViewCompetitorTrends(
        checked_at=[s.completed_at for s in trends.scans],
        series=[
            ClientViewTrendSeries(name=client.name, is_you=True, points=trends.client.points),
            *[
                ClientViewTrendSeries(name=c.name, is_you=False, points=c.points)
                for c in trends.competitors
            ],
        ],
    )


@router.get("/mirror", response_model=ClientViewMirror)
def get_ai_mirror(
    client: Client = Depends(require_non_prospect_share_client),
    db: Session = Depends(get_db),
):
    """Day-one AI Mirror: verbatim excerpts of what each AI said about the
    client and their top competitor, plus same-denominator buyer-question
    counts. Never the raw answer; flagged answers are left out."""
    return ai_mirror_service.to_client_view(
        ai_mirror_service.build_ai_mirror(client, db)
    )


@router.get("/reports", response_model=list[ClientViewReport])
def get_reports(
    client: Client = Depends(require_non_prospect_share_client),
    db: Session = Depends(get_db),
):
    # Only reports that have actually been delivered to the client.
    reports = (
        db.query(Report)
        .filter(Report.client_id == client.id, Report.sent_at.isnot(None))
        .order_by(desc(Report.period_end))
        .all()
    )
    return [
        ClientViewReport(
            id=r.id,
            period_start=r.period_start,
            period_end=r.period_end,
            overall_score=r.overall_score,
            generated_at=r.generated_at,
            # Serve a short-lived signed URL, not the permanent public link, so a
            # forwarded report URL stops working within the hour.
            download_url=presigned_pdf_url(r.r2_key),
        )
        for r in reports
    ]


@router.get("/issues", response_model=list[ClientViewIssueGroup])
def get_issues(
    client: Client = Depends(require_non_prospect_share_client),
    db: Session = Depends(get_db),
):
    return detect_client_issues(client, db)


@router.get("/actions", response_model=list[ClientViewAction])
def get_actions(
    client: Client = Depends(require_non_prospect_share_client),
    db: Session = Depends(get_db),
):
    actions = (
        db.query(ActionRecommendation)
        .filter(
            ActionRecommendation.client_id == client.id,
            ActionRecommendation.status == "open",
        )
        .order_by(desc(ActionRecommendation.estimated_impact))
        .all()
    )
    return [
        ClientViewAction(
            action_text=a.action_text,
            dimension=a.dimension,
            priority=a.priority,
            generated_at=a.generated_at,
        )
        for a in actions
    ]


# Whitelist of activity events the client should see, mapped to a stable UI
# `kind` (icon) and a friendly headline. Events not listed here (alerts,
# hallucination flags, traffic syncs, share-link churn, scan failures, internal
# pre-review report builds) never reach this surface.
_CLIENT_ACTIVITY_LABELS: dict[str, tuple[str, str]] = {
    "scan_completed": ("scan", "AI visibility scan completed"),
    "toolkit_generated": ("toolkit", "AI Readiness files prepared"),
    "toolkit_verified": ("verified", "Site changes verified live"),
    "content_analyzed": ("content", "Content gap analysis completed"),
    "roadmap_generated": ("roadmap", "90-day content plan created"),
    "report_sent": ("report", "Monthly report delivered"),
}

ACTIVITY_LIMIT = 30


@router.get("/toolkit", response_model=ClientViewToolkit | None)
def get_toolkit(
    client: Client = Depends(require_non_prospect_share_client),
    db: Session = Depends(get_db),
):
    files = (
        db.query(ToolkitFiles)
        .filter(ToolkitFiles.client_id == client.id)
        .order_by(desc(ToolkitFiles.generated_at))
        .first()
    )
    if not files:
        return None
    return ClientViewToolkit(
        llms_txt=files.llms_txt,
        schema_json=files.schema_json,
        robots_txt=files.robots_txt,
        llms_verified=files.llms_verified,
        schema_verified=files.schema_verified,
        robots_verified=files.robots_verified,
        verified_at=files.verified_at,
        generated_at=files.generated_at,
    )


@router.get("/roadmap", response_model=ClientViewRoadmap | None)
def get_roadmap(
    client: Client = Depends(require_content_plan_share_client),
    db: Session = Depends(get_db),
):
    roadmap = (
        db.query(ContentRoadmap)
        .filter(
            ContentRoadmap.client_id == client.id,
            ContentRoadmap.status == "completed",
        )
        .order_by(desc(ContentRoadmap.generated_at))
        .first()
    )
    if not roadmap:
        return None
    items = [
        ClientViewRoadmapItem(
            week=item.get("week", item.get("month", 1)),
            theme=item.get("theme", ""),
            priority=item.get("priority", "medium"),
            content_type=item.get("content_type", ""),
            suggested_title=item.get("suggested_title", ""),
            rationale=item.get("rationale", ""),
            target_queries=item.get("target_queries", []) or [],
            competitors_winning=item.get("competitors_winning", []) or [],
            article_content=item.get("article_content"),
        )
        for item in (roadmap.roadmap_json or [])
    ]
    return ClientViewRoadmap(
        items=items,
        source_query_count=roadmap.source_query_count,
        generated_at=roadmap.generated_at,
    )


@router.get("/content-gaps", response_model=ClientViewContentGaps | None)
def get_content_gaps(
    client: Client = Depends(require_content_plan_share_client),
    db: Session = Depends(get_db),
):
    analysis = (
        db.query(ContentAnalysis)
        .filter(
            ContentAnalysis.client_id == client.id,
            ContentAnalysis.status == "completed",
        )
        .order_by(desc(ContentAnalysis.analyzed_at))
        .first()
    )
    if not analysis:
        return None
    return ClientViewContentGaps(
        topics=[
            ClientViewTopic(topic=t.get("topic", ""), status=t.get("status", "missing"))
            for t in (analysis.topics_json or [])
        ],
        entities=[
            ClientViewEntity(entity=e.get("entity", ""), covered=bool(e.get("covered")))
            for e in (analysis.entities_json or [])
        ],
        suggested_content=[
            ClientViewSuggestedContent(
                topic=s.get("topic", ""),
                title=s.get("title", ""),
                rationale=s.get("rationale", ""),
            )
            for s in (analysis.suggested_content_json or [])
        ],
        quality_recommendation=analysis.content_quality_recommendation,
        analyzed_at=analysis.analyzed_at,
    )


@router.get("/activity", response_model=list[ClientViewActivity])
def get_activity(
    client: Client = Depends(require_non_prospect_share_client),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(ActivityLog)
        .filter(
            ActivityLog.client_id == client.id,
            ActivityLog.event_type.in_(list(_CLIENT_ACTIVITY_LABELS.keys())),
        )
        .order_by(desc(ActivityLog.created_at))
        .limit(ACTIVITY_LIMIT)
        .all()
    )
    out = []
    for r in rows:
        kind, label = _CLIENT_ACTIVITY_LABELS[r.event_type]
        out.append(
            ClientViewActivity(
                kind=kind,
                label=label,
                note=r.note,
                created_at=r.created_at,
            )
        )
    return out


@router.get("/business-impact", response_model=list[ImpactSummaryPublic])
def get_business_impact(
    client: Client = Depends(require_non_prospect_share_client),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    db: Session = Depends(get_db),
):
    """Client-safe evidence ladder: one `ImpactSummaryPublic` per currency.

    Non-prospect only, same as `/truth-health` and `/progress` — a prospect
    link shows overview + scan only. Built from `ImpactSummaryPublic`, which
    omits admin-only fields (external identifiers, raw metadata, calculation
    method) by construction rather than by filtering `ImpactSummary` here.
    """
    summaries = business_impact_service.get_impact_summary(
        client.id, db, date_from=date_from, date_to=date_to
    )
    return [ImpactSummaryPublic.from_summary(summary) for summary in summaries]


@router.get("/benchmarks", response_model=list[BenchmarkComparisonPublic])
def get_benchmarks(
    client: Client = Depends(require_benchmark_share_client),
    period_start: date | None = Query(default=None),
    period_end: date | None = Query(default=None),
    db: Session = Depends(get_db),
):
    """Client-safe cohort comparison: one entry per benchmark metric.

    Rate limiting comes from the router-level `_view_rate_limit` that covers
    every share-link route; this endpoint adds none of its own.

    Non-prospect only, same as `/business-impact` and `/progress`. Built from
    `BenchmarkComparisonPublic`, which omits the cohort key and exact member
    counts by construction rather than by filtering the admin shape here — an
    exact count that moves month to month says precisely when one organization
    joined or left the cohort.

    Suppressed entries carry a plain-language message and no numbers, so
    "not enough comparable data yet" can never be read as "you are doing
    badly".
    """
    start, end = default_benchmark_period(period_start, period_end)
    comparisons = benchmark_comparison_service.get_client_comparisons(db, client, start, end)
    return [BenchmarkComparisonPublic.from_comparison(item) for item in comparisons]


@router.get("/query-stability", response_model=list[QueryStabilityResponse])
def get_query_stability(
    client: Client = Depends(require_non_prospect_share_client),
    db: Session = Depends(get_db),
):
    """Per-query answer stability for the client's tracked query portfolio.

    Non-prospect only — same gate as ``/business-impact`` and ``/truth-health``.
    Stability data carries no raw AI responses, confidence scores or char offsets
    (the ``score`` is a 0.0-1.0 agreement ratio), so ``QueryStabilityResponse``
    is used directly (no public-only projection needed).
    """
    return query_stability_service.calculate_portfolio_stability(client.id, db)


@router.get("/methodology", response_model=ClientViewMethodology)
def get_methodology(
    client: Client = Depends(require_share_client),
):
    """How the score is built, published for the client to check.

    Available to prospects as well: the overview already shows them a score, and
    a score without its method is exactly what this endpoint exists to stop.

    Content is derived from ``app.core.constants`` in methodology_service, so a
    weight change cannot leave a stale published methodology behind.
    """
    return methodology_service.build_methodology(client.enabled_platforms)
