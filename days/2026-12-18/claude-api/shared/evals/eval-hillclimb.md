# Hill-Climbing on an Eval

> **If you arrived via `/claude-api hillclimb`:** this is the right file. Execute the steps in order — Steps 0 and 0.5 are hard prerequisites; Steps 1–2 feed the plan sign-off needed before the loop. Don't summarize this guide. Two detail files hold exact schemas, report mechanics, the analyzer prompt, and checklists; open each where a step points to it (see Detail Files).

Iteratively improve a Claude-powered app against a fixed eval: run it, read the failures, change something, run again, until the score stops moving or the budget runs out. The user already has a way to measure; now they want a number moved — usually quality up, just as often cost or latency down while quality holds.

Read actual transcripts, not summary stats; know which change caused which effect; keep a clean record; never tune on scored cases. **The result is the test-set delta versus the starting point** — train improvement is the process. What to change, rounds, and stopping are the user's call: ask, recommendation-forward, Step 2 sign-off as minimum approval.

**Talking to the user:** short, outcome-focused messages — what ran, the score, what's next, a path to open. Don't narrate steps or bookkeeping unless asked; one update per round, detail in `report.html`/`narrative.md`. Decisions go through `AskUserQuestion`: batch ≤4 questions, 2–4 options each, recommendation first labelled "(Recommended)", no "Other" of your own (the tool appends one); headless, one short question at a time.

**Run the eval in the background:** quick parts yourself, then the eval command itself — not an `Agent` — as one `Bash` call, `run_in_background: true`, covering `timeout`; the Step 4 analyzer is the only subagent. Before the first unattended round, show the exact command and ask the user to allow it for the session — that allowlist entry is the security boundary, so one command only, dependencies pinned (lockfile, `npm ci`). The harness gate is merely a change detector (hashes runner, lockfiles, `harness_paths`; exit 2 if changed since `--approve-harness`, which you never pass unattended). Read the loop detail file before the first run.

## Step 0: Confirm there's a runnable eval

Ask: *"Do you have an eval script for this flow — something I can run from the command line that exercises the app against a fixed set of prompts and prints a score?"* If yes, get the command and where per-case results land. Ask whether it retries failed cases and which attempt's grade/transcript/usage is recorded: score strict per attempt (pass only on retry = fail unless the user decides otherwise) and count retries in cost. Confirm it measures the real outcome, not an assumed proxy; if a proxy is used because the real outcome is too expensive per round, say so and run the winner on the real eval at the end.

**Per case, each run must capture the full transcript, `model`, `usage` (input/output/cache), and the grade dict**, transcript and score from the *same* model call. Search the codebase for an existing runner/wrapper persisting these before building anything. Run it once (or use recent results), then **read `shared/evals/eval-audit.md` and run it against the eval** — cases, runner, grader — reporting per its §6. An eval not built by `build-eval` hasn't had these checks; Step 0.5 is the must-pass subset.

No eval: **stop** — climbing without one is editing and hoping. Route to `/claude-api build-eval` (`shared/evals/build-eval.md`) and return with a script and baseline. If the motive is model migration, also read `shared/model-migration.md` for breaking/behavioral shifts.

## Step 0.5: Prove the eval can be climbed

Runnable is not trustworthy; climbing on broken measurement "improves" an artifact and ships nothing. All of these must pass before round 1 (full checklist: `eval-audit.md`):

- **It can detect the win.** At the baseline's actual rep count, show the **noise floor** on the Step 1 target (paired-difference CI half-width at n × R; `eval-audit.md` §5), the **headroom** (ceiling − baseline), and the **smallest improvement they'd act on**. Noise larger than either means no real in-scope win can be shown — say so now; offer more reps, more cases, or a finer metric.
- **The mechanism is wired.** Probe whatever the score depends on (memory store, tool, file) end-to-end through the eval's own path — write/read back, tool present in the list. A null result means check wiring before "the model can't do this." With subagents, confirm model/effort/prompt reach every one and traces capture their turns.
- **The headline recomputes** from raw per-case values in `results.jsonl`, never a manifest aggregate. Mean-vs-sum mixups make phantom breakthroughs; a too-good number is a bug until hand-checked.
- **Grading is fair.** On a handful of lowest baseline cases, read output, judge reasoning, and expected value. Wrong rubric/ground truth: fix and re-grade baseline in place from stored transcripts before round 1. Triage *every* zero baseline case (harness error vs grader verdict, via error field/sidecar); exclude harness errors from the denominator. Gate graders must read the artifact the agent writes, with nothing outside the fixture able to flip them (host repo, pre-seeded files, clock).
- **Serving/retries are honest.** Smoke case: `model` from the *response*, not config (silent substitution invalidates comparisons); retries back off with jitter and are counted. `runner-scaffold.mjs` asserts both; user runners need the check (`eval-audit.md` §2–3).
- **Build variance is measured** when a stochastic step sits between lever and score (prompt *builds* a store/index/corpus, one build per variant, all reps reading it): rep CIs miss build variance, possibly the larger term. Rebuild baseline 2–3 times unchanged, score each — that spread floors any edit (one climb: ~7 points vs rescore ±1.4). Too large: build K times per variant and pool, or move the lever closer to the score.

Choosing an eval/slice, take the most signal per token: mechanism drives the score (disable it — barely drops means tuning won't show), low variance at small reps, and an inspectable mechanism over a black-box delta.

## Step 1: Goal, scope, wiring

**Goal first**, via `AskUserQuestion` listing recorded metrics/perf fields: raise `<headline>` (recommended when new with room), cut cost holding headline within noise, cut latency likewise, or move to `<other model>` and recover the headline. This sets the analyzer's target, the stopping metric, and guardrails (every other metric must not regress outside noise). Cost/latency goals: ensure `cost_usd`/`latency_s` is in `_state.json` `perf_fields`, and record the goal there (e.g. `"goal": {"target": "cost_usd", "direction": "lower", "hold": ["accuracy"]}`) so a resumed session doesn't revert to climbing score.

Then scope: system prompt, skill/instruction file, tool descriptions, model/API parameters (`effort`, `thinking`, `max_tokens`), agent loop/harness, or all — plus what's **off-limits** even if it would help (ask even after "whatever moves it": compliance text, tone, contractual tools). Record both; off-limits is hard. For cost/latency, model/parameters/caching are usually the biggest levers — explicitly in or out. The user names **harness paths** (runner, grader, files the eval executes) into `_state.json.harness_paths`, repo-relative, so unreviewed edits stop the next run.

Skill/instruction target: confirm delivery — appended to the system prompt (isolates content quality) or via real discovery (also tests find-and-use); the runner must match. Free choices: the diagnosis model may be stronger than the tested model, and changes may be a helper script/snippet/worked example, not prose.

## Step 2: Stopping condition and budget

Ask via `AskUserQuestion`, stating one pass as N cases × R reps on `<model>` (~Y minutes): **until plateau** (recommended — target improves < delta for K ≥ 3 consecutive rounds, or a guardrail regresses outside noise), **one round at a time**, or **N rounds**. This is stopping condition and check-in cadence; the loop runs autonomously between check-ins. Delta must exceed the Step 0.5 noise floor.

Cost as the Step 1 goal: read `shared/evals/cost-hillclimb.md` before planning (lever order caching → prompt audit → model × effort staircase → prompt climb on frozen model → down-left re-probe → registered joint confirm; pre-registered gates; cost stopping rules). `shared/cost-optimization.md` is the no-eval checklist. Price a prompt-text candidate itself first — input tokens × requests/case vs predicted saving; some disqualify on paper.

Budget asked or given: present total loop cost (baseline + rounds, `(N + 1) × R × $X`) from real usage/prices/measured wall-clock and get a ceiling — recipe in the loop detail file. Never silently subset the set to fit; if reps/split later exceed the ceiling, say so before proceeding.

**Plan sign-off before touching files** — clear yes on: a **scope table** (will change / won't touch); **who applies changes** (default you apply, user reviews; offer diff yes/no before each run — recommend for customer-facing, legal/medical/regulated, or human-owned content — recorded as `approve_each_round`); and a **short approach paragraph** (fresh analyzer on train traces, one change, full rerun, status table, only above-noise changes, early lever exploration, round cap). Produce it by default.

## Step 3: State, split, baseline

Keep the user's layout if it yields Step 0 per-case data; otherwise `.claude/hillclimb/<flow-name>/` with `_state.json`, `metrics.md`, `narrative.md`, `trajectory/scores.tsv`, and `baseline/`, `v1/`, … (`results.jsonl`, `summary.json`, `traces/<id>_rep<k>.json`; `change.md`/`change.patch` from v1). **The report generator reads this tree directly — names are an exact contract. Open the state/report detail file now** for shapes, cost derivation, and visible artifacts (never filenames alone or base64).

**Split so the analyzer can't overfit the reported number** — it fixes cases it sees; the headline comes from cases it never read:

- **Default train/test.** Train transcripts read each round; test scored every round, never opened by the analyzer, picks the winner, is the headline. Draw **random, stratified by `tags[0]`, never by baseline score** — train's handful-to-couple-dozen failures come from size, not worst-picking (low-score train tunes for the pathological tail and regresses to the mean; train up/test flat is the signature). Train/test means must agree within noise after baseline, else re-draw before round 1. Focusing on failures within train is fine.
- **Small set / cross-case metric** (pairwise, ranking): no split; whole set, lean on reps, few targeted failure transcripts, scores labelled **directional** (iterate-on, not publish).
- **Large (~150+):** optionally a validation slice to pick the winner, test held to the end — usually not worth it.

State the limits: binary pass-rate 95% CI half-width ≈ `1/sqrt(n·reps)` (25×2 ≈ ±14 points, 50×2 ≈ ±10); reps and test size are one dial. Record split IDs exactly as in `baseline/results.jsonl` `prompt_id` (sanitized form if the runner sanitizes), fix once, never change. **Reps:** offer, user picks, no silent default; record "k of N passed". Reps tighten only re-sampled noise — a reused built artifact keeps its build variance.

**Ground truth unreachable, structurally:** grader only — not prompt, tool result, readable file, or fixture; "don't look" is no defense (`cat evals.json`). Split shared prompt+answer files first. Public benchmark + web tools: screen passing transcripts for solution-mirror fetches, consider blocking egress, invalidate such passes.

**Baseline:** unmodified app, full set, chosen reps, into `baseline/`/`_state.json`, with an environment fingerprint (commit, lockfile hash, patches/stubs, disabled tools, model id) re-verified each round; changed fingerprint = re-baseline. If time/environment later separates baseline from a round, gate against a same-day no-change control, not the stale number (drift of a few points is common; stochastic build in between means the control re-runs the build). The control's flip rate also floors any keep gate.

## Step 4: The loop

**Analyze → apply → run → record.** Only train transcripts are ever read; eval set and budget change only via the user.

**Analyze.** Clear next change: skip the analyzer, write `vN/change.md`. Otherwise one **fresh analyzer** gets exact previous-round **train trace paths** (never the whole `traces/` dir), **train rows** of `results.jsonl`/`scores.tsv` (test movement leaks), current artifact, scope/off-limits, and this round's **target** with guardrails; it returns one change, trace-cited → `vN/change.md`. Outer session reads **scores only, never transcripts** — the isolation guarantee. Prompt sketch: loop detail file. Steers: **generalize behavior, not content**; removals name expected regressions; a different lever early is fine.

**Only eval-visible changes get a round.** Below the noise floor, keep/revert is chance (user-named fixes still run — say if expected inside the floor). Fix at the root (rewrite the section, add the rule/capability), not by rewording; effect, not diff length — one fact/tool/`effort` change can be the whole fix. Maximum gain is what cases showing the behavior now lose; if no behavior clears the floor, that's a stall — Step 4.5 now, plus offer reps/cases to lower the floor, don't inflate the change. One hypothesis, one patch, kept/reverted whole — no unrelated bundling (only Step 4.5's breadth pass).

**Apply.** `approve_each_round`: diff + rationale, wait for yes; a no is a reverted round, reason in `change.md`. **De-fluff every round** — cut platitudes and content-free advice ("be careful", "think step by step"). Edit real codebase files; save `vN/change.patch` (new artifact: vs `/dev/null`) and snapshot the post-change artifact into `vN/`. Patch/harness-path details: loop detail file.

**Run** the full set at chosen reps, every round, for comparability. Concurrency maxed to the rate limit if retries back off with jitter (shared quota + hot retries turns others' bursts into your zeros). Write `vN/results.jsonl`, `summary.json`, all traces — the wall is at analyzer hand-off, not disk. Before unattended/expensive/config-lever passes, the three one-case gates in the loop detail file (premise-probe, resolved scope, canary); a grossly different `errors.jsonl` profile vs baseline voids the round.

**Record/report** per the state/report detail file: `_state.json`, status table atop rewritten `narrative.md`, `report.html` regenerated after the runner exits, one-line headline in chat with report path as bare last line. Every recommendation metric on the record before the call; implausible judge jumps are suspicious until hand-checked. Track **mechanism engagement** (memory writes, tool calls, artifacts produced) as its own column: Step 0.5 proved it *can* fire, this proves it *did*. Score moved but engagement didn't = probably noise/harness — investigate before stacking.

Reading a round: train up/test flat = overfit, revert; train down too = revert, don't stack; train down/test up at low reps = noise, keep only on repeat; ties go to the later round.

**Decide.** Budget is a **guide, not a wall** — near it with score climbing or an obvious idea untried, offer extension; consecutive rounds inside noise (intervals overlapping) is a plateau however points drift — Step 4.5 before more content. Tighten intervals by appending reps to variant + baseline and rebuilding, no new directory. Goal plateaued: offer (ask first) retargeting the guardrail/perf field with most untried headroom, no-regression constraint. Stop when nothing has obvious room, or report best and ask; check-in interval hit = report and wait, else loop.

## Step 4.5: Stalled — categorize before grinding

Tell: **2–3 consecutive rounds test hasn't cleared the noise band** despite changes that should help — remaining failures likely grader/harness/structure/variance, not content. Categorize instead (fresh analyzer, train-only): **artifact gap** (keep going), **grader disagreement** (fix, re-grade all variants, check ranking survived), **harness/infra** (fix, exclude errored), **structural** (unreached/recurring/one dimension down — reorganize), **variance** (identical flips ≥ delta — report best, offer reps/target). Full table, **breadth pass**, and **grader drift** checks: loop detail file. No bucket fits = artifact may not be the bottleneck; offer a target change. Counts in `vN/change.md`; tell the user how many failures aren't artifact gaps; dispatch per bucket.

## Step 5: Report and hand back

Codebase to the test winner. Headline: **test delta, baseline vs winner**, from rounds on disk (no split: whole-set, labelled **directional**; three-way: run held-back test on baseline + winner now). Final `narrative.md`: status table, then **Recommended change / Versus baseline / Why trust this / What else was tried**; regenerate `report.html`; short companion text report (PR description or markdown) pointing at it for per-case detail. Checklist in the loop detail file: headline with CIs (within noise of zero — say so, recommend not merging); per-round table flagging only noise-clearing deltas, train/test divergence explicit; applied changes tagged `[REQUIRED]`/`[TUNE]`; failure taxonomy for mixed zeros (per-model before quoting a model gap); second-model check if the artifact serves multiple models; 2–3 before/after transcript pairs; concrete next levers, proactively. Specific *why* per change — "reworded the prompt" earns no merge trust.

Eval/flow uncommitted: offer `build-eval.md` § Make it durable's three-way choice (commit eval / eval + transcripts / don't) with fresh counts; recommend committing the eval — re-baselining on the next model without rebuilding is half the value.

## Failure modes to avoid

- **Touching held-out test** or **leaving ground truth reachable** (internet included, Step 3) — the wall is the result's credibility.
- **Untrustworthy eval** (skip 0.5), **implausible judge jump** unchecked, **unexplained gain** — tie every delta to a mechanism; distrust the rest.
- **Grinding content at a wall** (Step 4.5 instead), **overgeneralizing one case** (behavior not content, scale to case count), **bundling**, **sub-noise changes**, **fluff**, **editing off-limits** content.
- **Averaging refusals in:** failure class per attempt (refusal / harness-or-serving / timeout / genuine), refusal-zeros separate, anomalous-zero scrub pre-registered, raw + scrubbed reported.
- **Platform shifting** (env reuse, batching, defaults): pin runner/dependencies; verify semantics from artifacts.
- **Losing state:** write it every round; a long-lived proposer's handed traces/scores and rationale belong in the flow directory too.
- **Budget as wall/ignored:** recompute spend (`results.jsonl` + billed `errors.jsonl`) each round; ask before exceeding, offer continuation while climbing.

## Detail Files

- `~/workspace/custom-skills/claude-api/shared/evals/eval-hillclimb-state-report.md` — exact layout and `_state.json`/`results.jsonl`/`summary.json`/trace contracts, cost derivation, visible artifacts, status table/`narrative.md`, HTML report and spot-checks, metrics on the record. Open with `muse.read` at Step 3 and Step 4 Record.
- `~/workspace/custom-skills/claude-api/shared/evals/eval-hillclimb-loop-detail.md` — background runner, allowlist/harness gate, headless handling, cost estimation, analyzer prompt, apply/run gates, Step 4.5 bucket table/breadth pass/grader drift, Step 5 checklist. Open with `muse.read` before the first run, at Step 2 budgeting, Step 4 Analyze/Run, Step 4.5, and Step 5.
