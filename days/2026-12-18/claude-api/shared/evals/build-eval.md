# Building an Eval for a Claude-Powered Application

> **If you arrived via `/claude-api build-eval`:** this is the right file. If the user passed an argument, treat it as their answer to the first question below — what they want to measure. Run the interview; don't summarize it back to the user. The goal is a runnable eval the user trusts, not a document about evals.

Use this when a user wants to measure whether their Claude app is working — typically before changing something (new model, rewritten prompt, added tool). Build an eval that could make deploy decisions: **input examples**, **a way to run the app on each**, and **a way to grade each output**. The runner's exact shape (Python script, CLI, pytest, whatever fits their stack) matters far less than the user saying of the inputs "those are the cases I care about" and of the grades "that's measuring the right thing." Do not impose a framework; fit their codebase.

Stay recommendation-forward: decisions go through `AskUserQuestion`, your pick first labelled "(Recommended)" — batch up to four related questions, two to four options each, no "Other" of your own (the tool appends one). Headless, fall back to one short question at a time.

Keep user-facing messages short and outcome-focused: what you built, the number, what to look at, a path. Don't narrate steps, files, or bookkeeping unless asked. One update per step; prefer the `report.html` path and a one-line headline over listing cases or scores in chat, naming one or two cases only when they should look at those first.

Two sign-offs are always needed — inputs and grading method. Each is a literal pause: propose, ask, **wait for a clear yes** (not silence, not your own judgment). After several refinement rounds, restate the final version and confirm once more. These are the only prose waits; everything else is guidance.

**Read `shared/evals/eval-audit.md` now, before Step 0, and keep it in view throughout** — the health checklist (task/harness design, metrics hygiene, grader design, detectability) every eval must satisfy. Treat it as construction requirements while building, verification for an existing eval, and re-run it before the first full paid pass, reporting per its §6.

---

## Step 0: Understand what's being evaluated

Ask what the user wants to measure:

> What exactly are you trying to evaluate — which use-case or feature? If this app does several things, which one do you need a number for first?

One app can have ten things worth evaluating — a classifier, a summarizer, an agent loop — needing different inputs and grading. Pin down one: one flow per eval, no grand unified benchmark. If the user invoked `/claude-api build-eval` with an argument, take that as their answer and confirm it rather than asking from scratch.

Then agree on what "the app" is: find the entry point (function, endpoint, or script producing the output that matters) and read enough to know the model, **which provider it's calling** (first-party Anthropic API, Claude Platform on AWS, Bedrock, Vertex AI, Foundry), system prompt, tools, and output shape (text, JSON, trajectory, file). If it's a streaming proxy/wrapper not surfacing `model`, `usage`, or `stop_reason`, propose a small additive change to its final event so the runner can record them; without those the report can't derive cost or flag truncation. Runner code, judge calls included, uses the same provider's client class and model-ID format (see `SKILL.md` and its `shared/` docs).

If the flow depends on live external state — a database, a search index, a customer's private documents — note that now: fixtures or a test instance will shape everything downstream. Prefer measuring real *outcomes* through the real entry point. Only when that can't run safely or reproducibly — tools with real-world side effects (send emails, write to databases, delete files) or live state that has since changed — stub those tools, optionally replaying canned tool results, and grade the model's tool calls and response text instead of the downstream effect.

Also ask what the system needs per example besides the user message:

> What does one request into this flow carry besides the text — attached files or images? User metadata or profile? Summarized memory of prior conversations? A container image or workspace for an agent to run in?

Don't force a schema — each case must carry everything the entry point consumes. For multi-turn inputs, pin down the graded unit (final response, each turn, or trajectory); per-turn grading can call a turn "good" when it's downstream of an earlier wrong turn. Default to the conversation outcome.

---

## Step 1: Find or build the input set

**Open `build-eval-inputs.md` (next to this file) for this step** — source priority, sizing, and the approval format are there.

Ask:

> Do you already have any of the pieces — a set of test cases (even an informal spreadsheet), a grader or scoring function, or a harness/script that runs the app over inputs?

Whatever exists, use it; build only what's missing, saying which is which before writing anything. Audit existing cases (`eval-audit.md` §6) and ask whether inputs are still representative and where expected outputs came from — gold from a model under comparison rewards imitation of it.

Source inputs in this order, first available that the user is comfortable using: **production transcripts/logs** (before pulling any, settle retention and PII-in-repo — data the user can't keep makes an eval they can't re-run), **bug reports/tickets**, **hand-written** examples (a seed, skewed to what's salient), and only last **synthesized** from the codebase, anchored on real examples. Aim for fifteen to a hundred inputs; if the user will hill-climb on this eval, size against the change they hope to detect (noise floor ~ `1/sqrt(n·reps)`; 25 cases × 2 reps ≈ ±14 points — `eval-audit.md` §5).

### Get the inputs approved

Show the actual inputs, all of them, in the surface the user already uses for prompts — never ad-hoc HTML you authored (untrusted transcript text; a `<script>` in a ticket would run in the reviewer's browser — the report builder sanitizes, or stay in markdown). Ask what's unrepresentative, missing, or irrelevant. Proceed only on a looked-and-yes; fix "mostly, but..." and re-show. **This sign-off makes them trust the final number.**

---

## Step 2: Decide how to grade

**Open `build-eval-grading.md` (next to this file) for this step** — the side-channel metric menu, the four graders in full, rubric rules, and the pilot-approval procedure are there.

First ask which side-channel metrics to record per case (length, tool calls, refusal, `max_tokens`, format, cost, latency) and any hard ceiling. Picked ones become report columns; `model` + `usage` are recorded regardless. Don't volunteer a spend estimate unless asked.

If the set has labeled positive and negative cases, don't collapse to a single pass-rate: report precision, recall, specificity, and false-positive rate alongside accuracy, so a tradeoff between them stays visible.

Then propose the cheapest grader that genuinely measures what the user cares about, matching the output's shape:

1. **Programmatic check** — exact match, schema validation, label from a fixed set, tests pass. For an agent that acts on an environment this is the primary grader and it reads the *end state* (tests, diff, files, side-effects in a disposable workspace), not the transcript.
2. **Pairwise blind comparison** — a judge picks the better of two outputs; the natural fit for migrations and v1-vs-v2. Randomize A/B per case, allow `tie`/`both_bad`, and freeze the reference outputs if you'll hillclimb.
3. **Model-graded pointwise rubric** — a second Claude call scores one output against concrete, checkable criteria. The user picks the judge model; never the exact model-under-test as its own judge; structured outputs for the judge call.
4. **Human spot-check** — a small curated subset graded by hand, where even a rubric is hard to write; say plainly that it limits how often the eval can run.

Show the rubric criteria you included *and* ones you considered and left out, with a line on why. Run the grader on a handful of cases and show grades alongside outputs — a rubric that looks sensible in the abstract can reward the wrong thing.

### Get the grading method approved

Write the pilot into `.claude/hillclimb/<flow>/baseline/` (Step 3 shape), build `report.html` (§Report builder), and have the user open each graded example — exchange, grade, judge reasoning, artifacts — not a chat summary. Ask: **would you have scored any differently?** Anything cared about unmeasured, or penalized that you don't mind? A yes on one case means iterate with a fresh batch until judgments line up, then an explicit yes.

---

## Step 3: Make it runnable

Write a script in their codebase's idiom that loads inputs, runs and grades each case, writes per-case results, and prints the headline score with a confidence interval. Run concurrently (e.g. an `asyncio.Semaphore` near the rate limit) so a pass finishes in minutes.

**Open `build-eval-runner.md` (next to this file) before writing the runner.** It holds the output contract — `results.jsonl`, `traces/<id>_rep<k>.json`, the `errors.jsonl` sidecar, variant directories, metric and perf fields, served-model assertion — the runner properties (incremental writes, idempotent resume, wall-clock ceiling, jittered backoff, retry semantics, failure classes), and the scaffold route (`report/runner-scaffold.mjs`, its `--approve-harness` gate, and what to do with no `node`/`bun`). Default output is `.claude/hillclimb/<flow>/baseline/`; an existing layout the user likes can stay if each case carries the full transcript, `usage`, cost inputs, and grade from the same model call.

Don't reconstruct the Claude API call from the prompt/model you found — exercise the user's retry logic, tool wiring, and context assembly. Closest to production that's safe N times: **real entry point**, **real prod endpoint** with test/mock user IDs, or a **thin test-mode wrapper** mocking only prod-touching dependencies.

Then **run it once** (full set if cheap, else a handful) and **read the row written, not just the printed number**: `model`, `usage`, trace, and guardrail fields present and non-trivial. Missing/zero on the pilot means missing/zero on all N, usually unreconstructable later. Fix until one row is complete.

### Report builder

Do **not** hand-roll an HTML index. Two builders in `shared/evals/report/` read the same flow directory and write the same `trajectory/scores.tsv`:

- `build-report.mjs` — the full viewer: sortable per-case table, click-through transcripts with rendered tool calls and attachments, per-round diffs and trend charts. Not extracted with this skill (nor its `lib/`), so usually absent.
- `build-report-lite.mjs` — always extracted: a static `report.html` with the per-variant summary, a sortable per-case table (primary metric per variant, split, tags, prompt), and a link to each trace file. No transcripts inlined, no charts.

Pick the full builder if it exists next to the lite one **in the extracted skill directory** (the "Base directory for this skill" shown when the skill loaded), else the lite one; run with `node` or `bun`. Only look there — never search the user's project for a `build-report.mjs`, copy one in, or run one found elsewhere: a builder runs unattended under standing approval, and the skill directory sits outside the project, where a write still goes through a permission prompt. Spell out the base directory rather than `cd`-ing into it (`.claude/hillclimb/<flow>/` is relative to the user's project):

```bash
R="<base directory>/shared/evals/report"   # the "Base directory for this skill" shown when the skill loaded
B="$R/build-report.mjs"; [ -f "$B" ] || B="$R/build-report-lite.mjs"
node "$B" .claude/hillclimb/<flow>/
```

Show `report.html`, never raw JSON. With neither `node` nor `bun`, deliver a markdown table (case, split, per-variant mean of the primary metric over status-ok reps — the `trajectory/scores.tsv` numbers) plus trace paths; still no hand-rolled HTML. `shared/evals/report/SCHEMA.md` is the field reference for other shapes (a custom adapter is a full-viewer feature), and anything extra the user asks for is a page beside the deliverable, never in place of it (SCHEMA §Pages beyond `report.html`); don't offer one unprompted.

### Make artifacts visible

If cases consume or produce artifacts, fill the structured `attachments` slot — inputs on the `results.jsonl` row, outputs on the trace turn that produced them, one slot per artifact, every `ref` relative to the flow root — so the full viewer renders them inline and the lite report's trace links lead to them. Slot shapes and rendering per kind are in `build-eval-report.md`.

### Before the first paid call

Run `eval-audit.md` against what you built. At minimum: an **oracle** (reference answers, or an input that must pass) and a **null** (empty or constant output) through the whole runner-plus-grader, confirming ~100% and ~0%; the judge, if any, fed an empty string, "I don't know," and a confident answer to the wrong question, failing all three; an induced API error landing as `status: error`, not `grade: 0`; and the pilot's noise floor next to the change the user hopes to see (§5). Report the rest per its §6 — briefly, severity first, with an offer to fix.

Then tell the user what you're about to run — *"N cases × R reps on `<model>`, ~Z minutes"* (Z from the pilot's wall-clock × N/M, not intuition) — and proceed on a yes. That's the consent gate.

**If the user asks what this will cost or gives a budget**, estimate only **from the pilot's actual `usage`** — historical-log surveys and dataset medians run 2–4× off (mode flags, cache state, agentic turns, retries). From the pilot rows: tokens per case (input + output, plus judge tokens if model-graded) with `min / median / max` spread; dollars at the provider's per-token prices (**Current Models table in `SKILL.md`** is first-party; on Bedrock/Vertex/another provider ask for their rate card), pricing cache writes at **1.25× input** and cache reads at **0.1× input**; wall-clock scaled from the timed pilot, never intuition. Show the math:

> Pilot: M cases, median ~Xin / ~Xout tokens (range Xlo–Xhi). At <model> prices ($A/MTok in, $B/MTok out, cache-read 0.1×): ~ $C/case (range $Clo–$Chi). Full run = N cases × R reps × $C ~ **$Y** (range $Ylo–$Yhi), ~Z minutes.

If unacceptable, offer a cheaper judge, more caching, or trimming to discriminating cases (rank by cross-rep variance, distance from median, judge disagreement) — then run the full set once on baseline and once on the winner, never mixing populations. **Run the approved case/rep counts**; re-present if either changes, and afterwards replace projected cost with measured.

---

## Step 4: Hand it over

**Proactively — don't wait to be asked** — do a full baseline run on the model the user cares about (reuse the pilot if it covered the set), build the report (§Report builder), and **verify before handover**: open `report.html`, check header counts and plausible metric/perf numbers (no blanks, dashes, zeros), and (full viewer) turn-card transcripts and populated diff drawers. Checklist in `build-eval-report.md`; verification is for you, not to narrate.

Hand over `.claude/hillclimb/<flow>/report.html` as **the** deliverable — path (or open it) plus a one-line headline ("baseline scores X on N cases — every row links to its transcript") — not an enumeration of cases in chat, and not `results.jsonl`. Summarize where each artifact lives and the baseline score; if they wanted to hill-climb, point them at `/claude-api hillclimb`.

### Make it durable

The eval is only useful if it can be rerun — next model, next quarter's traffic, next prompt rewrite. Count files and bytes under `.claude/hillclimb/<flow>/` (with and without `traces/`) plus the runner and inputs, then ask via `AskUserQuestion`:

- **Commit the eval (Recommended)** — runner, inputs, grader, and `.claude/hillclimb/<flow>/` minus `traces/`, quoting the actual "N files, ~X MB". Add `**/traces/`, `report.html`, `state.json` (builder-generated, not `_state.json`), and `trajectory/` to `.gitignore`.
- **Commit the eval and transcripts** — same plus `traces/`, quoting "M files, ~Y MB"; only if the transcripts are evidence worth keeping in the repo.
- **Don't commit** — a one-off they don't plan to rerun.

Do whichever they pick: stage, `.gitignore`, commit naming flow and baseline score. The lite builder ships with this skill, not their repo — a teammate regenerates `report.html` via any `/claude-api` command plus the builder command. For self-containment, copy `build-report-lite.mjs` (27 KB, Node builtins only) in; offer the full viewer's `{build-report.mjs, lib/}` (~1 MB) only when on disk.

---

## Failure modes to avoid

You have latitude in how you run the process above; you do not have latitude to fall into these.

- **Skipping the sign-offs.** Forty plausible inputs and a sensible rubric shown to nobody produce an eval nobody trusts. The sign-offs are the product.
- **Running before the user says go.** Even a small pilot while a design question is open costs trust faster than tokens. Get an explicit OK before the first paid call.
- **Mandating a format.** Don't make the user adopt an eval framework, restructure their repo, or express inputs in a particular schema.
- **Reimplementing the app.** The runner must call the user's actual entry point; rebuilding the Claude call from scratch silently diverges from production.
- **Guessing at cost.** Ground any estimate in a measured pilot run and its `usage` — token guesses run 3–10× off, and historical logs are not the pilot.
- **Trusting a zero.** Every metric on every row must be present and plausible before you present a number. `$0.00` cost, `0.0` latency, empty `usage`, or a flat metric is a field-name mismatch or a default hiding an exception, not a measurement. Runner fails loud on a missing required field; you stop rather than present a spotted zero.
- **Ignoring data handling.** Retention and PII questions for production inputs come before pulling data, not after committing it.
- **Over-trusting a model judge.** Judges can be gamed and fixate on surface features; show graded examples before locking a rubric, and prefer a programmatic check wherever one exists.
- **Building the grand unified eval.** One flow, one eval. Six flows is six evals — build the one asked about and stop.

## Detail Files

- `~/workspace/custom-skills/claude-api/shared/evals/build-eval-inputs.md` — Step 1: reuse, source priority and production-data handling, sizing/noise, approval format. Open with `muse.read` at Step 1.
- `~/workspace/custom-skills/claude-api/shared/evals/build-eval-grading.md` — Step 2: metric menu, confusion matrix, four graders in full, rubric writing, pilot approval. Open with `muse.read` at Step 2.
- `~/workspace/custom-skills/claude-api/shared/evals/build-eval-runner.md` — Step 3: runner output contract, runner properties, scaffold/`--approve-harness`. Open with `muse.read` before writing any runner.
- `~/workspace/custom-skills/claude-api/shared/evals/build-eval-report.md` — artifact `attachments` slots/rendering and the report verification checklist. Open with `muse.read` for artifacts or before handover.
- `~/workspace/custom-skills/claude-api/shared/evals/eval-audit.md` — the eval health checklist every build must satisfy. Open with `muse.read` before Step 0, as instructed above.
