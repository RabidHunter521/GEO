# backend/app/prompts/registry.py
"""Central registry of all prompt templates.

Maps each service name to its current prompt version and the model it uses.
Services record this via cost_tracker so every cost row is tied to a specific
prompt version — making it easy to see whether a prompt change affected output
quality or token usage.
"""
from app.services.claude_client import MODEL, MODEL_NARRATIVE
from app.core.constants import FREE_AUDIT_QUESTIONS_VERSION
from app.services.query_builder import SCAN_QUERY_VERSION
from app.prompts import (
    action_center,
    toolkit,
    content_roadmap,
    content_analysis,
    content_brief,
    position_extraction,
    report,
    digest,
    assessment,
    citability,
    deliverables,
    misinformation,
    placement_outreach,
)

# service name → {version, model}
REGISTRY: dict[str, dict[str, str]] = {
    "action_center":               {"version": action_center.VERSION,              "model": MODEL_NARRATIVE},
    "toolkit_llms_txt":            {"version": toolkit.LLMS_TXT_VERSION,           "model": MODEL},
    "toolkit_llms_full_txt":       {"version": toolkit.LLMS_FULL_TXT_VERSION,      "model": MODEL},
    "toolkit_schema_json":         {"version": toolkit.SCHEMA_JSON_VERSION,        "model": MODEL},
    "content_roadmap":             {"version": content_roadmap.ROADMAP_VERSION,    "model": MODEL_NARRATIVE},
    "content_roadmap_article":     {"version": content_roadmap.ARTICLE_VERSION,    "model": MODEL_NARRATIVE},
    "content_analysis_topics":     {"version": content_analysis.TOPICS_ENTITIES_VERSION,    "model": MODEL},
    # Sonnet: renders verbatim on the client view page under "Our recommendation".
    "content_analysis_quality":    {"version": content_analysis.QUALITY_REC_VERSION,        "model": MODEL_NARRATIVE},
    "content_analysis_suggested":  {"version": content_analysis.SUGGESTED_CONTENT_VERSION,  "model": MODEL},
    # Was recording version "unknown": the prompt lived inline in
    # content_brief_service and so had no registry entry at all.
    "content_brief":               {"version": content_brief.VERSION,             "model": MODEL},
    # Runs once per recommendation/local query, so it is the highest-volume
    # Claude call in a scan — it was logging cost against version "unknown".
    "position_extraction":         {"version": position_extraction.VERSION,       "model": MODEL},
    "report_narrative":            {"version": report.VERSION,                     "model": MODEL_NARRATIVE},
    # Sonnet: emailed to the client verbatim, and the digest is automated — no
    # admin review stands between this sentence and the client.
    "digest_action":               {"version": digest.VERSION,                     "model": MODEL_NARRATIVE},
    # Sonnet + web_search: client-visible evidence, on-demand volume — the
    # high-stakes/low-volume case (audit C1; fabricated evidence on Haiku).
    "assessment_brand_authority":  {"version": assessment.BRAND_AUTHORITY_VERSION,  "model": MODEL_NARRATIVE},
    "assessment_content_quality":  {"version": assessment.CONTENT_QUALITY_VERSION,  "model": MODEL_NARRATIVE},
    # Scan platforms — templated visibility queries, not a Claude prompt. "model"
    # is documentation-only; cost rows store the real per-call model from usage.
    "scan_chatgpt":                {"version": SCAN_QUERY_VERSION,                 "model": "gpt-5-mini"},
    "scan_perplexity":             {"version": SCAN_QUERY_VERSION,                 "model": "sonar"},
    "scan_gemini":                 {"version": SCAN_QUERY_VERSION,                 "model": "gemini-2.5-flash-lite"},
    "scan_claude":                 {"version": SCAN_QUERY_VERSION,                 "model": "claude-haiku-4-5-20251001"},
    "scan_google_aio":             {"version": SCAN_QUERY_VERSION,                 "model": "dataforseo-google-aio"},
    "scan_google_ai_mode":         {"version": SCAN_QUERY_VERSION,                 "model": "dataforseo-google-ai-mode"},
    # Public free AI visibility check: the fixed question templates in
    # constants.FREE_AUDIT_QUESTION_TEMPLATES, asked on FREE_AUDIT_PLATFORMS.
    "free_audit":                  {"version": FREE_AUDIT_QUESTIONS_VERSION,       "model": "gemini-2.5-flash-lite"},
    # Sonnet: emits publish-ready copy for the client's live site (audit C1 shape).
    "citability_suggestions":      {"version": citability.SUGGESTIONS_VERSION,     "model": MODEL_NARRATIVE},
    "deliverable_faq_pack":        {"version": deliverables.FAQ_PACK_VERSION,        "model": MODEL_NARRATIVE},
    "deliverable_comparison_page": {"version": deliverables.COMPARISON_PAGE_VERSION, "model": MODEL_NARRATIVE},
    "deliverable_glossary":        {"version": deliverables.GLOSSARY_VERSION,        "model": MODEL_NARRATIVE},
    # Haiku is safe here despite the stakes: the substring firewall in
    # misinformation_service discards any finding Claude did not quote verbatim,
    # and every finding is admin-reviewed before it reaches a client surface.
    "misinformation_detection":    {"version": misinformation.DETECTION_VERSION,   "model": MODEL},
    # Sonnet: outward-facing email sent (by a person) under the agency's or
    # client's name; low volume. Grounding check + admin edit gate it.
    "placement_outreach":          {"version": placement_outreach.VERSION,         "model": MODEL_NARRATIVE},
}


def get_version(service: str) -> str:
    """Return the current prompt version for a service name."""
    return REGISTRY.get(service, {}).get("version", "unknown")
