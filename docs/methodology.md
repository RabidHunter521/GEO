# SeenBy Measurement Methodology

## Measurement layers

SeenBy reports four related but distinct measurement layers. Keeping them separate prevents an observation about AI answers, a readiness indicator, and a commercial outcome from being presented as the same kind of evidence.

### AI Presence

AI Presence records whether a business is Seen by AI in observed answers to the tracked buyer-query set. It covers observed recommendations, platform coverage, and competitor share of voice across that set. It is evidence from the completed scan, not a claim about every question that a potential customer may ask.

### Accuracy and Reputation

Accuracy and Reputation records potential conflicts between observed model answers and approved business facts. A finding remains needs-review until a human confirms it. This layer routes factual risks for review; it does not make a professional, legal, medical, or regulatory determination.

### Growth Readiness

Growth Readiness is the current composite leading indicator. In version v1.6.0, it combines AI citability (40%), brand authority (20%), content quality (20%), verified robots.txt AI-crawler access (10%), and verified structured data (10%). Brand Authority and Content Quality always use the label “Based on public evidence · Reviewed by SeenBy”, and only once a person has reviewed the score; until then they read “Not yet reviewed”.

Since v1.6.0, Brand Authority and Content Quality are each scored on a fixed 100-point checklist (`ASSESSMENT_RUBRICS`). Brand Authority: key directory and social listings live and verified (25), sites AI answers draw on that name the business (25), AI recognising the business when asked about it by name (15), review volume and rating from public review sites (15), and press, industry and independent coverage (20). Content Quality: how easily key pages can be read and reused by AI, from page audits (40), coverage of the topics buyers ask about (20), FAQs, articles and depth of content from a read of the site (20), and expertise and trust signals (20). The coverage and expertise items are researched with web search against fixed point bands; every other item is computed from data SeenBy holds, and an item with no data yet scores zero rather than being estimated. A person accepts every total, and any change to an item's points or to the published evidence requires a written reason. Reviews older than 90 days are flagged for renewal. Growth Readiness is returned as `overall_score` in the current API; it is not a measure of confirmed traffic, leads, or revenue.

### Business Impact

Business Impact keeps observed traffic and intent events separate from attributed, assisted, and estimated leads or revenue. It is designed to show what is recorded, what has a defined source relationship, what involved SeenBy work, and what is calculated from assumptions without turning a modelled outcome into confirmed revenue.

## Query coverage

SeenBy monitors the enabled client platforms: ChatGPT, Perplexity, Gemini, and Claude. Each client has a configured set of brand, comparison, recommendation, and local query templates. The scan engine can run up to 20 queries per enabled platform: up to five in each category, with comparison queries capped by the number of configured competitors. It can also track competitor queries and up to five control queries that are deliberately left unchanged for comparison. Client industry (or, when recorded, the term buyers use for the business, such as "payment gateway"), brand, competitor, location, and city values fill the applicable templates.

AI citability counts discovery questions only: the recommendation and local questions, where the buyer asks for options without naming the brand. Brand and comparison questions name the brand in the question itself, so they are still asked and reported, but they do not raise AI citability. When a client has no discovery questions (for example, no location on file), every question counts instead. A known brand's AI citability therefore fell when v1.5.0 was introduced; that change is to the method, not to its standing.

Answers that use one of a client's or competitor's recorded alternative names count as that brand. Clients in the B2B and Online Services pack are asked country-level questions (for example, "Best payment gateway for small businesses in Malaysia") instead of local ones.

An administrator can also add up to ten custom questions for a client, asked on every scan alongside the generated ones. A custom question that names the client is tracked but never counts toward AI citability.

The configured query universe is a monitored sample, not every real question a buyer might ask. It is selected to make repeatable comparison possible and must be interpreted together with its enabled platforms, locations, and query configuration.

### Sources AI answers draw from

Every enabled platform answers with web search or grounding, and SeenBy records the sources each answer drew from: for ChatGPT and Claude, the pages the answer links inline; for Gemini, the pages it grounded the answer in; for Perplexity, its listed search results. Pages a platform searched but did not use in the answer are not counted. Links are normalised (tracking parameters and page anchors removed) so one page counts once, and Gemini's redirect links are resolved to the real page.

Third-party pages are then fetched and checked for which brands they name. To bound cost, at most 150 distinct pages are checked per scan, most-used first; the rest are recorded as not checked and excluded from the share. Share-of-Source is the client's share of the checked third-party pages.

Before 2 October 2026 only Perplexity's sources were recorded. Each Share-of-Source reading records which capture method and which platforms produced it, and two readings are compared only when both match. Across a change (the move to all platforms, or a platform being enabled or disabled), the newer reading starts a new baseline and no change in standing is reported. Benchmarks use only readings from the current method.

## Sampling and variability

Generated answers can vary between runs, platforms, model versions, locations, and sessions. A single observed change is evidence, not proof of a durable market shift. A scan reports what appeared in its configured sample at that time; it cannot reproduce an individual consumer's exact experience or establish that one change caused another without supporting comparison evidence.

Answers are collected through each provider's API with web search on, using smaller models than the consumer apps (GPT-6.1 Terra, Sonar, Gemini 2.5 Flash-Lite, Claude Haiku 4.5); the published client methodology names them. Web searches run as a searcher in the client's country where the platform accepts a location (ChatGPT, Claude, Perplexity), defaulting to Malaysia; Gemini's search grounding has no location setting. A question that fails after one retry is left out of that scan and logged. A platform that answers fewer than half of the client's questions is reported unavailable for the scan rather than scored on a handful of answers.

## Technical and publisher files

robots.txt controls crawler access, and SeenBy's Technical Foundations dimension currently reflects verified robots.txt AI-crawler access. Structured data describes page entities, and verified structured data drives the separate Structured Data dimension. llms.txt and llms-full.txt are optional publisher-supplied formats that SeenBy can generate and verify for publishing purposes. Their presence does not independently increase Growth Readiness and does not guarantee AI visibility.

## Attribution and estimates

Observed means an event recorded in a source such as a traffic snapshot or configured analytics data. Attributed means an event classified to a defined source or referral path, rather than a claim that visibility caused the event. Assisted means SeenBy work was part of the documented path to an outcome but is not asserted to be the sole cause. Estimated means a transparent calculation, not a recorded commercial result.

Where a client has an average deal value, SeenBy estimates pipeline from AI-referral visitors using the configured visitor-to-lead percentage, average deal value, and lead-to-customer close-rate percentage. If the client has not configured a deal value, SeenBy does not produce that estimate. The current defaults are 2% visitor-to-lead and 20% lead-to-customer; administrators can override them per client. Estimated pipeline and estimated won value are not confirmed revenue.

## Versioning

v1.6.0 labels newly computed Growth Readiness. Brand Authority and Content Quality only take checklist values once a person re-reviews them, so for a short period after v1.6.0 a client's score can still carry a pre-checklist review; those dimensions are flagged for re-review. Every score row now carries the version of the method that produced it. Rows written before that record was introduced carry no version; their exact method cannot be established, so they are treated as not comparable to a current score rather than assumed to share its method.

Historical rows retain their originally computed values; they are not recomputed when the method changes. Where a score and the one before it came from different versions, SeenBy states this in the weekly update and the monthly report, and does not present the difference as a change in the client's standing. The same applies when the set of scored platforms that answered differs between the two scans (one unavailable, or switched on or off), because AI Citability averages the platforms that answered.

A client-facing summary of this methodology is published on the client view at /view/<token>/methodology and printed at the back of every PDF report. Its figures are derived from the same constants the score is computed from, so a weight change updates the published methodology in the same commit.

## Limitations

Platform coverage is limited to the enabled supported platforms and their available APIs; API responses can differ from consumer-facing experiences. The monitored sample is subject to the variability described above, and referral identification can be incomplete when a source does not expose a recognizable referrer. Accuracy findings are routed for factual review against approved evidence, while professional compliance advice remains the responsibility of qualified reviewers.
