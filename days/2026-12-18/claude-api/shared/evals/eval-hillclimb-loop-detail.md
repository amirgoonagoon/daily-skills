# Hill-Climb Loop Detail

Detail for `eval-hillclimb.md`. Open this for: running the eval in the background and the harness-integrity gate (before the first round), estimating total loop cost (Step 2), the analyzer prompt and pre-run gates (Step 4), the stall-categorization table (Step 4.5), and the final report checklist (Step 5).

## Running the eval; allowlist and harness gate

An eval run can take minutes to hours — don't make the user sit through it, and don't wrap it in a subagent. Each round, do the quick parts yourself in the main session (apply the change, write `vN/change.*`), then launch the runner — the eval command itself, not an `Agent` — as **one `Bash` call with `run_in_background: true`** and a `timeout` covering the run (normally at most 7200000 ms; with no `timeout` a background command may be stopped after 30 minutes; if stopped at its limit, re-launch the same command — resume is idempotent). You'll get a completion notification; meanwhile stay available for the user's questions and, when useful, spawn the analyzer subagent (Step 4) — the only subagent this loop uses.

When the runner finishes, **verify on disk before trusting the notification**: `vN/results.jsonl` should have N×R rows and `vN/summary.json` should exist; if rows are short, re-launch the same command (resume is idempotent at (case, rep)). Then regenerate `report.html` (see `eval-hillclimb-state-report.md`), tell the user the score and the path, and pick the next change — via `AskUserQuestion` if the Step 2 cadence has you checking in now, otherwise state it and proceed.

Before the first unattended round, show the user the exact runner command and ask them to allow it for the session, so a permission prompt can't stall a round nobody is watching. Be clear what that allowlist entry is: **the security boundary for the loop** — whatever that command executes runs under their standing approval — so keep it to the one runner command and keep the runner's dependencies pinned (a lockfile, `npm ci`).

The scaffold's harness-integrity gate is a change detector layered on top, not a second boundary: the runner hashes itself, any lockfile beside it or in the directory it is run from, plus `_state.json.harness_paths`, and exits 2 when the hash differs from the one last recorded with `--approve-harness`. So a round that edits a listed harness file — by accident or by an analyzer proposal — stops the next run until the user has seen the diff and said OK. It does not cover `node_modules/`, interpreter or SDK versions, or any file not listed in `harness_paths`, and it cannot stop an agent that can already write anywhere the user can; the allowlist scope is what does that. **Never pass `--approve-harness` from an unattended round; it is the user's to run.**

Headless (`-p` / SDK): there is no conversation to keep free. In a one-shot `-p` run, run the eval in the foreground, because background work is stopped when the run ends; in an SDK session that stays open, launch it in the background exactly as above. When the user asks how a run is going, answer from the runner's own progress line (the scaffold prints `k/N done ... ~Ns left` every 30 s and mirrors it to `vN/progress.txt`) — one line, not a narration.

## Estimating total loop cost (Step 2)

If the user asks what the loop will cost or gives a budget, present the **total loop cost** — baseline plus every planned round — and get a ceiling. Estimate from real numbers, don't guess:

1. From a recent results file (or a small sample run if none exists), sum the `usage` fields across all cases, including judge calls if model-graded.
2. Multiply by per-token prices for the user's provider — the Current Models table in `SKILL.md` is first-party; ask or look up for Bedrock/Vertex/etc. Cached reads are ~10× cheaper than base input. This gives one pass at one rep.
3. Measure wall-clock for that pass — time a real run end-to-end and scale; don't estimate.
4. Add a rough allowance for per-round analysis turns — typically small relative to the eval itself.

Present `(N + 1) × R × $X` and ask what total spend they're comfortable with. If they hesitate, offer the levers: fewer rounds, fewer reps, a cheaper judge model, or trim to the discriminating cases (rank by cross-rep variance from the baseline run, keep the top K, then run the full set on baseline + winner at the end to confirm). Whatever they pick, the default inside the loop is still the **same** set every round; never silently subset it to fit. **The N, R, and case count you present must be what you actually run** — if reps/split later push the total above the approved ceiling, mention it before proceeding (including before the baseline run).

## Analyzer prompt sketch (Step 4)

> Here is the current `<artifact>` we are iterating on. Below are the train-split rows from `results.jsonl` (each case's full `grade` dict) and the corresponding transcripts. **This round's target is `<metric>` (`<higher|lower>` is better); `<guardrail metrics>` must not regress.** The off-limits list is: `<...>`. Find the cases doing worst on `<metric>`, plus a couple doing best for contrast; name the single behavior that most often costs it, and propose **one** concrete change to the artifact as a unified diff; it may touch several places, but every hunk must serve that one behavior. Say how many cases show the behavior and how much `<metric>` it costs across them — a fix can gain no more than that. The noise floor on `<metric>` is about `<±X>`: if a full fix would still land inside it, say so instead of proposing a change; otherwise fix the behavior at its root (rewrite the section that causes it, add the missing rule or capability) rather than rewording a line. For every trace you cite as evidence, **quote the relevant lines verbatim** and append its trace file path (`<vN>/traces/<case_id>_rep<k>.json`) — and, if `report.html` was built by the full viewer, the deep link `report.html#tab=transcript&ex=<case_id>&cmp=<vN>&rrep=<k>` — so the user can open that exact rep with one click. Do not reference test cases.

The analyzer reads however it likes — sort by the target metric, diff low vs high scorers, correlate across metrics, spot cases stuck flat across rounds. When reading `trajectory/scores.tsv` to pick focus cases, filter to **train rows only** — feeding test-row movement into the proposal leaks the held-out signal.

## Apply and run details (Step 4)

`vN/change.patch` is the round's record of what changed, kept so the round can be reverted cleanly (and what the full viewer's diff drawer renders — click a variant row in Summary), so cut it against the user's real source paths, not a scratch copy under `.claude/hillclimb/`, so each hunk reads as an edit they can apply directly to their repo; if iterating on a temporary copy, diff the original file instead. Also snapshot the full post-change artifact — system prompt, skill file, whatever you're iterating on — to `vN/` (e.g. `vN/skill.md`) so each round is inspectable without replaying patches. If the patch touches a path in `_state.json.harness_paths`, the next run will stop for `--approve-harness`: show the user the diff and wait for their OK rather than running unattended.

Three gates before a round's full pass — each costs at most one case, against a pass that costs all of them:

- **Premise-probe config levers.** When the change is a config-surface lever (a model parameter, a tool config, `effort` — anything validated server-side at create or call time) rather than prompt content, run one case first and confirm the lever is accepted — and, where the response exposes it, echoed back. A loud validation error is the cheap outcome; the expensive one is a runner that degrades the config error into retries or scored zeros and runs the full set anyway.
- **Print the resolved scope.** Before the pass, have the runner print what it actually resolved — case count × reps × model × estimated cost — and compare it to the approved plan. A dry run that resolves a different case count than the plan is a stop, not a warning.
- **Canary before an unattended or expensive pass** — run one case and compare its error and latency profile to baseline's; if degraded, hold rather than burn the round.

Infra health per round — retries, timeouts, served-model mismatches — is in `errors.jsonl`; a round whose error profile differs grossly from baseline's is void-and-rerun, not a comparable data point.

## Stall categorization (Step 4.5)

Spawn a fresh analyzer subagent (same train-only isolation as Step 4) to bucket every remaining train-split failure by root cause, reading each transcript far enough to tell which:

| Bucket | Tell | What to do instead of another content round |
|---|---|---|
| **Artifact gap** | Model never had the fact it needed; transcript shows it guessing or searching | This is the loop's home turf — keep going |
| **Grader disagreement** | Model's output looks correct but the grader marks it wrong; or the prompt and the rubric ask for different things | Fix the grader, then re-grade *every* variant in place from stored outputs. Before overwriting, compare old vs new grades — how many cases moved, and did the variant ranking change? If the previous best is still best and its lead over baseline held, keep going. If the ranking flipped or the lead collapsed to noise, prior rounds were tuned to the wrong signal: show the before/after table and propose restarting from baseline. |
| **Harness / infra** | Case errored before the model produced a scorable output — auth failure, timeout, rate-limit, env setup. Some harnesses *score* the failure instead of erroring it: zero-scored cases whose transcripts carry infra markers (retries exhausted, stall ceilings, empty outputs) belong here too | Fix the harness; exclude errored cases from the denominator until then. For scored-in zeros, decide the handling rule before comparing scores |
| **Structural** | The content exists in the artifact but the model didn't reach it; or the same review finding recurs across rounds; or one dimension (a language, a provider) underperforms regardless of which feature you target | Reorganize — consolidate duplicated facts into one table, split a monolith file, fix the routing — rather than adding more of the unreached content |
| **Variance** | Pass↔fail flips between identical-code runs are as large as the round-over-round delta | You're at the noise floor on this lever. Report best-so-far; offer to raise reps or change target |

Two patterns this surfaces that the per-round analyzer can't:

- **The long tail.** The analyzer's "single behavior that most often costs the grade" is worst-bucket-first and never reaches a tail of many small buckets each costing one or two cases. If categorization shows a dozen dimensions each contributing ≤2 failures and none have artifact coverage, a one-shot **breadth pass** — draft minimal coverage for every uncovered dimension in parallel, apply all at once — covers more ground in one round than the serial loop will in ten. This deliberately breaks one-change-per-round: the dimensions are independent, the question is coverage not attribution, and no single one would move the score enough to measure alone.
- **Mid-run grader drift.** Step 0.5 proved the eval trustworthy at the start. A rubric subtly wrong for one feature, or a canonical answer gone stale, won't show up as an implausible jump — it shows up as a feature that won't move no matter what content you add. When one bucket resists three rounds of content that looks correct, re-read its rubric before writing round four — and if you change it, re-grade everything, quantify the shift, and decide with the user whether existing rounds still stand.

## Final report checklist (Step 5)

Rewrite `narrative.md` one last time as the final status table (kept on top) followed by the four-part exec summary — **Recommended change**, **Versus baseline**, **Why trust this**, **What else was tried** — then regenerate `report.html` one last time (full or lite); it is the artifact you point the user at for per-case detail. In parallel, produce a short text report (in the user's PR description if they want a PR, or a markdown file otherwise) — a **companion** to `report.html`, not a replacement, so point at it for transcripts (full viewer) or trace files (lite) and per-case detail rather than duplicating them inline. It covers:

- **Headline:** test score at baseline -> test score at the winning round, each with a confidence interval, and the delta. This is the result. Train improvement is supporting detail, not the claim. **If the test delta is within noise of zero — CIs overlap, or a paired test over cases isn't significant — say so plainly and recommend not merging.** An honest "this didn't move the needle, here's what I'd try with more budget" beats a dressed-up marginal gain.
- **Per-round table:** round, one-line description of the change, train score, test score, and guardrail columns with baseline ratios. Flag only deltas that clear noise; suppress or grey out the ones that don't. The train vs test columns side by side are the generalization-gap trajectory — if they diverge round over round, say so explicitly.
- The changes actually applied to the codebase right now, each with its one-sentence "why" from `change.md`, tagged **`[REQUIRED]`** (fixes something broken — e.g. a parameter that errors on the target model) or **`[TUNE]`** (a judgment call that improved the score but that the user could reasonably decline). This lets the user accept the diff selectively.
- **A failure taxonomy, when zeros have mixed causes:** how many failures were refusals, harness or serving errors, and timeouts, versus genuine capability misses — a single rate hides it. When the loop compared models, classify failures per model before quoting a gap: a failure mode only one model triggers (say, a tool-calling convention the harness rejects from that model) is a harness bug confounding the comparison, not a capability difference; report the gap with and without those attempts.
- **A second-model check, if the artifact will serve more than one model:** re-run the winner once on the other model(s) before recommending it, and report per-model numbers — failures are model-dependent, and a win measured on one model doesn't transfer by default.
- **Two or three before/after transcript pairs** — the same prompt under baseline and under the winning version, side by side — so the user can see the quality change rather than taking the number on faith. Pick cases illustrating the behavior the changes targeted.
- **What you'd try next.** Proactively list concrete levers still on the table — "`effort=medium` looked promising on latency but I didn't re-tune the prompt for it; the `summarize` tool description is still vague; judge could move to a cheaper model" — rather than waiting for the user to ask whether there's more. Include anything that seemed to need a bigger change than the target allowed.

## Detail Files

- `~/workspace/custom-skills/claude-api/shared/evals/eval-hillclimb.md` — the main hill-climb guide (Steps 0–5) this file details. Open with `muse.read` to return to the loop.
- `~/workspace/custom-skills/claude-api/shared/evals/eval-hillclimb-state-report.md` — exact layout/schemas, visible artifacts, status table/`narrative.md`, HTML report, metrics on the record. Open with `muse.read` at Step 3 and Step 4 Record.
