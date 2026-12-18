# Cost Optimization - Cutting Spend per Completed Task

> **Via `/claude-api cost-optimize`:** execute in order, don't summarize back - presenting profile, ranked plan, and findings IS execution. Step 0 → Step 4's profile and changes. Open detail files as steps arrive.

Optimize **cost per completed task, not per token**: a pricier model finishing in fewer turns can be cheaper; a failing cheap model bills tokens, retry, and downstream costs. Read cost and quality together.

Order is load-bearing. **Free wins** - caching, input hygiene (incl. prompt audit), loop/output hygiene, batch - cut cost without quality loss; first, caching permanently. **Tradeoffs** - budgets, effort, model, multi-model - trade intelligence for cost; last. `prompt-audit` (`shared/prompt-audit.md`) covers prompts/skills/tool descriptions alone; this pass runs it as a §2.2 sub-lever. With an eval: hillclimb, one change at a time, keep/revert (Step 3).

Measured expectations are directional (Anthropic's published runs, Sources); per-model figures change per release and live there - a fetched page beats any figure here. Preserved thinking governs valid history edits (§2.1); cost-guide/cookbook prune recipes ignore it.

## Step 0: Scope, quality bar, baseline

Establish all three (request/repository, then user), atop the report (baseline may read "pending Step 1"). Interactive by design: missing context or real-money steps go through the user, never assumed or one-shot.

1. **Scope**: named files/directories, else every Claude API call site (builders, loops, batch jobs). Separate distinct traffic classes (interactive vs nightly): profile, ranking, and validation run per class; blended "cost per task" means nothing. Establish **platform** too (1P Anthropic API, Claude Platform on AWS, Bedrock, Vertex, Foundry) - availability filters the levers.
2. **Quality bar**: find the eval/tests/outcome checks. None? Say so prominently - savings can't be told from regressions - but don't stop: free wins are still proposable, every tradeoff is marked "needs an eval before applying", and ask what check the user can provide. An eval validates only its traffic class; uncovered paths get the same marking. Manual review gates free wins, never clears a tradeoff.
3. **Baseline cost per task**, cheapest honest number first:
   - *From history, free*: Admin usage/cost reports (dollars from reports, per-task denominator from user/app logs) or the app's logged `usage` rolled up per task, not per request - four counts at own rates: input, cache writes (1.25x 5-minute, 2x 1-hour), cache reads (model-varying fraction), output. Take values from the fetched pricing page, not memory.
   - *Paid run*: eval, or representative replay without one. State expected cost ("estimated - pending Step 1" acceptable first), get approval. Declined: code/Console estimate, labeled, continue.

**Fetch before you size** - this gates every rate and figure. Before any dollar amount, multiplier, or published figure enters report or code, WebFetch **Pricing** and **Cost Optimization** from `shared/live-sources.md` in one turn. If a history/`system`/`tools`-editing lever (§2.2, §2.3, model switch) is shortlisted, also fetch Preserved thinking (§2.1) before proposing its diff. Record pages fetched and dates; cite the page beside each figure. Remembered rates are not a source (fallbacks: profiling detail). Sanity-check estimates against any known monthly bill - divergence usually means multi-turn history growth a single-turn estimate missed.

## Step 1: Profile where the tokens go

Measure if access allows, else read code; workload shape decides what pays. Open the profiling detail now (endpoints, caveats, checklist, ceiling arithmetic).

- **Measure (preferred)**: Admin API Usage/Cost reports - report reads, no tokens. They give cache hit rate, batch share, input/output balance, spend by model/key/workspace. Verify the footprint plausibly matches the audited code: reports are org-wide and a shared key blends projects, making per-project and post-cutover reads unattributable. On mismatch, reconcile, scope queries where possible, recommend per-project keys/workspaces; effort follows audited scope, not org blend.
- **Ask for app usage logs** (before ranking on estimates): a representative day of `response.usage` makes hit rate, I/O split, and thinking spend measured at zero API cost and sets the ranking tier. Sum `usage.iterations` where server-side steps (e.g. compaction) itemize there. No logging? Adding it is a free-win diff; proceed on the code estimate.
- **Estimate from code** what reports can't show: prefix size/dynamic interpolation, inlined reference material, tool-schema weight, loop depth/accumulation, full-size media, output length/`max_tokens`, model/effort and whether swept (unset thinking defaults are hidden output cost; default effort varies by model), cache breakpoints/meters, latency tolerance, premium modifiers, refusal share. Defaults, parameter support, and platform availability change per release - read SKILL.md → Thinking & Effort, `shared/models.md`, `shared/platform-availability.md`, or the live Models API; never assume or encode them here.

**Rank**, quoting ceilings only in the unit the data supports:

| Data | Quote as |
|---|---|
| Admin API report | **Dollar range**, labeled `measured` |
| Usage logs or reported bill only | **% of current bill** (the claim); dollars only as "(~ $Y at your reported $X/mo)" |
| Neither | **Relative buckets** (largest/medium/small or order-of-magnitude), no figures |

Drop platform-unsupported levers before sizing (`shared/platform-availability.md` governs; 1P ≠ Bedrock/Vertex/Foundry/AWS) and list them skipped with the reason. Size from spend components: caching only on shared byte-stable input (unique payload never caches - a mostly-payload or well-cached workload's ceiling is honestly small); batch at 50% of no-wait standard-tier spend, segmented first; input hygiene on removable reference/tool/media share; effort/model as a range from published curves. Overlapping ceilings (cache the document vs delete it) are mutually exclusive: compute unconditionally, rank, deflate for overlap with levers above, never sum past the bill.

Present the shortlist with evidence, labeled **ranked by savings ceiling, not application order** (§2 numbering is the sequence), saying where it stops: small-fraction or validation-unworthy ceilings earn no eval cycle. Most levers won't fit (table: tradeoffs detail); an empty shortlist - "nothing here is worth changing" - is success. Expectations are planning numbers; Step 3 measurements are results.

## Step 2: Work the levers in order

Free wins apply directly only if edits were asked (bare subcommand = propose). Tradeoffs (§2.6+) carry measured quality cost, apply only on explicit acceptance. Model-exercising runs spend real money: approval each, or once as a Step 3 budget. Confirm multipliers on Pricing before sizing; cache-read rate (model-varying) is unquoted.

### 2.1 Prompt caching - first, and it stays on

Each turn resends the growing conversation (40 turns send turn one 40 times; cost ~square of turns). Caching reprices the cached part to a small fraction of base input - largest lever Anthropic measured, several-fold off agent loops at high hit rates. Design/placement: `shared/prompt-caching.md`, no improvised markers. Breakers, append-only forms, diagnostics, probe: free-wins detail, opened before any diff.

- **Explicit breakpoints** when many independent conversations share a static prefix or layers change at different rates; automatic caching amortizes only within one conversation. Robust shape: explicit static prefix + top-level automatic tail.
- **1-hour TTL** when loops wait on humans: writes 2x vs 1.25x, pays only via prevented misses, loses on gaps over an hour. Judge by start-to-start gap distribution (generation counts), not average; `max_tokens: 0` keep-alive can beat it for pauses well under an hour.
- **Breakers**: dynamic content above a breakpoint; changing `thinking`/top-level `effort`; structured-output format changes; `speed`/model switches (per-model caches); mid-task budget changes; context-editing passes; dropped thinking blocks. Append-only forms keep the prefix (mid-conversation system message, `tool_addition`/`tool_removal`, `clear_at` reminder). Make wanted model/effort changes where cache already breaks: first request after compaction, or between conversations.
- **Preserved thinking**: on checked models, editing `system`/`tools`/earlier messages breaks earlier reasoning and cache alike - keep `system`/`tools` fixed per session, `messages` append-only (`cache_control`/`effort`/`max_tokens`/`tool_choice` are outside the check). Moving content out of `system`/`tools` still edits in-flight conversations: send them stored bytes, new bytes to new conversations; if the harness can't, report one cold miss and, where enforced, rejection until thinking blocks drop. Which models/accounts are checked: `https://platform.claude.com/docs/en/build-with-claude/preserved-thinking.md`, never this guide; harness fixes go to `preserved-thinking-migration` (`shared/preserved-thinking-migration.md`).
- **Verify from usage**, re-verify after every prompt-assembly change: warmed loop `cache_read_input_tokens` dominates `input_tokens`; `cache_creation_input_tokens` ≈ one turn, not the conversation (bar: Cost Optimization page). Else hunt the breaker - unless input is mostly unique payload or misses are concurrent-batch artifacts (§2.5). Recheck per-model minimum cacheable prefix after model changes.

### 2.2 Input tokens - progressive disclosure

Send what's needed; fetch the rest. Sub-levers with skip-whens: free-wins detail. Briefly: reference documents behind a tool/skill (skip if most calls consult most of it - cached is cheap); delete system-prompt tool recaps; tool search + `defer_loading` past ~10K schema tokens (overhead below); downscale images/PDFs (images at 1280×720 ≈ ≤1,200 tokens); Files API + code execution for tables/artifacts (skip if nothing to compute); dynamic filtering on fetched pages; programmatic tool calling when intermediates don't matter; narrow accessors over data dumps; token-count gate on unbounded input; `prompt-audit` on the prompt text (skip if small/recently audited - old-model prompts make newer models over-work for no accuracy gain).

Smaller prefix ≠ cheaper task (discovery turns) - validate on the eval. `system`/`tools` edits: new conversations only where possible, else report in-flight cost (restarted cache; invalid thinking on checked models). Up-front `defer_loading` stays valid.

### 2.3 Loop hygiene

Deep loops with bulky accumulating results only; short loops make this pure overhead. Detail: free-wins file.

- **Context editing is a window tool, not savings** - each clear rewrites the cached conversation; measured cost exceeded savings. Trigger high, clear in large batches (`clear_at_least`). On preserved-thinking models it's the safe clear: server-side clearing/compaction aren't edits, client-side trims are.
- **Compaction** pays only in long sessions (~a third off the long measured run, nothing short). Prefer on-demand where offered. Custom `instructions` replaces the default summary prompt - keep task-critical state; summarization is billed (`usage.iterations`).
- **Client-side pruning** at phase boundaries: on preserved-thinking models it invalidates later thinking with no workaround - size results before entry, clear server-side, or use a nothing-earlier summary / drop later thinking. Elsewhere keep the array byte-identical between prunes (one cold miss each).
- **Subagents** absorb bulky self-contained steps, return one line, optionally cheaper model. Skip if the decider needs intermediates; fresh prefix, no parent cache.

### 2.4 Output tokens

- **`max_tokens` is a backstop, not a knob** - invisible to the model; tight caps spent less per attempt but bought proportionally fewer solves. Set 64,000 agentic (up to model max in `shared/models.md` where a cut-off is costly), stream large responses, treat `stop_reason: max_tokens` as failure, not same-cap retry. A target-model value on the Effort page (**Effort Parameter**, `shared/live-sources.md`) replaces 64,000.
- Shorten visible output via exact shape + example. Shorten reasoning via effort (§2.6), not `max_tokens` or unchecked thinking-off (some models 400 on disabled/budgeted `thinking`; SKILL.md → Thinking & Effort). Always-on thinking: effort is the main spend control.
- Stop-sequence sentinel (e.g. `<CANNOT_REVIEW>`) for cannot-proceed, instead of an explanation.

### 2.5 Batch processing

50% off every token incl. cache reads/writes - second-largest free lever (evals/backfills/scheduled). 24-hour async window is expiry, not SLA; user-facing stays synchronous. Single-shot, no tool loop; flattening via pre-fetch is an architecture change (reasoning changes, cache hits best-effort). Not for Managed Agents (**Batch Processing**, `shared/live-sources.md`).

### 2.6 Effort and budgets - first tradeoffs

Capability-for-cost from here; effort scales thinking/tool-call depth within one model. Sweep on the eval, one change at a time. Mechanics/expectations: tradeoffs detail - open before sweeping.

- **Sweep effort before the model** (levels accepted with the sent `thinking` setting only; whole SKILL.md row). Separate session per level - mid-session top-level effort changes invalidate cache and distort comparison. Include a known hard case; scratch/stub replays that mutate state; task-or-two/cents differences are noise - repeat trials. Curves are per-workload and per-model: re-sweep after migration/prompt/workload change, from the new default. Expect flat research/knowledge curves, a real long-coding tradeoff, no automatic high-effort need for hard work (current curves: Cost Optimization page).
- **Re-run failures higher** with a failure signal (tests/checker/validator): all-low + failures-high held/beat all-high pass rate at a little over half the cost, failed attempts counted. Price in checker + doubled failure wall-clock.
- **Show elapsed time / say time matters** when wall-clock matters: sooner, cheaper, small score cost. Append clock as a new message, never rewrite `system`.
- **Task budgets**: model sees and paces to it - the saving budget control. Start at loop p90 tokens, tighten; advisory, so verify adherence. Below-floor rejected, very tight risks refusal-like behavior, mid-task change breaks cache - set once, first request. Beta, not every model (SKILL.md → Task Budgets; `shared/model-migration.md`).
- **Backstops** cap damage, don't save per task: Managed Agents session budget (hard dollar stop), workspace spend limit.

### 2.7 Model selection - last, deliberately

It caps the intelligence ceiling, so it follows levers that don't. Exception: with an eval, `shared/evals/cost-hillclimb.md` walks model × effort early (stronger-at-lower-effort can be the cheap cell); without one, swaps are the riskiest change. Detail: tradeoffs file.

- **Upgrade before step-down**: a generation or two behind its tier, the model string may be cheapest (often new model, lower effort) - not guaranteed; measure. Still a migration: `migrate`, re-audit prompt, re-sweep from new default.
- **Price cost per completed task on own traffic**, larger-at-reduced-effort included; per-token lists don't predict ranking (it flipped by workload). Starting point/comparisons: Cost Optimization page; rates: Pricing. Smallest model: high-volume checkable work, not long loops.
- **Price the tail** (hardest tenth), not the median - cheap-model failures and expensive tasks decide the bill.
- **Step down one notch** per eval pass: sweep effort, `low` passing → drop a tier, confirm target supports sent parameters/effort/`thinking`, reset to tier default, re-sweep. No cheaper tier = lever exhausted; say so. Switch between conversations (cold cache; unreadable old thinking).
- **Two models, two measured shapes only**, validated as architecture: **advisor** (cheap executor + frontier consults - needs wide gap, surviving consult rate, cheap gating signal; benchmark vs more effort/stronger alone first) and **orchestrator** (frontier plans, cheap bulk workers - only with many independent pieces; dependent/single-context work favored coordinator alone at lower effort every time measured).

## Step 3: Apply, measure, keep or revert

Ranking decides inclusion/eval budget; **apply in §2 order**, one diff per lever, vs previous kept config (baseline first only): pass rate + cost/task together. Saves-but-loses-accuracy = revert, record why. Uncovered path: free win cost-only, said so; tradeoff unapplied.

- **One measurement budget**, approved up front with total runs/cost; runs inside need no fresh approval. Live shadow-runs (~double production spend) are separate approvals.
- **No one-case swings**: repeat trials until clear of noise (~50 cases, ≥5 trials/config is the cutover bar; smaller evals OK per lever with repeats). Caching validation needs a warm cache: sequential, measure from request two, or 1.25x writes fake a regression.
- **No outcome check**: free wins cost-only (or proposals), tradeoffs unapplied with published expectations, manual spot-checks gate free wins only; a cost-only effort sweep (outputs side by side, no pass column) is worth offering. State the mode; invent no grader. `response.usage` logging is a free-win diff and the fallback measurement channel. Minimal eval recipe (~20-30 frozen real requests, cheapest judgment, runner, approved cost): tradeoffs detail - offer it so "needs an eval" is a next step.
- Decide locally on eval evidence; shadow the winner pre-cutover, keep the eval after, confirm post-cutover in usage/cost reports where attributable. Plot score vs cost/task; cut over on the Pareto frontier.

## Step 4: Deliverables

1. **Cost profile and plan**: Step 0 assumptions, Step 1 profile, chosen levers + expected effect, skipped + why (so they aren't re-litigated); shortlist labeled by ceiling, not application order.
2. **Changes**: one diff per lever - applied/measured (expected vs measured cost/task, pass held?) where approved; else proposals with expected savings + published quality cost, or "needs an eval". Nothing cleared the floor: "no changes recommended", plainly.

**Report skeleton** (order/columns fixed, rest flexible): Scope / quality bar / baseline / platform / pages fetched with dates · Token profile · Ranked shortlist (`Lever | Type (free win/tradeoff) | Savings ceiling | Data source (measured/usage logs/code estimate)`, ceiling in the supported unit, captioned "ranked by savings ceiling, not application order") · Proposed changes in §2 order, tagged *applied and measured* / *proposed* / *needs an eval* · Levers skipped and why (incl. platform) · Next step / approvals needed.

## Sources

Measured results come from the guide and cookbook; Admin API facts from the Admin docs.

- **Optimizing for cost and intelligence** + **Pricing** (`shared/live-sources.md`): fetched in Step 0; prices always from Pricing, never memory.
- **Cookbook** `https://platform.claude.com/cookbook/cost-optimization-cost-optimization`: runnable worked example; fetch for the full write-up.
- **Usage and Cost Admin API** (`shared/live-sources.md`): fetch linked endpoint pages for full schemas.
- **Preserved thinking** (§2.1): required for any history/`system`/`tools` lever.

## Detail Files

- `shared/cost-optimization-profiling.md` - Admin API, estimate checklist, cache-hit estimation, fetch fallbacks, ceilings. Open at Step 1 / sizing problems, with `muse.read`.
- `shared/cost-optimization-free-wins.md` - §2.1-§2.5 mechanics and skip-whens. Open before proposing any such diff, with `muse.read`.
- `shared/cost-optimization-tradeoffs.md` - §2.6-§2.7 detail, no-eval endgame, minimal eval, workload table. Open before tradeoff/validation work, with `muse.read`.
