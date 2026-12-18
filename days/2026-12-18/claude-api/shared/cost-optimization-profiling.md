# Cost Optimization — Profiling and Ranking Detail

Detail for `shared/cost-optimization.md` Steps 0–1. Open it when measuring or estimating the token profile, sizing ceilings, or handling a fetch/platform problem. Rates and measured figures still come from the live pages named in the main guide; nothing here freezes them.

## Fetch failures

The main guide's fetch-before-you-size gate applies first. If a fetch fails, say so in the report. For rates, with Admin API access derive effective realized rates by dividing cost-report amounts by the usage report's matching token counts (same model, same token type); otherwise ask the user for current rates. For measured expectations, size in relative buckets with no figures. Only if none of that is available and the user still wants a number may one appear, labeled "unverified - from memory" every place it appears. Remembered rates or figures, for any model, are not otherwise a source.

For counting tokens in prompts and files, see `shared/token-counting.md` (`count_tokens` returns the count without running inference).

## Measure it — Usage and Cost Admin API (preferred)

An **Admin API key** (`sk-ant-admin01-...`) is a different key type from the standard API key and is not available for individual accounts; creation and scopes are in the Admin API docs, reachable from the **Usage and Cost Admin API** URL in `shared/live-sources.md`. These are report reads, not model calls — they consume no tokens. Full parameters and response schemas are at that URL.

- **Token profile**: `GET /v1/organizations/usage_report/messages` with `group_by[]=model` and `bucket_width=1d`. The default page is 7 daily buckets; raise `limit`, up to 31. `group_by` dimensions also include `api_key_id`, `workspace_id`, `service_tier`, and `context_window`, among others. Each result splits into `uncached_input_tokens`, `cache_read_input_tokens`, `cache_creation.ephemeral_5m_input_tokens` / `ephemeral_1h_input_tokens`, and `output_tokens`.
- **Dollar profile**: `GET /v1/organizations/cost_report` (daily granularity, USD as decimal strings in cents) with `group_by[]=description`. Description-grouped results carry structured `model`, `cost_type`, `token_type`, and `service_tier` fields, so `token_type` makes the cache split readable directly in dollars. Code execution appears under a `Code Execution Usage` description. Priority Tier costs are not in this endpoint; track them through the usage endpoint's `service_tier` dimension.
- Data appears within about 5 minutes of a request completing; poll at most once per minute for sustained use.
- **Platform caveats**: Claude Enterprise (claude.ai) organizations use the Analytics API instead. The endpoints are not currently available on Claude Platform on AWS — there, ask the user to read totals off the Console's Usage and Cost pages and relay them. That page does not list Amazon Bedrock, Google Cloud, or Microsoft Foundry traffic: if the code targets one of those, do not assume these reports cover it. Ask whether a Console organization and Admin key exist for that traffic; otherwise profile from the application's logged `usage` objects or the platform's own billing view.

The measured profile answers directly: the real cache hit rate (`cache_read_input_tokens` against uncached input), how much traffic already rides the batch tier, the input/output balance, and where spend concentrates by model, key, and workspace.

**Check that the measured footprint plausibly matches the audited code** (same models, believable order of magnitude). The report covers the whole organization, and a key shared across projects blends their traffic, making per-project reads — including Step 3's post-cutover confirmation — unattributable. On a mismatch, reconcile against the code estimate, scope usage-report queries by `api_key_ids[]` / `workspace_ids[]` where the separation exists (the cost report takes neither filter; it segments only by workspace, via `group_by`), and recommend per-project keys or workspaces as a measurement prerequisite where it doesn't. Optimization effort follows the audited scope's spend, not the org blend.

## Estimate it from the code

Use this without Admin API access (no Admin key, a Claude Enterprise organization, Claude Platform on AWS — whose feature availability `shared/claude-platform-on-aws.md` covers — or another cloud platform these reports do not cover), and even with it, for structural facts no usage report shows. Read the request-building code for:

- **Prefix**: system prompt and tool-schema size; anything dynamic (timestamps, request IDs) interpolated into them?
- **Reference material**: documentation or a manual inlined into every request?
- **Tools**: schema tokens, and does every request need every tool?
- **Loop**: turns deep, and do bulky tool results accumulate across them?
- **Dynamic workflows** (Managed Agents): does the agent start workflow runs? The plan it writes starts the run's agents, which spend tokens; read it before changing the agent's prompt. Reading it is a paid model call, so it needs the user's approval first; see `shared/managed-agents-multiagent.md` § Dynamic workflows → Reading the plan the agent wrote.
- **Media**: images, PDFs, or large files entering context at full size?
- **Output**: visible-response length, and `max_tokens`.
- **Model and effort**: which model and effort, and was either swept against an eval? Look up what the model does when both are omitted (SKILL.md → Thinking & Effort): an unset default that runs thinking is a hidden output-token line item, and because default effort differs by model, an unset `effort` can run a level higher or lower after a model change. Note whether the model is a generation or two behind the current one in its tier — moving up is a lever (§2.7).
- **Caching**: existing `cache_control` breakpoints, and what `cache_read_input_tokens` / `cache_creation_input_tokens` show in practice.
- **Latency tolerance**: a user waiting on every response, or can some work batch?
- **Price modifiers**: any `speed`, `inference_geo`, or other parameter billed at a premium (rates: the Pricing URL in `shared/live-sources.md`)? If a meaningful share of responses end in `stop_reason: "refusal"`, size that as its own line item — some refusals are billed (`shared/model-migration.md` → `refusal` stop reason). Token counts alone show neither.

Per-model defaults, parameter support, and per-platform feature availability change across releases. For any "what happens when `thinking`/`effort` is omitted", "does this model accept `effort`", "what levels does it support", or "is this feature available on Bedrock/Vertex/Foundry" question, read SKILL.md → Thinking & Effort, `shared/models.md`, or `shared/platform-availability.md` (or the live Models API) — never assume, and never encode the answer in this guide.

## The app's own usage logs, and estimating cache hit rate

Before ranking on estimates, ask whether the application already logs `response.usage` per request, and if so for a representative day's worth. That turns cache hit rate, the input/output split, and thinking-token spend into measurements at zero API cost and decides which ranking tier applies. Two fields sharpen it where present: `usage.output_tokens_details.thinking_tokens` meters thinking spend directly, and a request that runs a server-side step such as compaction itemizes that step under `usage.iterations` — sum the iterations rather than reading the top-level counts alone.

Without usage data, estimate cache hit rate from request timestamps by simulating the TTL walk: sort timestamps, count a hit whenever the gap to the previous request is <= TTL (reads refresh the entry), and run it for each cache TTL the platform offers (see `shared/prompt-caching.md`). The difference between durations is the longer-TTL lever's ceiling on the user's real traffic. If only aggregate volume is known, approximate with Poisson arrivals: hit rate ~ `1 - e^(-lambda·TTL)`, lambda in requests per second. Either beats comparing average gap to TTL, which ignores burstiness.

## Sizing each ceiling

Size from the measured (or estimated) spend components and the measured expectations in Step 2, quantified on the fetched Cost Optimization page; if that fetch failed, carry the ceiling as a relative bucket.

- **Caching**: spend on input that is shared and byte-stable across requests — the would-be prefix — re-billed at the in-use model's cache-read rate, a fraction of base input that differs by model (Pricing URL in `shared/live-sources.md`; `shared/prompt-caching.md` § API reference carries the break-even arithmetic). Blend measured `uncached_input_tokens` with the code profile: unique per-request payload can never cache, so on a mostly-payload (or already well-cached) workload this ceiling is honestly small. Sanity-bound it against the published agent-loop range — a several-fold reduction at high hit rates; current figures on the Cost Optimization page.
- **Batch**: 50% of spend on standard-tier traffic no one is waiting on. The model-grouped profile cannot see that split — segment first: group by `service_tier` for what already batches, use a finer `bucket_width` to spot scheduled spikes, and ask the user which traffic can wait.
- **Input hygiene**: the share of input spend going to reference material, tool schemas, or oversized media that the §2.2 levers would remove or defer.
- **Effort/model**: the published tradeoff curves (Cost Optimization page) applied to the biggest spend concentrations, carried as a range because the quality cost is unknown until the eval runs.
