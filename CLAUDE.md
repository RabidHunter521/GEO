# CLAUDE.md — SeenBy

Behavioral guidelines for this project. Built on top of the base CLAUDE.md principles.

## 1. Project Context

SeenBy is an agency-model AI visibility (GEO/AEO) platform. It is past MVP:
a mature production app with paying clients. Build for retention and scale,
not for a demo.
- Stack: Next.js 15 + FastAPI + PostgreSQL + Celery + Redis
- Faris is the owner. Staff admins sign in with their own accounts (invited
  from `/team`, email + password + mandatory authenticator app). Roles:
  owner (everything) and staff (everything except managing the team,
  archiving paying clients and benchmark publishing). There is still no
  client-facing login (§11).
- One workspace ("SeenBy") today; `workspaces` / `workspace_id` exist so
  independent agencies can get their own later. That agency phase (scoping
  every route and global page by workspace) is reseller work — confirm with
  Faris first (§11). Plan: `docs/superpowers/plans/2026-09-30-team-accounts.md`.
- Scans run on demand today. Scheduled scans are allowed (§11, lifted
  2026-10-02) within the guardrails in §5.
- Clients receive reports via email only — no dashboard access.

`/docs/mvp-scope.md` is the original locked MVP spec — history, not the
current scope boundary. The current boundary is §11.
For a one-page code map (flows, layers, where to start for common changes), read `/docs/architecture.md` before exploring.

Project skills (in `.claude/skills/`): `seenby-workflow` (start of any coding task),
`seenby-verify` (definition-of-done gate), `seenby-demo-check` (pre-pitch demo audit),
`seenby-release` (prod deploy + migration runbook),
`seenby-prompts` (any LLM prompt work — standards + checklist),
`seenby-migrations` (Alembic runbook — revision IDs, RLS, test bootstrap),
`seenby-phase` (executing multi-task roadmap phases with review gates),
`seenby-debug` (evidence-first debugging paths per subsystem),
`seenby-client-output` (quality rules for anything a client sees). Use them.

## 2. Language Rules (enforce everywhere)

These are non-negotiable. Never use the left column in any UI text, email, 
copy, or comment that surfaces to clients.

| Never use | Always use |
|---|---|
| cited / uncited | Seen by AI / Not seen by AI |
| mentioned / not mentioned | Seen by AI / Not seen by AI |
| citation rate | visibility frequency |
| ranking position | AI Search Ranking |
| visibility gap | Your competitors are winning here |
| confidence score | (never surface to client) |
| char offset | (never surface to client) |
| token count | (never surface to client) |
| first mentioned | first seen by AI |

## 3. Score Band Constants

Use these exact values everywhere. Do not hardcode magic numbers.

```python
# backend/app/core/constants.py
SCORE_BANDS = {
    "excellent": (80, 100),
    "good":      (65, 79),
    "fair":      (50, 64),
    "developing":(35, 49),
    "low":       (0,  34),
}

# SCORE_BANDS drive labels only. Color is a separate 3-band traffic light
# keyed off the raw score, independent of the named bands:
#   0–29  → red
#   30–69 → yellow
#   70–100 → green
# Frontend: getScoreColor() in src/lib/score-utils.ts
# Backend:  get_score_color() in app/services/scoring_service.py
```

## 4. Growth Readiness Dimensions

The Growth Readiness composite (`overall_score` in the current API) is
computed from 5 dimensions. Never change weights without updating this file
and bumping SCORE_VERSION.

| Dimension | Weight | Source |
|---|---|---|
| AI Citability | 40% | Automatic — scan engine, discovery questions only |
| Brand Authority | 20% | Assisted — points checklist (measured + one judged item), admin-reviewed |
| Content Quality | 20% | Assisted — points checklist (measured + one judged item), admin-reviewed |
| Technical Foundations | 10% | Auto — AI Readiness Toolkit verified |
| Structured Data | 10% | Auto — AI Readiness Toolkit verified |

Manual dimensions show the label "Based on public evidence · Reviewed by SeenBy"
once an admin has accepted a review, and "Not yet reviewed" until then: never
claim a review that did not happen (`assessment_service.latest_reviewed`).
SCORE_VERSION = "v1.6.0" — Brand Authority and Content Quality are scored on a
fixed 100-point checklist each (`ASSESSMENT_RUBRICS` in constants.py), not one
free number. Most items are measured from SeenBy data (verified listings,
share of AI sources naming the client, brand recognition on brand questions,
recorded review figures, page audits, topic coverage, crawl depth); one item
per dimension (third-party coverage / expertise signals) is judged by a
web-search review against fixed point bands. Missing data scores 0, never a
guess. The admin still accepts every total (assisted, not automated); any
changed item or edited evidence needs a reason, the reviewer is recorded, and
reviews older than 90 days or from before the checklist are flagged due.
Weights unchanged. Scores move when each client is re-reviewed.
(v1.5.0: AI Citability counts DISCOVERY questions only
(`DISCOVERY_CATEGORIES`: recommendation + local), where the buyer asks for
options without naming the brand. Brand and comparison questions put the name
in the question, so a known brand was "seen" on nearly all of them whatever its
real standing (about 8 of 18 legacy questions for a client with 3 competitors);
they are still scanned and reported, but no longer lift the score. A platform
with no discovery question at all falls back to every question
(`platform_breakdown[...]["basis"] == "all_questions"`). Same release: the
answer stance check stopped treating ordinary comparison hedging ("depending on
what you need", "difficult to say whether X or Y is better") as a denial, and
`brand_aliases` on clients and competitors count as the brand. Weights
unchanged. Expect known brands' AI Citability to FALL on their next scan;
history is not recomputed and `scores_comparable` marks the boundary.)
(v1.4.0: Technical Foundations is driven by verified robots.txt AI-crawler
access; llms.txt and llms-full.txt are informational publishing assets and do
not drive the score.)
(v1.3.0: AI Citability counts a brand as seen only when an answer mentions it
for a reason OTHER than denying knowledge of it. Brand-category queries contain
the brand name, so models echo it back while saying "X does not appear to be a
recognized company" — a plain regex match scored that as visibility and
inflated the heaviest dimension worst for the least-visible clients.
`detect_brand_in_answer` (denial blocklist, sentence-scoped) is used for AI
answers; `detect_brand_mention` stays the pure matcher for CRAWLED PAGE TEXT.
Stance only — a positive but wrong answer still counts, since truthfulness is
handled separately by `hallucination_flagged`. Weights unchanged. Expect
existing clients' AI Citability to FALL on their next scan; historical scores
are not recomputed. `GeoScore.score_version` records the formula version that
produced each row (migration `1a3fd284901c`). Rows written before that migration
carry NULL and their formula cannot be established, so they are treated as NOT
comparable rather than assumed current -- see `scoring_service.scores_comparable`.
Where two consecutive scores came from different versions, the weekly digest and
the monthly narrative say so and never attribute the delta to market movement.)
(v1.1.0: AI Citability = equal-weighted average of per-platform visibility
across the client's enabled platforms; unavailable platforms are excluded.)
(v1.2.0: Brand Authority + Content Quality sourcing changed from bare admin
input to assisted, human-reviewed scoring — Claude suggests, admin gates every
number; weights unchanged.)

## 5. Scan Engine Rules

- Legacy (no industry pack): up to 20 queries per platform per scan (5 per
  category × 4 categories), run on every enabled platform. Comparison queries
  are capped by the number of competitors (max 5), so a client with no
  competitors runs 15.
- Packed clients: up to `MAX_PACK_QUERIES_PER_SCAN` (28) per platform, built
  from the pack's templates and the client's APPROVED facts only. Queries land
  in the same 4 categories. A pack template may be scoped to specific
  subcategories; scoped questions outrank generic ones of equal commercial
  intent and buyer stage, so specialisation survives the cap.
- 6 platforms, per-client toggle in settings: chatgpt, perplexity, gemini,
  claude (scored) + google_aio, google_ai_mode (Google AI Overviews / AI Mode,
  via DataForSEO, Malaysia/English/mobile — reported, NOT scored). At least one
  scored platform must stay on. `SCORED_PLATFORMS` in constants.py is the only
  switch: AI Citability averages scored platforms only, and headline numbers
  beside the score ("seen X of Y", overall visibility frequency, overtake
  alerts, trends) use `scoring_service.scored_results`. Adding Google to the
  score is a §4 change: SCORE_VERSION bump + Faris's sign-off.
- A Google search with no AI Overview is stored with `answer_shown=False`: it
  counts as Not seen by AI, but nothing may quote, fact-check or extract from
  it (`scan_query_result.has_answer`).
- Retry once on API failure, flag if fails again
- If one platform fails entirely, the scan still completes: score uses the
  remaining platforms, the platform is marked unavailable, activity is logged
- Store raw responses for 90 days
- Max 5 competitors per client
- Scheduled scans (allowed since 2026-10-02) must: run per client on that
  client's `scan_cadence_days`, go through the same `scan_service.run_scan`
  path as a manual scan (thin Celery beat task, no second scan engine),
  respect `budget_service` + circuit breakers, stagger clients rather than
  firing all at once, and be switchable off per client. No sub-daily cadence.
  Built as `services/scheduled_scan_service.py` + the daily
  `run_scheduled_scans` beat (18:00 UTC = 2 AM MYT), behind
  `clients.auto_scan_enabled` (off by default).

Query categories:
1. brand (direct brand name queries)
2. comparison (brand vs competitor)
3. recommendation (best X in industry)
4. local (best X in KL/Malaysia)

## 6. AI Readiness Toolkit Rules

Three generators powered by Claude API:
- llms.txt — Answer.AI spec
- schema.json — JSON-LD LocalBusiness + Organization + FAQPage
- robots.txt — allow GPTBot, PerplexityBot, ClaudeBot, Google-Extended

After generation:
- Always show copy + download buttons per file
- Always show plain English implementation instructions per file
- Verification crawler must check clientdomain.com/llms.txt etc.
- On verified: auto-update Technical Foundations + Structured Data scores

## 7. Email Rules

Weekly digest (automated):
- Sender: contact@seenby.my
- Trigger Claude-generated action ONLY when score changes ±5pts
- Otherwise send standard tip
- Subject line must include the client's Growth Readiness score

Monthly PDF report:
- Auto-generated via WeasyPrint
- You (Faris) review before sending
- Sent 30 days after signup, then every 30 days
- Contact email: contact@seenby.my (not hello@seenby.my)
- Includes a Claude "what changed this month" narrative, generated once at
  report build, persisted on the report, and shown in the PDF + share view

Admin alerts (score drop / competitor overtake / hallucination):
- Always email ALERTS_EMAIL; also push to Telegram when TELEGRAM_BOT_TOKEN +
  TELEGRAM_CHAT_ID are set (best-effort, never blocks a scan)

## 8. File + Data Rules

- PDF reports stored in Cloudflare R2 — never in Postgres as base64
- Raw scan responses retained 90 days, then purged
- Client data archived 6 months after churn, then auto-deleted
- Never expose: confidence scores, char offsets, token counts, 
  raw API responses to any client-facing surface

### Where production actually lives (verified 2026-09-09)

**Production Postgres is a Railway service, NOT Supabase.** `api`, `worker`
and `beat` all connect to `postgres.railway.internal:5432/railway`.

A stale Supabase project (`gppajyntiadezlbbmkry`), referenced by no service,
held a *divergent* copy — different client rows in both directions, and one
Alembic revision behind. It produced a confidently wrong diagnosis on
2026-09-09. Decommissioning started 2026-09-30: repo references removed; Faris
dumps it, then deletes it. Until then, and on any machine whose `backend/.env`
still has a `*.supabase.com` URL, a local run "against prod" silently reads
the wrong database.

To answer any question about production, go through the container:

```bash
railway ssh -s api -- alembic current   # must equal `alembic heads`
```

Never cite Supabase, `backend/.env`, or a Supabase MCP query as evidence about
production.

### Database access posture (settled 2026-07-28, re-verified 2026-09-09)

- The app connects as `postgres`, which is superuser with `bypassrls = true`.
  There is no Supabase client, anon key, PostgREST call or Supabase Auth
  anywhere in the codebase.
- The `anon` and `authenticated` roles are a Supabase concept and **do not
  exist** on the Railway database — only `postgres` and the built-in `pg_*`
  roles. Migration `d3f7a1c58e02` (which revoked their DML, including the
  TRUNCATE grant RLS cannot cover) is therefore a no-op there, and is retained
  for history. Do not re-grant such roles if a Supabase-style database is ever
  reintroduced.
- **RLS is enabled on every table with ZERO policies** — confirmed on the real
  production database: 38 of 38 tables, 0 policies. That is deliberate:
  with no client login there is nothing to write a policy for, and enabled +
  no policy denies every non-bypassing role. It is defence in depth, not the
  active control — the active control is that only `postgres` connects.
  Never describe RLS to a client as protecting their data today.
- **New tables do NOT get RLS automatically.** Every migration creating a
  table must `ALTER TABLE ... ENABLE ROW LEVEL SECURITY` inline, as all
  existing ones do. CI fails the build if any table lacks it.
- ⚠️ **Never write a bare `REVOKE ... FROM anon` in a new migration.** Existing
  migrations pair the RLS line with `REVOKE ALL ON TABLE x FROM anon;`. Those
  ran against Supabase; the Railway database has no `anon` role, so that
  statement now raises `role "anon" does not exist`. Because `start-web.sh`
  runs `alembic upgrade head` on every boot, such a migration fails the upgrade
  and **the `api` service will not start**. Guard it instead:

  ```sql
  DO $$ BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
      EXECUTE 'REVOKE ALL ON TABLE your_table FROM anon';
    END IF;
  END $$;
  ```

## 9. Admin Panel Navigation

Exact structure — do not add pages without updating this:
/                        → redirect to /home
/home                    → admin home (greeting + Action Required inbox, post-login landing page)
/dashboard               → global activity dashboard (feed + attention/health/cost tiles)
/clients                 → all clients overview
/gap-matrix              → cross-client competitor gap matrix
/benchmarks              → portfolio cohort benchmarks (Phase 6)
/review-queue            → cross-client work-log inbox (pending suggestions)
/team                    → admin accounts: invite, reset, deactivate (owner only)

Global (non-client-scoped) admin pages live at the TOP LEVEL, inside the
`src/app/(admin)/` route group so they share the sidebar + auth layout.
`/clients/*` means client-scoped. A route group's parentheses do not appear in
the URL. `/clients/gap-matrix` permanently redirects to `/gap-matrix`.

/clients/[id]            → client detail
/clients/[id]/scan       → scan & visibility
/clients/[id]/competitors→ competitor intelligence
/clients/[id]/checklist  → onboarding checklist
/clients/[id]/toolkit    → AI readiness toolkit
/clients/[id]/content-gaps→ content gaps (topic + entity coverage, content quality assist)
/clients/[id]/content-roadmap→ 90-day content roadmap (competitor lost-query driven)
/clients/[id]/content-studio→ content studio (page citability audits + content deliverables)
/clients/[id]/authority  → authority & presence (directory/review/social checklist, provenance-prioritised)
/clients/[id]/reputation/truth→ Truth Vault (versioned business facts, Phase 3)
/clients/[id]/delivery   → delivery workspace (Outcome Action lifecycle, Phase 2)
/clients/[id]/reports    → reports
/clients/[id]/activity   → activity log
/clients/[id]/settings   → client settings (incl. client view link controls)
/auth/login              → admin login only (email + password + authenticator code)
/auth/invite/[token]     → one-time invite / reset link: set password + connect 2FA (public, 48 h)
/auth/session-ended      → clears the session when the API rejects the admin

Public read-only client view (no login — gated by 256-bit share token in the
URL; uniform 404 on invalid/revoked/archived; whitelisted schemas only, never
raw AI responses or internal fields):
/view/[token]             → client overview (score, dimensions, traffic, history)
/view/[token]/scan        → scan & visibility results
/view/[token]/reputation  → accuracy issues (reviewed hallucinations) + brand
                            authority / technical foundations summaries
/view/[token]/content-plan→ content gaps + 90-day content roadmap
/view/[token]/competitors → competitor comparison (linked from Overview and
                            Visibility, not a primary tab — route stays live
                            for existing links)
/view/[token]/mirror      → day-one AI Mirror: verbatim excerpts of what each
                            AI said about the client next to their top
                            competitor (same scan, same platform), plus
                            same-denominator buyer-question counts. Linked
                            from Overview, not a tab. Clients only.
/view/[token]/reports     → delivered PDF reports
/view/[token]/progress    → delivery timeline (published work log only)
/view/[token]/methodology → how the score is measured (weights, what is
                            automatic vs human-reviewed, limitations,
                            version policy). Linked from the Overview score
                            breakdown, not a tab. Available to prospects.
                            Content is derived from `app/core/constants.py`
                            via `methodology_service` -- never retyped, so a
                            weight change updates the published methodology
                            in the same commit.

Public lead-source attribution endpoints (Next.js route handlers, not pages;
hit by a client's customers and form tools, never by an admin). Setup and
results live in a card on `/clients/[id]/settings`:
/wa/[token]               → tracked WhatsApp link: records the click, then
                            302s to WhatsApp only (never anywhere else)
/hooks/heard-about-us     → inbound "how did you hear about us?" webhook
                            (per-client secret, idempotent on submission_id)
AI-matched clicks/answers are written to `conversion_events` at the
`attributed` evidence level only — never `observed`.

The client-facing nav (ViewTabs) shows up to six destinations, in this order:
Overview, Progress, Visibility (/scan), Reputation, Action Plan
(/content-plan), Reports. Below the `sm` breakpoint it renders a native
`<select>` instead of tabs.

Progress sits second on purpose — a retainer renews on proof of work, not on a
score. Three of the six are conditional and hide when they would be empty:
Progress on `has_work_log`, Action Plan on `has_content_plan`, and Reputation
on `has_reputation` (a reviewed accuracy item, a reviewed factual conflict, or
a brand-authority / technical / structured-data issue — NOT merely having
business locations on file, which is the client's own address read back to
them). Every hidden route stays live and renders its own empty state, so
existing links never break.

## 10. Coding Conventions

### Backend (FastAPI)
- All routes in `app/api/v1/`
- Business logic in `app/services/` — never in routes
- Constants in `app/core/constants.py`
- One model file per domain entity
- Alembic migration for every schema change — no raw ALTER TABLE

### Frontend (Next.js)
- shadcn/ui components only — no custom component library
- All API calls through `src/lib/api.ts` — never fetch directly in components
- All types in `src/types/index.ts`
- Score bands and colors from constants — never hardcoded

### Workers (Celery)
- Tasks live in `backend/workers/tasks/`, one file per domain: scan_tasks,
  report_tasks, digest_tasks, content_tasks, maintenance_tasks. There is no
  alert_tasks — alerting is synchronous, best-effort, and runs inline from the
  scan flow (`app/services/alert_service.py`, called by `run_scan`).
- Shared business logic lives in `app/services/`; worker tasks are thin
  entrypoints that open a DB session and delegate to a service. There is no
  `workers/engine/`. Tasks may import `app.services.*` (the backend app), but
  never the frontend.
- When fanning out concurrent work that can partially fail, isolate each unit so
  one failure can't sink the batch (the scan engine uses a ThreadPoolExecutor
  with per-future try/except; for asyncio.gather use `return_exceptions=True`).
- Log task start + end with structlog.
- Best-effort post-commit steps (alerts, action-center refresh) must catch,
  `db.rollback()`, and swallow — a failed notification never undoes a good scan.

## 11. Scope Boundary

### Still requires Faris's sign-off first

If asked to implement any of the following, stop and confirm with Faris first:

- Client dashboard login (accounts/passwords for clients). Token-gated
  actions on the existing share view are not a login and are allowed.
- Self-serve signup or billing (Stripe). A public, rate-limited, budget-capped
  free audit teaser for lead generation is not self-serve signup and is allowed.
  It lives at `POST/GET /api/v1/public/audit` (free_audit_service): off unless
  `FREE_AUDIT_ENABLED`, fixed question templates, daily count and USD caps read
  from the database (`FREE_AUDIT_DAILY_LIMIT`, `FREE_AUDIT_DAILY_USD`), and no
  AI answer text, IP or email stored.
- White-label / reseller features (including the per-workspace agency phase, §1)
- Sub-daily scan frequency (e.g. twice-daily)

### Lifted 2026-10-02 (Faris) — build freely, within these guardrails

- **Multi-locale prompts / scans** (e.g. BM, Chinese). Any locale query set
  that feeds Growth Readiness requires a SCORE_VERSION bump and a §4 update;
  until then, non-English results are reporting-only and the English score
  stays bit-identical. §2 language rules apply in every locale.
- **Scheduled / automated scans** — see the guardrails in §5.
- **Webhook and publishing integrations** (inbound CRM/form/call-tracking
  webhooks, outbound CMS publishing such as WordPress). Inbound webhooks must
  verify a signature or per-client secret and be idempotent. Outbound
  publishing creates DRAFTS only — a human publishes; nothing reaches a
  client's live site automatically. Credentials are per client, encrypted, and
  never surface on a client-facing view.

Note: Brand Authority / Content Quality shipped as assisted, human-reviewed scoring (admin gates every number) — fully automated scoring is still out of scope.

## 12. Base CLAUDE.md Principles Still Apply

1. Think before coding — state assumptions, surface tradeoffs
2. Simplicity first — minimum code that solves the problem
3. Surgical changes — touch only what you must
4. Goal-driven execution — define success criteria before starting

<!-- rtk-instructions v2 -->
# RTK (Rust Token Killer) - Token-Optimized Commands

## Golden Rule

**Always prefix commands with `rtk`**. If RTK has a dedicated filter, it uses it. If not, it passes through unchanged. This means RTK is always safe to use.

**Important**: Even in command chains with `&&`, use `rtk`:
```bash
# ❌ Wrong
git add . && git commit -m "msg" && git push

# ✅ Correct
rtk git add . && rtk git commit -m "msg" && rtk git push
```

## RTK Commands by Workflow

### Build & Compile (80-90% savings)
```bash
rtk cargo build         # Cargo build output
rtk cargo check         # Cargo check output
rtk cargo clippy        # Clippy warnings grouped by file (80%)
rtk tsc                 # TypeScript errors grouped by file/code (83%)
rtk lint                # ESLint/Biome violations grouped (84%)
rtk prettier --check    # Files needing format only (70%)
rtk next build          # Next.js build with route metrics (87%)
```

### Test (60-99% savings)
```bash
rtk cargo test          # Cargo test failures only (90%)
rtk go test             # Go test failures only (90%)
rtk jest                # Jest failures only (99.5%)
rtk vitest              # Vitest failures only (99.5%)
rtk playwright test     # Playwright failures only (94%)
rtk pytest              # Python test failures only (90%)
rtk rake test           # Ruby test failures only (90%)
rtk rspec               # RSpec test failures only (60%)
rtk test <cmd>          # Generic test wrapper - failures only
```

### Git (59-80% savings)
```bash
rtk git status          # Compact status
rtk git log             # Compact log (works with all git flags)
rtk git diff            # Compact diff (80%)
rtk git show            # Compact show (80%)
rtk git add             # Ultra-compact confirmations (59%)
rtk git commit          # Ultra-compact confirmations (59%)
rtk git push            # Ultra-compact confirmations
rtk git pull            # Ultra-compact confirmations
rtk git branch          # Compact branch list
rtk git fetch           # Compact fetch
rtk git stash           # Compact stash
rtk git worktree        # Compact worktree
```

Note: Git passthrough works for ALL subcommands, even those not explicitly listed.

### GitHub (26-87% savings)
```bash
rtk gh pr view <num>    # Compact PR view (87%)
rtk gh pr checks        # Compact PR checks (79%)
rtk gh run list         # Compact workflow runs (82%)
rtk gh issue list       # Compact issue list (80%)
rtk gh api              # Compact API responses (26%)
```

### JavaScript/TypeScript Tooling (70-90% savings)
```bash
rtk pnpm list           # Compact dependency tree (70%)
rtk pnpm outdated       # Compact outdated packages (80%)
rtk pnpm install        # Compact install output (90%)
rtk npm run <script>    # Compact npm script output
rtk npx <cmd>           # Compact npx command output
rtk prisma              # Prisma without ASCII art (88%)
```

### Files & Search (60-75% savings)
```bash
rtk ls <path>           # Tree format, compact (65%)
rtk read <file>         # Code reading with filtering (60%)
rtk grep <pattern>      # Search grouped by file (75%). Format flags (-c, -l, -L, -o, -Z) run raw.
rtk find <pattern>      # Find grouped by directory (70%)
```

### Analysis & Debug (70-90% savings)
```bash
rtk err <cmd>           # Filter errors only from any command
rtk log <file>          # Deduplicated logs with counts
rtk json <file>         # JSON structure without values
rtk deps                # Dependency overview
rtk env                 # Environment variables compact
rtk summary <cmd>       # Smart summary of command output
rtk diff                # Ultra-compact diffs
```

### Infrastructure (85% savings)
```bash
rtk docker ps           # Compact container list
rtk docker images       # Compact image list
rtk docker logs <c>     # Deduplicated logs
rtk kubectl get         # Compact resource list
rtk kubectl logs        # Deduplicated pod logs
```

### Network (65-70% savings)
```bash
rtk curl <url>          # Compact HTTP responses (70%)
rtk wget <url>          # Compact download output (65%)
```

### Meta Commands
```bash
rtk gain                # View token savings statistics
rtk gain --history      # View command history with savings
rtk discover            # Analyze Claude Code sessions for missed RTK usage
rtk proxy <cmd>         # Run command without filtering (for debugging)
rtk init                # Add RTK instructions to CLAUDE.md
rtk init --global       # Add RTK to ~/.claude/CLAUDE.md
```

## Token Savings Overview

| Category | Commands | Typical Savings |
|----------|----------|-----------------|
| Tests | vitest, playwright, cargo test | 90-99% |
| Build | next, tsc, lint, prettier | 70-87% |
| Git | status, log, diff, add, commit | 59-80% |
| GitHub | gh pr, gh run, gh issue | 26-87% |
| Package Managers | pnpm, npm, npx | 70-90% |
| Files | ls, read, grep, find | 60-75% |
| Infrastructure | docker, kubectl | 85% |
| Network | curl, wget | 65-70% |

Overall average: **60-90% token reduction** on common development operations.
<!-- /rtk-instructions -->
