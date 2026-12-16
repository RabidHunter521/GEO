# backend/app/core/constants.py
from typing import Final

# v1.6.0: Brand Authority and Content Quality are scored on a fixed points
# checklist (ASSESSMENT_RUBRICS) instead of one free number. Measured criteria
# come from data SeenBy holds; one judged criterion per dimension comes from a
# web-search review. An admin still accepts every score. Weights unchanged.
SCORE_VERSION: Final = "v1.6.0"
SCORE_DISPLAY_LABEL: Final = "Growth Readiness"

# Shown wherever a score delta spans a formula change (see
# scoring_service.scores_comparable). Across that boundary part of the delta is a
# measurement artifact, so nothing may narrate it as a market movement. This line
# reports the method change, makes no claim about the client's real position, and
# never implies a decline.
SCORE_VERSION_CHANGED_NOTE: Final = (
    "We improved how {label} is measured this period, so this score is not "
    "directly comparable to the previous one. The change is to our measurement "
    "method, not to your standing with AI platforms."
)

# Same idea for a change in WHICH AI platforms were scored (one unavailable for a
# scan, or switched on/off): AI Citability averages the platforms that answered,
# so a different set moves the number without anything changing in the market.
PLATFORM_MIX_CHANGED_NOTE: Final = (
    "This period's {label} was measured on a different set of AI platforms than "
    "the previous one, so the two are not directly comparable. The difference "
    "comes from what was measured, not from a change in your standing."
)

SCORE_WEIGHTS: Final = {
    "ai_citability":         0.40,
    "brand_authority":       0.20,
    "content_quality":       0.20,
    "technical_foundations": 0.10,
    "structured_data":       0.10,
}

# Manual GEO dimensions that support Claude-assisted, admin-reviewed scoring.
DIMENSION_BRAND_AUTHORITY: Final = "brand_authority"
DIMENSION_CONTENT_QUALITY: Final = "content_quality"
ASSESSABLE_DIMENSIONS: Final = (DIMENSION_BRAND_AUTHORITY, DIMENSION_CONTENT_QUALITY)
ASSESSMENT_STATUSES: Final = ("suggested", "accepted", "adjusted")
# Client-facing label replacing "Assessed by SeenBy team" — leads with verifiability.
DIMENSION_EVIDENCE_LABEL: Final = "Based on public evidence · Reviewed by SeenBy"
# A reviewed score older than this is flagged "Review due" in the admin inbox:
# a client's standing moves, and a months-old review is no longer evidence.
ASSESSMENT_REVIEW_DAYS: Final = 90
# A change to the suggested score or evidence needs a reason at least this long.
ASSESSMENT_MIN_REASON_CHARS: Final = 10
# Evidence an admin may publish for one dimension.
ASSESSMENT_MAX_BULLETS: Final = 6

# The points checklist behind Brand Authority and Content Quality (v1.6.0).
# Each dimension's criteria sum to 100. basis: "measured" = computed from data
# SeenBy collects (scans, audits, crawls, verified listings); "recorded" = a
# figure staff entered from a public source (review counts); "judged" = a
# web-search review against fixed bands. The admin accepts every total, and any
# change to a criterion's points needs a reason. Read by assessment_rubric
# (scoring) and methodology_service (what clients are told), never retyped.
ASSESSMENT_RUBRICS: Final = {
    "brand_authority": (
        {"key": "directory_presence", "max": 25, "basis": "measured",
         "label": "Key directory and social listings live and verified"},
        {"key": "ai_source_presence", "max": 25, "basis": "measured",
         "label": "Sites AI answers draw on that name the business"},
        {"key": "brand_recognition", "max": 15, "basis": "measured",
         "label": "AI recognises the business when asked about it by name"},
        {"key": "reviews", "max": 15, "basis": "recorded",
         "label": "Review volume and rating"},
        {"key": "third_party_coverage", "max": 20, "basis": "judged",
         "label": "Press, industry and independent coverage"},
    ),
    "content_quality": (
        {"key": "page_readability", "max": 40, "basis": "measured",
         "label": "Key pages are easy for AI to read and reuse"},
        {"key": "topic_coverage", "max": 20, "basis": "measured",
         "label": "Covers the topics buyers ask about"},
        {"key": "content_depth", "max": 20, "basis": "measured",
         "label": "FAQs, articles and depth of content"},
        {"key": "expertise", "max": 20, "basis": "judged",
         "label": "Expertise and trust signals (named experts, credentials, original information)"},
    ),
}
# Listings scored by directory_presence for a client with no industry pack
# (a packed client uses its pack's priority_asset_keys).
DEFAULT_CORE_AUTHORITY_ASSETS: Final = ("gbp", "facebook", "linkedin", "instagram")

SCORE_BANDS: Final = {
    "excellent":  (80, 100),
    "good":       (65, 79),
    "fair":       (50, 64),
    "developing": (35, 49),
    "low":        (0,  34),
}

# Score color is a 3-band traffic light keyed off the raw score, independent of
# the named bands above: 0-29 red, 30-69 yellow, 70-100 green.
# See scoring_service.get_score_color. (SCORE_COLORS retained for reference.)
SCORE_COLOR_THRESHOLDS: Final = {"green": 70, "yellow": 30, "red": 0}

SCORE_COLORS: Final = {
    "excellent":  "green",
    "good":       "green",
    "fair":       "yellow",
    "developing": "yellow",
    "low":        "red",
}

# Static query templates per category. {brand}, {competitor}, {industry}, {location}, {city} are filled at runtime.
# 5 per category × 4 categories = up to 20 client queries per platform per scan
# (comparison is capped by the number of competitors, max 5).
# recommendation + local intentionally mix discovery queries ("best X") with
# buyer-journey queries ("how do I choose X", "how much does X cost") to capture
# AI answers across the full consideration funnel, not just top-of-funnel discovery.
QUERY_TEMPLATES: Final = {
    "brand": [
        "Tell me about {brand}",
        "What is {brand} known for?",
        "Is {brand} a good choice?",
        "What services does {brand} offer?",
        "What do people say about {brand}?",
    ],
    "comparison": [
        "{brand} vs {competitor}",
        "Compare {brand} and {competitor}",
        "Is {brand} or {competitor} better?",
        "{brand} vs {competitor}: which should I choose?",
        "How does {brand} compare to {competitor}?",
    ],
    "recommendation": [
        "Best {industry} in {location}",
        "Most trusted {industry} in {location}",
        "How do I choose a {industry} in {location}?",
        "What should I look for in a {industry} in {location}?",
        "How much does a {industry} cost in {location}?",
    ],
    "local": [
        "Best {industry} near me in {city}",
        "Top-rated {industry} in {city}",
        "Affordable {industry} in {city}",
        "How do I find a reliable {industry} in {city}?",
        "Signs I need a {industry} in {city}",
    ],
}

# Competitor query templates (4 per competitor, 1 per category)
COMPETITOR_QUERY_TEMPLATES: Final = {
    "brand":          "Tell me about {competitor}",
    "comparison":     "{competitor} vs {brand}",
    "recommendation": "Best {industry} company in {location}",
    "local":          "Top {industry} in {city}",
}

RAW_RESPONSE_RETENTION_DAYS: Final = 90
# Hard-delete a client's data this long after it was archived (churned).
# CLAUDE.md §8: "Client data archived 6 months after churn, then auto-deleted."
CHURN_DELETE_DAYS: Final = 180
MAX_COMPETITORS: Final = 5
# Other names a client or competitor may appear under in AI answers
# (brand_aliases). Small on purpose: every alias widens what counts as Seen.
MAX_BRAND_ALIASES: Final = 5
# Admin-written questions asked on every scan alongside the generated ones
# (clients.custom_questions), for businesses no pack fits well. Each one costs
# a call per enabled platform per scan, hence the small cap.
MAX_CUSTOM_QUESTIONS: Final = 10
CUSTOM_QUESTION_MIN_LENGTH: Final = 8
CUSTOM_QUESTION_MAX_LENGTH: Final = 300
BRAND_ALIAS_MIN_LENGTH: Final = 2
BRAND_ALIAS_MAX_LENGTH: Final = 100
# Benchmark queries deliberately left unoptimized (causal proof) — per client.
MAX_CONTROL_QUERIES: Final = 5

# Hosts whose URLs are opaque redirects to the real source page. Gemini's
# grounding chunks link through vertexaisearch; the real domain arrives
# separately (SourceCitation.domain_hint) and the redirect is resolved during
# provenance enrichment.
GROUNDING_REDIRECT_HOSTS: Final = ("vertexaisearch.cloud.google.com",)
# Version of how scan sources are captured. v1 = Perplexity only (before
# 2026-10-02); v2 = every enabled platform. Share-of-Source snapshots record it
# so a coverage change is never read as a change in the client's standing.
SOURCE_CAPTURE_VERSION: Final = "v2"
# Hard cap on third-party source pages fetched (for brand matching) per scan.
# Raised from 60 when capture widened to all platforms; the most-cited pages
# are fetched first and the rest are marked "skipped".
MAX_SOURCE_FETCHES_PER_SCAN: Final = 150

# Referrer domains classified as AI-sourced traffic (GA4 sync). Keys are
# matched against sessionSource/pageReferrer hosts (subdomain-tolerant).
# Extending this dict is the only change needed to track a new AI referrer.
# Env var holding the GA4 service-account JSON used by every GA4 sync. Read
# at call time, never copied into the database or logs.
GA4_SERVICE_ACCOUNT_ENV: Final = "GA4_SERVICE_ACCOUNT_JSON"
AI_REFERRER_DOMAINS: Final = {
    "chatgpt.com":          "ChatGPT",
    "chat.openai.com":      "ChatGPT",
    "perplexity.ai":        "Perplexity",
    "gemini.google.com":    "Gemini",
    "bard.google.com":      "Gemini",
    "copilot.microsoft.com": "Copilot",
    "claude.ai":            "Claude",
    "you.com":              "You.com",
}
# "How did you hear about us?" answers that count as an AI assistant, matched
# as whole words/phrases (case-insensitive). Order matters: the first match
# wins, so specific products come before the generic "ai" catch-all. A bare
# "google" is deliberately NOT here — that is ordinary search, not AI.
AI_SELF_REPORT_KEYWORDS: Final = (
    ("ai overview",            "Google AI Overviews"),
    ("ai overviews",           "Google AI Overviews"),
    ("ai mode",                "Google AI Mode"),
    ("meta ai",                "Meta AI"),
    ("chatgpt",                "ChatGPT"),
    ("chat gpt",               "ChatGPT"),
    ("openai",                 "ChatGPT"),
    ("gpt",                    "ChatGPT"),
    ("perplexity",             "Perplexity"),
    ("gemini",                 "Gemini"),
    ("bard",                   "Gemini"),
    ("claude",                 "Claude"),
    ("copilot",                "Copilot"),
    ("deepseek",               "DeepSeek"),
    ("grok",                   "Grok"),
    ("ai",                     "AI assistant"),
    ("artificial intelligence", "AI assistant"),
    ("chatbot",                "AI assistant"),
)
# Repeat WhatsApp clicks from the same visitor on the same link inside this
# window count once — a customer tapping the button twice is one enquiry.
WHATSAPP_CLICK_DEDUPE_MINUTES: Final = 30
# Hosts a tracked WhatsApp redirect may send a visitor to. The tracked link
# never redirects anywhere else, so it cannot be used as an open redirect.
WHATSAPP_REDIRECT_HOSTS: Final = ("wa.me", "api.whatsapp.com", "web.whatsapp.com")
# Default review cadence — drives the "next scan due" reminder on /clients,
# and, for clients with auto_scan_enabled, when the next scheduled scan runs.
DEFAULT_SCAN_CADENCE_DAYS: Final = 30
# Scheduled scans (CLAUDE.md §5). One beat run a day queues every due client,
# spaced this far apart so their provider calls don't all land at once.
# STAGGER x (MAX_PER_RUN - 1) stays under an hour on purpose: Redis redelivers
# a countdown task still waiting after its 1-hour visibility timeout.
AUTO_SCAN_STAGGER_SECONDS: Final = 300
# Upper bound on scans one daily run queues; the rest wait for tomorrow's run
# (oldest-due first).
AUTO_SCAN_MAX_PER_RUN: Final = 12
# A client is never auto-scanned if ANY scan (manual or scheduled, any status)
# was triggered this recently — keeps a failed or just-run scan from being
# re-fired, and guarantees no sub-daily cadence even if beat double-fires.
AUTO_SCAN_MIN_GAP_HOURS: Final = 20

# Client plans (review move 17). The same names as the contract and seenby.my
# pricing: Basic and Executive. A client with no plan set sees everything, so
# existing clients are unchanged until an admin picks one.
PLAN_BASIC: Final = "basic"
PLAN_EXECUTIVE: Final = "executive"
CLIENT_PLANS: Final = (PLAN_BASIC, PLAN_EXECUTIVE)
# Client-view surfaces a plan can switch off. Enforced server-side in
# api/v1/client_view.py (the endpoint 404s and the overview hides it).
PLAN_FEATURE_COMPETITORS: Final = "competitors"  # /competitors, /competitors/trends
PLAN_FEATURE_BENCHMARK: Final = "benchmark"  # industry standing, /benchmarks
PLAN_FEATURE_CONTENT_PLAN: Final = "content_plan"  # Content Plan tab
# Mapped from seenby.my/pricing: competitor monitoring is listed only under
# Executive; content strategy is in both plans.
PLAN_FEATURES: Final = {
    PLAN_BASIC: {
        PLAN_FEATURE_COMPETITORS: False,
        PLAN_FEATURE_BENCHMARK: False,
        PLAN_FEATURE_CONTENT_PLAN: True,
    },
    PLAN_EXECUTIVE: {
        PLAN_FEATURE_COMPETITORS: True,
        PLAN_FEATURE_BENCHMARK: True,
        PLAN_FEATURE_CONTENT_PLAN: True,
    },
}

# ── Free AI visibility check (public lead magnet on seenby.my) ───────────────
# A visitor enters their business and sees whether AI names them for a few
# buyer questions, then is offered a call. CLAUDE.md §11 allows this as "a
# public, rate-limited, budget-capped free audit teaser". The hard money caps
# live in config (FREE_AUDIT_DAILY_LIMIT / FREE_AUDIT_DAILY_USD); these are the
# fixed shapes of the check itself.
FREE_AUDIT_SERVICE: Final = "free_audit"  # llm_call_logs.service for its spend
# Gemini only by default: it is the cheapest grounded platform we query. Adding
# "chatgpt" doubles the calls per check (and the cost cap should rise with it).
FREE_AUDIT_PLATFORMS: Final = ("gemini",)
# Fixed templates — visitor text only ever fills the slots, it never becomes
# the prompt. Kept to discovery questions (the brand is not named), which is
# what "is AI recommending you" actually means.
FREE_AUDIT_QUESTION_TEMPLATES: Final = (
    "Best {industry} in {location}",
    "Most trusted {industry} in {location}",
    "Top-rated {industry} in {location}",
)
# Bump when the templates above change, so cost rows show which set ran.
FREE_AUDIT_QUESTIONS_VERSION: Final = "v1"
# A repeat check for the same business inside this window returns the earlier
# result instead of spending again.
FREE_AUDIT_REUSE_DAYS: Final = 7
FREE_AUDIT_STATUS_PENDING: Final = "pending"
FREE_AUDIT_STATUS_RUNNING: Final = "running"
FREE_AUDIT_STATUS_COMPLETED: Final = "completed"
FREE_AUDIT_STATUS_FAILED: Final = "failed"
FREE_AUDIT_COUNTRY: Final = "MY"
PLATFORM_GEMINI: Final = "gemini"

SCAN_PLATFORMS: Final = [
    "chatgpt", "perplexity", "gemini", "claude", "google_aio", "google_ai_mode",
]
PLATFORM_LABELS: Final = {
    "chatgpt":        "ChatGPT",
    "perplexity":     "Perplexity",
    "gemini":         "Gemini",
    "claude":         "Claude",
    "google_aio":     "Google AI Overviews",
    "google_ai_mode": "Google AI Mode",
}
# Platforms whose visibility feeds AI Citability (CLAUDE.md §4). The Google
# surfaces are reported everywhere but not yet scored: adding them here changes
# the formula, so it needs a SCORE_VERSION bump and a §4 update.
SCORED_PLATFORMS: Final = ("chatgpt", "perplexity", "gemini", "claude")
# Question categories that measure DISCOVERY: the buyer asks for options and
# never names the brand, so being Seen there is earned. Brand and comparison
# questions put the brand name in the question and models echo it back, so a
# known brand is "seen" on nearly all of them whatever its real standing. Since
# v1.5.0, AI Citability and the overtake alert are computed on these only.
DISCOVERY_CATEGORIES: Final = ("recommendation", "local")
# Where and how the Google AI surfaces are observed (DataForSEO). Malaysia is
# location code 2458; English; mobile, which is how most Malaysians search.
GOOGLE_SERP_LOCATION_CODE: Final = 2458
GOOGLE_SERP_LANGUAGE_CODE: Final = "en"
GOOGLE_SERP_DEVICE: Final = "mobile"
# Who those settings describe, in plain words for the published methodology.
GOOGLE_SERP_AUDIENCE: Final = "a buyer in Malaysia searching in English on a phone"

# AI crawlers checked by the competitor AI-readiness feature. Matches the bot
# list toolkit_service.generate_robots_txt() already allow-lists for clients.
AI_CRAWLER_BOTS: Final = [
    "GPTBot",
    "OAI-SearchBot",
    "PerplexityBot",
    "ClaudeBot",
    "Google-Extended",
    "Amazonbot",
    "Meta-ExternalAgent",
    "Applebot-Extended",
    "DuckAssistBot",
]
# Scan.platform value for multi-platform scans (legacy rows hold a single platform name)
SCAN_PLATFORM_MULTI: Final = "multi"

# A pending/running scan older than this is treated as dead (crashed worker)
# and no longer blocks new scan triggers. A full 4-platform scan takes ~2 min.
ACTIVE_SCAN_STALE_MINUTES: Final = 15

# Win/loss analysis only uses neutral-intent categories: comparison queries name
# the competitor and brand queries name the client, which would poison the signal.
WIN_LOSS_CATEGORIES: Final = ("recommendation", "local")

# Industry benchmarking requires this many scored, non-archived clients (incl. the client)
MIN_BENCHMARK_PEERS: Final = 3

# One static tip per score band — shown when AI Citability change is < 5pts vs previous scan
DIGEST_STATIC_TIPS: Final = {
    "excellent": "Keep publishing content featuring your brand — consistent visibility cements AI recognition over time.",
    "good": "Consider adding a frequently asked questions page — AI models surface structured Q&A content readily.",
    "fair": "Claim your business on Google Business Profile and Apple Maps — AI models draw from structured directory data.",
    "developing": (
        "Check that important service pages are crawlable, accurate, and linked "
        "clearly from your website."
    ),
    "low": "Add your brand name naturally throughout your website copy — AI models recognize brands through consistent contextual mentions.",
}

ALERTS_EMAIL: Final = "contact@seenby.my"

# Remediation loop — the "Flagged -> In progress -> Corrected" status lifecycle
# the SeenBy team works through for hallucinations and competitor-won queries.
# Persisted per client so progress survives across scans (CLAUDE.md client-value
# deliverable). "corrected" is set automatically when a re-scan no longer shows
# the problem, or manually by the admin.
REMEDIATION_STATUSES: Final = ("flagged", "in_progress", "corrected")
REMEDIATION_STATUS_LABELS: Final = {
    "flagged":     "Flagged",
    "in_progress": "In progress",
    "corrected":   "Corrected",
}
# "misinformation" items are spawned by a confirmed compliance finding and are
# resolved through that finding's workflow — sync_remediation_items deliberately
# does not reconcile them (a quote can vanish from one scan without being fixed).
REMEDIATION_TYPES: Final = ("hallucination", "content_gap", "misinformation")

# Guarantee engine — commitment tracking (baseline → target by deadline).
GUARANTEE_METRICS: Final = ("ai_citability", "overall")
GUARANTEE_STATUSES: Final = ("active", "met", "missed", "void")
# Pace grace: no "at_risk" before this fraction of the period has elapsed,
# so week 1 of a 90-day guarantee is never instantly behind.
GUARANTEE_GRACE_FRACTION: Final = 0.15

# Client view freshness: a visibility score older than this many days surfaces a
# reassuring "next visibility check due ~<date>" line (driven by scan_cadence_days)
# instead of a bare stale date. Reminder framing only — nothing auto-scans (§11).
CLIENT_VIEW_STALE_AFTER_DAYS: Final = 10

# AI referral pipeline estimate defaults (admin-overridable per client). Used to
# turn raw AI-referral visitor counts into a single revenue number for the CEO.
DEFAULT_VISITOR_TO_LEAD_PCT: Final = 2
DEFAULT_LEAD_TO_CUSTOMER_PCT: Final = 20

# Value-at-risk model (rung 2). Floor visibility at 25% so a tiny score can't
# explode the gap multiplier; cap the multiplier at 3x so at-risk is never more
# than 3x captured. Both keep the estimate conservative. See revenue_service.
VALUE_AT_RISK_MIN_VISIBILITY: Final = 0.25
VALUE_AT_RISK_MAX_MULTIPLIER: Final = 3.0

# GEO Action Center — impact estimation and display caps
ACTION_IMPACT_MAX_PER_ACTION: Final = 10.0
ACTION_PRIORITY_BANDS: Final = {
    "high":   (6, 10),
    "medium": (3, 5),
    "low":    (0, 2),
}
MAX_OPEN_ACTIONS: Final = 5

# --- Admin Command Center (Phase 1) -----------------------------------------
# Evidence vocabulary (docs/methodology.md §"Evidence levels"): every headline
# number is labelled with the kind of evidence behind it, so no surface can
# imply more than the stored rows support.
EVIDENCE_OBSERVED: Final = "Observed"
EVIDENCE_REVIEWED: Final = "Reviewed"
EVIDENCE_UNAVAILABLE: Final = "Unavailable"
# Rolling window for "work completed" in the command center delivery summary.
COMMAND_CENTER_DELIVERY_WINDOW_DAYS: Final = 30

# --- Authority & Presence Tracker (Phase 4) ---------------------------------
# Asset types in display order (also the group order on the /authority page).
AUTHORITY_ASSET_TYPES: Final = (
    "directory", "review_platform", "social", "knowledge_graph", "media", "other",
)
# Lifecycle: admin drives missing → in_progress → live; the verify crawler
# attempts live → verified. A failed check never downgrades.
AUTHORITY_ASSET_STATUSES: Final = ("missing", "in_progress", "live", "verified")

# Master reference list the admin picks from per client — NOT auto-seeded
# (spec §4). suggested_industries only SORTS the picker; it never auto-selects.
# Malaysia-first starting menu; trim/extend per client freely.
AUTHORITY_ASSET_CATALOG: Final = [
    {"key": "gbp", "name": "Google Business Profile", "type": "review_platform",
     "provenance_domain": "google.com", "url_hint": "https://business.google.com/",
     "suggested_industries": []},
    {"key": "trustpilot", "name": "Trustpilot", "type": "review_platform",
     "provenance_domain": "trustpilot.com", "url_hint": "https://www.trustpilot.com/",
     "suggested_industries": []},
    {"key": "facebook_reviews", "name": "Facebook Page reviews", "type": "review_platform",
     "provenance_domain": "facebook.com", "url_hint": "https://www.facebook.com/",
     "suggested_industries": []},
    {"key": "crunchbase", "name": "Crunchbase", "type": "directory",
     "provenance_domain": "crunchbase.com", "url_hint": "https://www.crunchbase.com/",
     "suggested_industries": ["saas", "tech", "startup"]},
    {"key": "clutch", "name": "Clutch", "type": "directory",
     "provenance_domain": "clutch.co", "url_hint": "https://clutch.co/",
     "suggested_industries": ["agency", "services", "software"]},
    {"key": "yellowpages_my", "name": "Yellow Pages Malaysia", "type": "directory",
     "provenance_domain": "yellowpages.my", "url_hint": "https://www.yellowpages.my/",
     "suggested_industries": []},
    {"key": "smecorp", "name": "SME Corp Malaysia directory", "type": "directory",
     "provenance_domain": "smecorp.gov.my", "url_hint": "https://www.smecorp.gov.my/",
     "suggested_industries": ["sme", "retail", "manufacturing"]},
    {"key": "foursquare", "name": "Foursquare / Apple Maps listing", "type": "directory",
     "provenance_domain": "foursquare.com", "url_hint": "https://foursquare.com/",
     "suggested_industries": ["retail", "restaurant", "clinic"]},
    {"key": "myhealth_clinic", "name": "MyHEALTH / MMC clinic directory", "type": "directory",
     "provenance_domain": "myhealth.gov.my", "url_hint": "http://www.myhealth.gov.my/",
     "suggested_industries": ["healthcare", "clinic", "dental"]},
    {"key": "linkedin", "name": "LinkedIn company page", "type": "social",
     "provenance_domain": "linkedin.com", "url_hint": "https://www.linkedin.com/company/",
     "suggested_industries": []},
    {"key": "youtube", "name": "YouTube channel", "type": "social",
     "provenance_domain": "youtube.com", "url_hint": "https://www.youtube.com/",
     "suggested_industries": []},
    {"key": "facebook", "name": "Facebook page", "type": "social",
     "provenance_domain": "facebook.com", "url_hint": "https://www.facebook.com/",
     "suggested_industries": []},
    {"key": "instagram", "name": "Instagram profile", "type": "social",
     "provenance_domain": "instagram.com", "url_hint": "https://www.instagram.com/",
     "suggested_industries": ["retail", "restaurant", "beauty", "clinic"]},
    {"key": "wikidata", "name": "Wikidata entity", "type": "knowledge_graph",
     "provenance_domain": "wikidata.org", "url_hint": "https://www.wikidata.org/",
     "suggested_industries": []},
    {"key": "wikipedia_readiness", "name": "Wikipedia readiness (checklist only)",
     "type": "knowledge_graph", "provenance_domain": "wikipedia.org",
     "url_hint": "https://en.wikipedia.org/", "suggested_industries": []},
    {"key": "schema_sameas", "name": "sameAs links in site schema",
     "type": "knowledge_graph", "provenance_domain": None, "url_hint": None,
     "suggested_industries": []},
    {"key": "media_mention", "name": "Industry blog / news mention target",
     "type": "media", "provenance_domain": None, "url_hint": None,
     "suggested_industries": []},
]

# --- Retainer packaging: client work log (Phase 5) --------------------------
# Manual-first delivery timeline. Auto-triggers write "suggested" rows only;
# nothing is client-visible until the admin explicitly publishes it.
# --- Placement engine (docs/superpowers/plans/2026-10-02-placement-engine.md) ---
# open: found, not worked | pursuing: an Outcome Action exists | placed: the
# page now names the client | verified: the action's question now sees the
# client | stale: absent from recent scans | dismissed: admin ruled it out.
PLACEMENT_STATUSES: Final = ("open", "pursuing", "placed", "verified", "stale", "dismissed")
PLACEMENT_CATEGORIES: Final = (
    "listicle", "directory", "news", "review", "social", "marketplace", "reference", "other",
)
# A target absent from this many consecutive scans becomes stale (kept, and
# reopened if it reappears).
PLACEMENT_STALE_AFTER_SCANS: Final = 3
# How reachable each kind of page is for an agency (multiplies the score):
# a directory is usually a form; a review site is worked via the review
# programme; a reference page is hard to influence.
PLACEMENT_CATEGORY_WEIGHTS: Final = {
    "directory": 1.0, "listicle": 0.9, "news": 0.8, "other": 0.7,
    "marketplace": 0.5, "review": 0.4, "social": 0.4, "reference": 0.3,
}
# Answers in the latest scan at which the reach factor saturates.
# Distinct AI platforms at which a page's breadth signal is full. Fixed rather
# than the platform count, so adding a platform never re-ranks every target.
PLACEMENT_BREADTH_SATURATION: Final = 4
PLACEMENT_REACH_SATURATION: Final = 8

WORK_LOG_CATEGORIES: Final = ("technical", "content", "authority", "visibility", "correction")
WORK_LOG_STATUSES: Final = ("suggested", "published", "dismissed")
WORK_LOG_CATEGORY_LABELS: Final = {
    "technical":  "Technical",
    "content":    "Content",
    "authority":  "Authority",
    "visibility": "Visibility",
    "correction": "Correction",
}

# --- AI misinformation compliance monitoring (Spec 8) -----------------------
# Findings are flags for review, never a compliance certification. Claude only
# proposes candidates; a finding cannot exist unless its quote is a verbatim
# substring of the stored response (misinformation_service enforces this), and
# nothing below "confirmed" reaches any client surface.
MISINFORMATION_CATEGORIES: Final = ("wrong_service", "factual_error", "prohibited_claim", "outdated_info")
MISINFORMATION_SEVERITIES: Final = ("high", "medium", "low")
MISINFORMATION_STATUSES: Final = (
    "suggested", "confirmed", "dismissed", "corrected", "candidate_fixed", "verified_fixed",
)
MISINFORMATION_CATEGORY_LABELS: Final = {
    "wrong_service":    "Service the client does not offer",
    "factual_error":    "Incorrect fact about the business",
    "prohibited_claim": "Claim that creates advertising risk",
    "outdated_info":    "Out-of-date information",
}
# Compliance checklist for the medical niche. Faris-maintained: Claude may only
# cite keys from this dict, never invent a regulation. Faris owns the list's
# legal accuracy.
COMPLIANCE_RULES: Final = {
    "guaranteed_results":   "Claims guaranteeing treatment outcomes or cure",
    "superlative_medical":  "Superlative medical claims (best/safest/painless) presented as fact",
    "unoffered_service":    "Attributes a service/treatment the client does not offer",
    "wrong_credentials":    "Misstates practitioner credentials or specialist status",
    "wrong_location_contact": "Wrong address, phone, or operating hours",
    "price_misquote":       "States prices/promotions the client does not run",
}
# Bound the per-scan LLM fan-out: detection would otherwise run once per
# brand-mentioned row (up to ~80 on a 4-platform client). Hallucination-flagged
# rows are always examined first, then brand-mentioned rows, up to this cap.
MISINFORMATION_MAX_ROWS_PER_SCAN: Final = 20

# --- Industry Intelligence Packs (Phase 4) ------------------------------------
# The packs a client's scanning, risk routing, and report language can be
# specialized by. Deliberately lives here rather than in app/industry_packs/ so
# the schema layer never imports the registry (same shape as SCAN_PLATFORMS);
# the registry asserts its own keys against this tuple, so a pack added in code
# without updating this list fails a test instead of becoming unselectable.
# No PostgreSQL enum by design — adding a pack must not require a migration.
INDUSTRY_PACK_KEYS: Final = (
    "healthcare", "fnb", "local_services", "education", "b2b_services",
    "property", "ecommerce", "hospitality", "automotive", "financial_services",
    "legal_accounting", "renovation",
)

# Cost envelope for pack-generated client queries. Raised 20 -> 28 once packs
# carried subcategory-scoped questions: at 20 a specialised client spent its
# whole budget on the generic set plus two scoped questions, which is a thin
# return on having a subcategory at all.
#
# This is a SPEND ceiling and nothing else. Two things it is deliberately NOT
# coupled to, both of which have been mistaken for constraints on it:
#   - Benchmark coverage bands count distinct TRACKED queries (the governed
#     portfolio, joined via ScanQueryResult.tracked_query_id). Pack client
#     queries leave that column NULL, so this number cannot move a client
#     between cohorts.
#   - MISINFORMATION_MAX_ROWS_PER_SCAN is independent, so raising this widens
#     measurement without deepening accuracy detection.
#
# What it DOES move: 28 x enabled platforms calls per scan instead of 20, and
# AI Citability's denominator, so packed clients' scores shift on the next
# scan. Placeholder fan-out is capped separately, so a clinic with 40 approved
# treatments still cannot turn one template into 40 queries.
MAX_PACK_QUERIES_PER_SCAN: Final = 28
MAX_PACK_VALUES_PER_PLACEHOLDER: Final = 3

# --- Benchmark cohorts (Phase 6) ----------------------------------------------
# A cohort is publishable only at this many organizations. Configurable upward
# only: lowering it is the single change that would silently convert every
# correct suppression into a publishable number, so migration e2b8d6a5f1c3
# also enforces it as a CHECK constraint on benchmark_cohorts.min_member_count.
MIN_COHORT_MEMBER_FLOOR: Final = 10

# Even inside an eligible cohort, a metric is suppressed unless this many
# members contributed a non-null value. Separate from the cohort floor above:
# a 12-member cohort where only 3 clients have a stability score must not
# publish a median of 3 people.
MIN_METRIC_CONTRIBUTORS: Final = 5

# Location-count bands. Upper bound is exclusive.
BENCHMARK_SCALE_BANDS: Final = {
    "single_location": (1, 2),
    "small_multi_location": (2, 6),
    "large_multi_location": (6, 10_000),
}

# One coarser partition of the same axis, used by the widening ladder. Merging
# single with small (rather than small with large) is the domain call: a
# one-clinic practice and a three-clinic practice behave far more alike in AI
# answers than a three-clinic practice and a forty-outlet chain.
BENCHMARK_MERGED_SCALE_BANDS: Final = {
    "single_location": "single_or_small_location",
    "small_multi_location": "single_or_small_location",
    "large_multi_location": "large_multi_location",
}

# Query-coverage bands, on distinct tracked queries sampled in the period.
# Upper bound is inclusive, matching how the plan states them.
BENCHMARK_COVERAGE_BANDS: Final = {
    "starter": (10, 29),
    "standard": (30, 99),
    "deep": (100, 10_000),
}

# Below the starter floor a client has no coverage band at all and cannot be
# compared to anyone.
BENCHMARK_MIN_COVERAGE: Final = 10

# The newest observation must fall within this many days of period end, so a
# client scanned once at the start of a long period is not presented as a
# current reading.
BENCHMARK_MAX_STALENESS_DAYS: Final = 45

BENCHMARK_DEFINITION_VERSION: Final = "v1"

# The complete machine-readable exclusion vocabulary written to
# benchmark_cohort_memberships.exclusion_reason. That column is a plain
# String(64) with no database-level vocabulary, so this tuple is the contract
# and test_benchmark_cohort_service asserts every member is storable.
BENCHMARK_EXCLUSION_REASONS: Final = (
    "opted_out",
    "archived",
    "prospect",
    "no_industry_pack",
    "unmappable_country",
    "unknown_scale",
    "insufficient_coverage",
    "stale_measurement",
    "unsupported_measurement_version",
)

# Free-text `clients.country` values seen in practice, mapped to ISO-3166
# alpha-2. `business_locations.country` is already alpha-2 and is preferred;
# this only rescues clients whose locations predate that column being filled.
# An unmappable value is an exclusion, never a guess.
COUNTRY_NAME_TO_ISO: Final = {
    "malaysia": "MY",
    "my": "MY",
    "singapore": "SG",
    "sg": "SG",
    "indonesia": "ID",
    "id": "ID",
    "thailand": "TH",
    "th": "TH",
    "philippines": "PH",
    "ph": "PH",
    "vietnam": "VN",
    "viet nam": "VN",
    "vn": "VN",
    "brunei": "BN",
    "bn": "BN",
}

# ── Global dashboard event classification ────────────────────────────────────
# Three maps + a canonical set, all keyed by activity_log.event_type. Coverage-
# tested in tests/test_dashboard_constants.py: every known type must appear in
# all three maps. Unknown types (a future writer someone forgets to add here)
# render as DEFAULT_EVENT_TIER / category None / the per-client activity page —
# visible, never silently swallowed. When you add an ActivityLog writer, add
# its event_type to all four structures below.
#
# The set covers every event_type observed in the database, not only those a
# grep of live code would find. That includes seed-originated event types
# (backend/scripts/seed_medilink_premium.py) written once to represent a real
# shipped feature's history and never re-emitted by app/worker code today —
# they still need classification so the dashboard's category filter covers
# them. test_dashboard_constants.py's AST scan guards the live-writer side of
# this (backend/app/ + backend/workers/); it deliberately does not — and
# cannot — see scripts/ or historical seed data, so a live smoke test against
# the real database is still the way to catch the next gap.

EVENT_TIER_ATTENTION: Final = "attention"
EVENT_TIER_NOTABLE: Final = "notable"
EVENT_TIER_ROUTINE: Final = "routine"
DEFAULT_EVENT_TIER: Final = EVENT_TIER_NOTABLE

KNOWN_ACTIVITY_EVENT_TYPES: Final = frozenset({
    "alert_sent", "assessment_accepted", "assessment_generated",
    "authority_asset_verified", "authority_assets_added", "authority_status_changed",
    "placement_placed",
    "brief_generated", "citation_flip", "client_created",
    "content_analyzed", "deliverable_generated", "deliverable_reviewed",
    "digest_sent", "guarantee_met", "guarantee_opened",
    "hallucination_flagged", "location_added", "misinformation_flagged",
    "misinformation_resolved", "page_audit_run", "report_generated",
    "report_sent", "review_snapshot_added", "roadmap_generated",
    "scan_blocked_budget", "scan_completed", "scan_failed",
    "scan_platform_unavailable", "scan_questions_skipped", "scan_scheduled",
    "share_link_generated", "share_link_regenerated",
    "share_link_opened", "share_link_revoked", "site_audit_run", "toolkit_generated",
    "toolkit_verified", "traffic_updated", "truth_vault_seeded",
    "work_log_published",
    "client_win_detected", "win_notification_sent", "win_notification_failed",
})

EVENT_TIERS: Final = {
    # attention — something failed or moved against the client
    "scan_failed": EVENT_TIER_ATTENTION,
    "scan_platform_unavailable": EVENT_TIER_ATTENTION,
    "scan_blocked_budget": EVENT_TIER_ATTENTION,
    "hallucination_flagged": EVENT_TIER_ATTENTION,
    "alert_sent": EVENT_TIER_ATTENTION,
    "citation_flip": EVENT_TIER_ATTENTION,
    # notable — work delivered, or state that changes scores/access
    "client_created": EVENT_TIER_NOTABLE,
    "scan_questions_skipped": EVENT_TIER_NOTABLE,
    "report_generated": EVENT_TIER_NOTABLE,
    "report_sent": EVENT_TIER_NOTABLE,
    "toolkit_verified": EVENT_TIER_NOTABLE,
    "assessment_generated": EVENT_TIER_NOTABLE,
    "assessment_accepted": EVENT_TIER_NOTABLE,
    "deliverable_generated": EVENT_TIER_NOTABLE,
    "deliverable_reviewed": EVENT_TIER_NOTABLE,
    "brief_generated": EVENT_TIER_NOTABLE,
    "roadmap_generated": EVENT_TIER_NOTABLE,
    "authority_assets_added": EVENT_TIER_NOTABLE,
    "authority_status_changed": EVENT_TIER_NOTABLE,
    "authority_asset_verified": EVENT_TIER_NOTABLE,
    "placement_placed": EVENT_TIER_NOTABLE,
    "review_snapshot_added": EVENT_TIER_NOTABLE,
    "misinformation_flagged": EVENT_TIER_NOTABLE,
    "misinformation_resolved": EVENT_TIER_NOTABLE,
    "guarantee_opened": EVENT_TIER_NOTABLE,
    "guarantee_met": EVENT_TIER_NOTABLE,
    "location_added": EVENT_TIER_NOTABLE,
    "truth_vault_seeded": EVENT_TIER_NOTABLE,
    "work_log_published": EVENT_TIER_NOTABLE,
    "share_link_generated": EVENT_TIER_NOTABLE,
    "share_link_regenerated": EVENT_TIER_NOTABLE,
    "share_link_revoked": EVENT_TIER_NOTABLE,
    "share_link_opened": EVENT_TIER_NOTABLE,
    "client_win_detected": EVENT_TIER_NOTABLE,
    "win_notification_sent": EVENT_TIER_NOTABLE,
    # Not attention-tier (that set is spec-locked): a failed send already
    # emails ALERTS_EMAIL directly.
    "win_notification_failed": EVENT_TIER_NOTABLE,
    # routine — the expected heartbeat
    "scan_completed": EVENT_TIER_ROUTINE,
    "scan_scheduled": EVENT_TIER_ROUTINE,
    "digest_sent": EVENT_TIER_ROUTINE,
    "traffic_updated": EVENT_TIER_ROUTINE,
    "toolkit_generated": EVENT_TIER_ROUTINE,
    "page_audit_run": EVENT_TIER_ROUTINE,
    "site_audit_run": EVENT_TIER_ROUTINE,
    "content_analyzed": EVENT_TIER_ROUTINE,
}

# Category keys are API values (stable identifiers); labels are display text.
DASHBOARD_CATEGORY_LABELS: Final = {
    "scans": "Scans",
    "reports_emails": "Reports & Emails",
    "alerts_issues": "Alerts & Issues",
    "content_work": "Content Work",
    "admin": "Admin",
}

EVENT_CATEGORIES: Final = {
    "scan_completed": "scans",
    "scan_scheduled": "scans",
    "scan_failed": "scans",
    "scan_platform_unavailable": "scans",
    "scan_questions_skipped": "scans",
    "scan_blocked_budget": "scans",
    "report_generated": "reports_emails",
    "report_sent": "reports_emails",
    "digest_sent": "reports_emails",
    "win_notification_sent": "reports_emails",
    "win_notification_failed": "reports_emails",
    "client_win_detected": "scans",
    "alert_sent": "alerts_issues",
    "hallucination_flagged": "alerts_issues",
    "citation_flip": "alerts_issues",
    "misinformation_flagged": "alerts_issues",
    "misinformation_resolved": "alerts_issues",
    "brief_generated": "content_work",
    "roadmap_generated": "content_work",
    "deliverable_generated": "content_work",
    "deliverable_reviewed": "content_work",
    "page_audit_run": "content_work",
    "site_audit_run": "content_work",
    "content_analyzed": "content_work",
    "toolkit_generated": "content_work",
    "toolkit_verified": "content_work",
    "authority_assets_added": "content_work",
    "authority_status_changed": "content_work",
    "authority_asset_verified": "content_work",
    "placement_placed": "content_work",
    "review_snapshot_added": "content_work",
    "work_log_published": "content_work",
    "client_created": "admin",
    "share_link_generated": "admin",
    "share_link_regenerated": "admin",
    "share_link_revoked": "admin",
    "share_link_opened": "admin",
    "traffic_updated": "admin",
    "assessment_generated": "admin",
    "assessment_accepted": "admin",
    "guarantee_opened": "admin",
    "guarantee_met": "admin",
    "location_added": "admin",
    "truth_vault_seeded": "admin",
}

# Client-relative route each event links to ("" = the client overview page).
# Deliberately imprecise-but-close (spec: route-by-type, option A) — the
# destination page shows the item within one scroll.
EVENT_LINK_ROUTES: Final = {
    "scan_completed": "/scan",
    "scan_scheduled": "/scan",
    "scan_failed": "/scan",
    "scan_platform_unavailable": "/scan",
    "scan_questions_skipped": "/scan",
    "scan_blocked_budget": "/scan",
    "hallucination_flagged": "/scan",
    "citation_flip": "/scan",
    "misinformation_flagged": "/scan",
    "misinformation_resolved": "/scan",
    "alert_sent": "",
    "client_created": "",
    "assessment_generated": "",
    "assessment_accepted": "",
    "traffic_updated": "",
    "guarantee_opened": "",
    "guarantee_met": "",
    "report_generated": "/reports",
    "report_sent": "/reports",
    "digest_sent": "/activity",
    "client_win_detected": "/scan",
    "win_notification_sent": "/activity",
    "win_notification_failed": "/settings",
    "work_log_published": "/activity",
    "toolkit_generated": "/toolkit",
    "toolkit_verified": "/toolkit",
    "site_audit_run": "/toolkit",
    "brief_generated": "/content-roadmap",
    "roadmap_generated": "/content-roadmap",
    "content_analyzed": "/content-gaps",
    "deliverable_generated": "/content-studio",
    "deliverable_reviewed": "/content-studio",
    "page_audit_run": "/content-studio",
    "authority_assets_added": "/authority",
    "authority_status_changed": "/authority",
    "authority_asset_verified": "/authority",
    "placement_placed": "/authority",
    "review_snapshot_added": "/authority",
    "truth_vault_seeded": "/reputation/truth",
    "share_link_generated": "/settings",
    "share_link_regenerated": "/settings",
    "share_link_revoked": "/settings",
    "share_link_opened": "/settings",
    "location_added": "/settings",
}


# A client-view "visit": opens of the share link closer together than this
# count as one visit (page navigation re-renders the view many times).
SHARE_VIEW_VISIT_GAP_MINUTES: Final = 30

# Expiry choices offered when generating a client view link (days).
# None (not listed) = the link never expires.
SHARE_LINK_EXPIRY_DAYS_OPTIONS: Final = (7, 30, 90)


# The single workspace every client and admin belongs to until independent
# agencies get their own. Fixed so the migration and the app agree on it.
# Starts with a letter on purpose: SQLite (the test DB) gives an all-digit
# hex UUID numeric affinity and stores it as REAL, breaking FK matches.
DEFAULT_WORKSPACE_ID: Final = "a0000000-0000-4000-8000-000000000001"
DEFAULT_WORKSPACE_NAME: Final = "SeenBy"

# Legal entity behind the SeenBy trading name. Malaysian businesses are expected
# to show their SSM registration number on business documents and their
# website, so this line appears in every client-facing footer (PDF report,
# scorecard, emails, client view). Mirrored in frontend src/lib/company.ts.
COMPANY_LEGAL_NAME: Final = "P&I Digital Solution"
COMPANY_REGISTRATION_NUMBER: Final = "202603129117"
COMPANY_IDENTITY_LINE: Final = (
    f"SeenBy is a service of {COMPANY_LEGAL_NAME} ({COMPANY_REGISTRATION_NUMBER})"
)


# ── Team accounts ────────────────────────────────────────────────────────────
# owner: everything, incl. managing users, archiving clients, benchmark
# publishing. staff: everything else (scans, reports, content work).
USER_ROLES: Final = ("owner", "staff")
USER_INVITE_TTL_HOURS: Final = 48
USER_PASSWORD_MIN_LENGTH: Final = 12
USER_PASSWORD_MAX_LENGTH: Final = 128
# Consecutive failed logins before the account is locked, and for how long.
USER_MAX_FAILED_LOGINS: Final = 5
USER_LOCKOUT_MINUTES: Final = 15
# Authenticator codes: 30 s steps, one step of clock drift either way.
TOTP_STEP_SECONDS: Final = 30
TOTP_DRIFT_STEPS: Final = 1
TOTP_ISSUER: Final = "SeenBy"


# ── Client win notifications ─────────────────────────────────────────────────
# A "win" is a buyer question where the client newly became recommended (or
# Seen by AI) on a platform. Only neutral categories count: brand questions
# contain the client's name and comparison questions name a competitor, so
# being seen there says little about what a buyer would actually be told.
WIN_CATEGORIES: Final = ("recommendation", "local")
# A single observed change is evidence, not proof (docs/methodology.md). A win
# fires only after the new answer repeats in this many consecutive completed
# scans, each preceded by a scan where it was absent.
WIN_CONFIRMING_SCANS: Final = 2
# The same platform + question + kind never notifies twice inside this window,
# so an answer that flaps in and out cannot spam the client.
WIN_RENOTIFY_DAYS: Final = 90
# Wins listed in one message; the rest are summarised as "and N more".
WIN_MESSAGE_MAX_LISTED: Final = 5
WIN_KINDS: Final = ("recommended", "seen")
