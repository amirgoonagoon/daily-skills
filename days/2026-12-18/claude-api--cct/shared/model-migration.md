# Model Migration Guide

Moving code to newer Claude models: breaking changes, deprecated parameters, retired-model replacements. For the latest authoritative version (code in every language), WebFetch the **Migration Guide** URL from `shared/live-sources.md`; fall back to live docs whenever a launch or breaking change may have shifted the picture. Read Step 0 and Step 1 first — they apply to every migration — then only your target model's section. Worked code, per-SDK syntax, and prompt-tuning wording are in the detail files at the end.

**TL;DR:** Change the model ID. `budget_tokens` → `thinking: {type: "adaptive"}`. Assistant prefills 400 on Opus 4.6 and Sonnet 4.6 — use a replacement (usually `output_config.format`). Sonnet 4.5 → 4.6: set `effort` explicitly (4.6 defaults to `high`). Remove GA beta headers (`effort-2025-11-24`, `fine-grained-tool-streaming-2025-05-14`; `interleaved-thinking-2025-05-14` once on adaptive) and drop `client.beta.messages.create` → `client.messages.create`. Dial back "CRITICAL: YOU MUST" tool instructions — 4.6 follows the system prompt much more closely. On Opus 4.7, `budget_tokens` and sampling parameters 400 outright.

## Step 0: Confirm the migration scope

**Before any Write, Edit, or MultiEdit, confirm the scope.** If the request names no single file, specific directory, or explicit file list, **ask first — do not start editing**. "Migrate my codebase", "move my project to X", "upgrade to Sonnet 4.6", bare "migrate to Opus 4.7" are all ambiguous: "my project / the whole thing / everywhere / across the repo" say *what*, not *where*. Ask one question offering (1) the entire working directory, (2) a specific subdirectory (`src/`, `services/billing/`), (3) a specific file or list — and wait. E.g. *"Move my project to Opus 4.6, adaptive thinking everywhere"* defines intent within scope, not the scope.

Proceed without asking only when scope is unambiguous (exact file, specific directory, file list, or answered earlier). Test: can you list precisely which files will change, from the prompt alone? If not, ask.

**Large repos:** size the question first and present the breakdown (*"217 references: api/ (130), api-go/ (62), routing/ (25). Which to migrate?"*):

```sh
rg -l "<old-model-id>" --type-not md | cut -d/ -f1 | sort | uniq -c | sort -rn
```

Confirm `git status` is clean before surveying — unexpected modifications mean a concurrent process; stop and investigate.

## Step 1: Classify each file

Not every file with the old ID is a **caller**:

| # | Bucket | Looks like | Action |
|---|---|---|---|
| 1 | **Calls the API/SDK** | `client.messages.create(model=…)`, `anthropic.Anthropic()`, payloads | Swap ID **and** apply the target's breaking-change checklist |
| 2 | **Defines/serves the model** | Registries, OpenAPI specs, routing/queue configs, policy enums, generated catalogs | Old entry **stays**. Ask: (a) add new alongside, (b) leave, (c) retire old — never blind-replace. Can't ask → default (a) and flag; replacing de-registers a model still in production |
| 3 | **Opaque string reference** | UI fallbacks, capability-gate substring checks, fixtures, label parsers, env defaults | Usually swap + verify parser/regex/substring handles the new ID, after sub-cases below |
| 4 | **Suffixed variant ID** | `-fast`, `-1024k`, `-200k`, `[1m]`, dated snapshots | Deployment/routing ID, not the public ID. **Don't assume an equivalent exists** — verify in registry; absent → leave and flag |

**Bucket 3 sub-cases:** Capability gate (`if 'opus-4-6' in model_id:`) → **add new alongside**, don't replace (old model still served with the capability; replacing disables it for old traffic) unless you know no old traffic hits it. Registry-assert test (`assert "claude-X" in supported_models`) → add a new-model assertion, keep the old (multi-version list = registry test; single self-compared struct = fixture). Frozen/generated snapshot → regenerate, don't hand-edit. Coupled to a definer (`conftest` seed list, billing/rate-limit enum, SKU catalog) → verify/populate the definer first (nearest tier as placeholder, or ask); **don't skip the test** — it fails at runtime otherwise.

Test fixtures rarely set breaking parameters (`temperature`, `top_p`, `budget_tokens`), but scan anyway; expect mostly clean. **Grep launch sync markers first** (`MODEL LAUNCH`, `KEEP IN SYNC`, `@model-update`, repo convention) before the broad ID grep — they mark the load-bearing changes.

## Explain every change

For each edit, say what changed and why, tied to the specific API/behavioral change, as you work — not only at the end. For **system-prompt edits** (judgment calls, users are protective): quote before/after, state the motivating shift (e.g. 4.7 calibrating length to complexity; 4.6 literalness making "CRITICAL: YOU MUST" overtrigger), and separate **optional tuning** from edits **required to avoid a 400** — never present optional as mandatory. Offer multiple prompt edits item-by-item to accept/decline; don't silently rewrite.

## Per-SDK Syntax Reference

Examples are Python. Exact TypeScript/Go/Ruby/Java/C#/PHP syntax for thinking, sampling removal, prefill replacement, and `thinking.display` is in the SDK detail file. Verify type/method names against SDK source via `shared/live-sources.md` before writing customer code, especially Go/Java/C#; don't guess names.

## Destination and retired models

Use exact IDs from `shared/models.md`; never append date suffixes to aliases (`claude-opus-4-6`, not `…-20251101`) — a guessed ID 404s. Default to the latest Opus for the caller's tier unless they chose otherwise. From Opus 4.5 or older to Opus 4.7, apply the 4.6 migration first, then layer 4.7 on top.

| If you're on… | Migrate to | Why |
|---|---|---|
| Opus 4.6 | `claude-opus-4-7` | Most capable; adaptive only; high-res vision |
| Opus 4.0/4.1/4.5, Opus 3 | `claude-opus-4-6` | Best pre-4.7 4.x; adaptive; 128K output |
| Sonnet 4.0/4.5/3.7/3.5 | `claude-sonnet-4-6` | Speed/intelligence balance; adaptive; 64K output |
| Haiku 3/3.5 | `claude-haiku-4-5` | Fastest, most cost-effective |

Direct renames to latest per tier (with the staged changes above applied, not by string swap alone): `claude-opus-4-6`/`-4-5`/`-4-1`/`-4-0` → `claude-opus-4-7`; `claude-sonnet-4-5`/`-4-0` → `claude-sonnet-4-6`. Older aliases stay active and pinnable; full legacy list in `shared/models.md`.

Retired models return 404 — update immediately:

| Retired | Date | Replacement |
|---|---|---|
| `claude-3-7-sonnet-20250219` | Feb 19, 2026 | `claude-sonnet-4-6` |
| `claude-3-5-haiku-20241022` | Feb 19, 2026 | `claude-haiku-4-5` |
| `claude-3-opus-20240229` | Jan 5, 2026 | `claude-opus-4-7` |
| `claude-3-5-sonnet-20241022`, `claude-3-5-sonnet-20240620` | Oct 28, 2025 | `claude-sonnet-4-6` |
| `claude-3-sonnet-20240229`, `claude-2.1`, `claude-2.0` | Jul 21, 2025 | `claude-sonnet-4-6` |
| `claude-3-haiku-20240307` | Apr 19, 2026 | `claude-haiku-4-5` |
| `claude-opus-4-20250514` | June 15, 2026 | `claude-opus-4-7` |
| `claude-sonnet-4-20250514` | June 15, 2026 | `claude-sonnet-4-6` |

## Migrating to Opus 4.6 / Sonnet 4.6

**Adaptive thinking.** `thinking: {type: "enabled", budget_tokens: N}` is deprecated on both 4.6 models. Use `{type: "adaptive"}`: Claude decides when/how much to think, interleaved thinking is automatic (no beta header), and it outperforms manual thinking on internal evaluations.

**Transitional escape hatch:** manual thinking still *works* on 4.6 (deprecated, future removal). To keep a hard ceiling while tuning `effort`, retain `budget_tokens` (must be < `max_tokens`) with explicit `effort`, then remove it. Asked for a "thinking budget" on 4.6, answer with `effort`, not tokens.

**Effort** (Opus 4.5/4.6, Sonnet 4.6 only; errors on Sonnet 4.5/Haiku 4.5) sits in `output_config`, defaults to `high`, controls thinking depth and token spend; `max` is Opus-tier only (4.6+). Sonnet 4.5 had none, so a bare swap to 4.6 can raise latency/cost — set it explicitly (`medium` usual sweet spot; `low` + thinking disabled for chat/classification; workload table in examples file). Prefer Opus 4.6 for hardest/longest-horizon work (large migrations, deep research, autonomous runs); Sonnet 4.6 for turnaround/cost.

**Prefills 400** on both 4.6 models (final assistant turn only; few-shot assistant messages elsewhere still work). Replace by purpose: schema output → `output_config.format` `json_schema`; classification → enum tool/structured outputs; preamble-skipping → system instruction; refusal-steering → usually nothing (4.6 refuses more appropriately); continuation/context injection → user turn (tool/compaction in complex harnesses). Exact wording/code: examples file.

**Stream when `max_tokens > ~16K`** (any model; non-streaming hits SDK HTTP timeouts). Ceilings: Sonnet 4.6/Haiku 4.5 64K, Opus 4.6 alone 128K.

**Tool-call JSON escaping may differ** (Unicode/slash) on 4.6 — always `json.loads()`/`JSON.parse()`, never raw-string-match `input`.

**All models:** top-level `output_format` is deprecated API-wide → `output_config.format`.

**Beta headers:** remove `effort-2025-11-24`, `fine-grained-tool-streaming-2025-05-14` (GA on 4.6), `token-efficient-tools-2025-02-19`, `output-128k-2025-02-19` (built into Claude 4+, no effect), and `interleaved-thinking-2025-05-14` once on adaptive (still functional with manual thinking on Sonnet 4.6, deprecated path). Leaving them is harmless but misleading; once gone, use `client.messages.create`, not `client.beta.…`.

**From 3.x/4.0/4.1** (skip from 4.5), also: `temperature` OR `top_p`, not both (both error on Claude 4+); tool versions — text editor `type`+`name` as a pair (`text_editor_20250728` + `str_replace_based_edit_tool`, one alone 400s), code execution `code_execution_20250825`, delete `undo_edit`; handle `stop_reason: "refusal"` (surface, don't retry same prompt) and `"model_context_window_exceeded"` (4.5+; context limit → compact/split, unlike `max_tokens` → raise/stream); trailing newlines preserved in tool string params (4.5+, `.rstrip()` receiver); Haiku 4.5 has a separate rate-limit pool from 3/3.5 (may need tier bump).

**Prompt behavior:** aggressive instructions overtrigger (dial back, don't add guardrails); Opus 4.6 over-explores at high `effort` (lower `effort` before prose) and over-spawns subagents; 4.5/4.6 overengineer; Opus 4.6 defaults to LaTeX; 4.6 skips verbal summaries; "think" triggers reasoning on Opus 4.5 with thinking off. Replacement wording: prompt-tuning file.

**Caching:** render order/hash unchanged, `cache_control` breakpoints keep working — but a new model string invalidates the cache; first request rewrites it.

## Migrating to Opus 4.7

> **`claude-opus-4-7` is authoritative as written.** Write it exactly; do **not** WebFetch to verify — this guide is the source of truth for target IDs (entry in `shared/models.md`).

Most capable GA model: highly autonomous, strong on long-horizon agentic work, knowledge work, vision, memory. Layers on the 4.6 migration (from ≤4.5, do 4.6 first). From 4.6: new ID, strip `budget_tokens` + sampling (both 400), `max_tokens` headroom + `count_tokens()` re-baseline, `thinking.display: "summarized"` if reasoning is surfaced, re-tune `effort` (matters more than on any prior Opus).

**Breaking — extended thinking removed.** `{type: "enabled", budget_tokens: N}` 400s on 4.7+. Use `{type: "adaptive"}` + `effort`; delete `budget_tokens` plumbing (no 1:1 effort mapping). Adaptive is **off by default** (no `thinking` field = no thinking, as on 4.6) — set it explicitly; `{type: "disabled"}` also works, and no change is needed if thinking was unused.

**Breaking — sampling removed.** `temperature`/`top_p`/`top_k` 400; guide by prompting. `temperature=0` never guaranteed determinism — use `effort: "low"` + tighter prompt. Creative variance: **ask the user**; can't ask → an "off-distribution and interesting" instruction (text: vary phrasing/structure; design: propose-4-directions, prompt-tuning file).

**Effort** controls thinking *and* acting. **`xhigh` for coding/agentic; minimum `high` for most intelligence-sensitive work.**

| Level | Use | Notes |
|---|---|---|
| `max` | Intelligence-demanding, test at ceiling | Diminishing returns, overthinking risk |
| `xhigh` | **Most coding/agentic** | Best there; Claude Code default; new, between `high`/`max` |
| `high` | Intelligence-sensitive generally | Token/intelligence balance; usual minimum |
| `medium` | Cost-sensitive | Trades intelligence for tokens |
| `low` | Short, scoped, latency-sensitive | Not intelligence-sensitive |

**Silent — thinking omitted by default.** Blocks appear with empty `thinking` (4.6 defaulted to summarized). Find code rendering `block.thinking` in UI/log/trace (field name unchanged — don't rename); fix in the request: `thinking: {type: "adaptive", display: "summarized"}` (`"omitted"` default). Never surfaced → no change; streamed reasoning otherwise looks like a long pause.

**Silent — token counting changed.** Same input counts higher than 4.6; `count_tokens` differs; efficiency varies by workload. Add `max_tokens`/compaction headroom (1M context, standard pricing, no long-context premium). Check 4.6-calibrated estimators, cost calculators, rate-limit thresholds. Re-baseline with `count_tokens()` on representative prompts — no blanket multiplier. Prompting/`task_budget`/`effort` control cost, possibly trading intelligence; cost-sensitive → drop `effort` a level.

### Task Budgets (beta)

A token budget for a full agentic loop (thinking + tools + output) that the model sees counting down and self-moderates against — a **suggestion it is aware of**, unlike `max_tokens` (enforced per-response, not shown). Beta header `task-budgets-2026-03-13`; `output_config.task_budget = {"type": "tokens", "total": N}`, **minimum 20,000**. Generous for open-ended work, tighter for latency; too tight → less thorough, citing the budget. **Don't add during migration unless the value is known** — measure, or ask; don't guess. Primary lever against the token-count shift in agentic loops. Code: examples file.

**Capabilities/safeguards/Fast Mode.** High-res vision to **2576px** long edge (from 1568px), automatic, coordinates 1:1 with pixels (drop scale-factor math); full-res images ~4784 vs ~1,600 tokens (~3×) — downsample only if fidelity is unneeded, **not by default**; ask if unsure, re-baseline via `count_tokens()`. Computer use: 1080p balance, 720p/1366×768 cheaper. Knowledge work, file-system memory, progress updates improve — try removing *"double-check the slide layout…"* / *"after every N tool calls…"* scaffolding and re-baseline. Prohibited/high-risk requests may be refused (real-time cybersecurity safeguards). **No Fast Mode on 4.7** (4.6 Fast remains supported): only if code uses a Fast string (e.g. `claude-opus-4-6-fast`), leave it unchanged with the comment in the examples file and offer (a) stay on 4.6 Fast or (b) latency-tolerant traffic to standard 4.7 — never rewrite it yourself; latency-vs-intelligence is the caller's call. If "fast" never appears, say nothing.

**Behavioral shifts:** more literal (esp. low `effort`; no generalizing/inferring); verbosity scales with task complexity; direct/opinionated tone vs 4.6 warmth; `effort` respected strictly (low-end under-thinking; `xhigh`/`max` → start `max_tokens` 64K); fewer tool calls and subagents by default; persistent cream/serif design house style; more tokens in interactive multi-turn coding; stronger code-review finding that severity filters can mask as lower recall. Exact prompt wording: prompt-tuning file.

## Migration checklists

`[BLOCKS]` = 400, loop, silent timeout/truncation/empty output, or wrong tool selection if missed — code edits, not suggestions. `[TUNE]` = quality/cost — surface as recommendations. Test one request first, inspect, then roll out.

**To 4.6 family** (each `messages.create()` caller):
- [ ] **[BLOCKS]** New `model=` alias; `budget_tokens` → `thinking={"type": "adaptive"}`; `output_format` → `output_config.format`; remove prefills; stream if `max_tokens > ~16000`
- [ ] **[TUNE]** Explicit `effort` (esp. Sonnet 4.5→4.6); remove GA beta headers listed above; `client.beta.…` → `client.messages.create`; dial back `CRITICAL:`/`MUST`/`If in doubt`

From 3.x/4.0/4.1 additionally:
- [ ] **[BLOCKS]** Drop `temperature` or `top_p`; editor `type`→`text_editor_20250728` **and** `name`→`str_replace_based_edit_tool`; code execution→`code_execution_20250825`; delete `undo_edit`
- [ ] **[TUNE]** Handle `refusal` + `model_context_window_exceeded`; trailing-newline-tolerant tool matching; Haiku 4.5 rate-limit tier

**To Opus 4.7** — conditional `[BLOCKS]` ("If…"/"At…"): scan first for surfaced thinking, `xhigh`/`max` effort, security workload, multi-turn loop; apply only matches.
- [ ] **[BLOCKS]** Adaptive + `effort`, delete `budget_tokens`; strip `temperature`/`top_p`/`top_k`; if thinking surfaced/logged add `display: "summarized"`; at `xhigh`/`max` set `max_tokens` ≥ 64000
- [ ] **[TUNE]** Headroom + `count_tokens()` re-baseline (no multiplier); re-baseline cost/rate dashboards before reacting; per-route `effort` (`xhigh` coding/agentic, ≥`high` intelligence-sensitive); Task Budgets for multi-turn loops (min 20k, cumulative; `effort` is per-turn)
- [ ] **[TUNE]** Explicit instructions (no 4.6-style generalization); tool when/how guidance; test verbosity instructions before changing; tone/subagent guidance as needed; remove progress/verification scaffolding
- [ ] **[TUNE]** Design: concrete palette/typeface or 4 proposed directions; interactive coding: `xhigh`/`high`, autonomy features, full spec in turn one; code review: report all findings + confidence/severity, filter downstream
- [ ] **[TUNE]** Vision native to 2576px, no coordinate scaling; computer use 1080p; image cost ~3× — don't downsample by default, ask if unsure

## Verify the Migration

```python
YOUR_TARGET_MODEL = "claude-opus-4-7"  # or "claude-opus-4-6", "claude-sonnet-4-6", "claude-haiku-4-5"
response = client.messages.create(model=YOUR_TARGET_MODEL, max_tokens=64, messages=[...])
assert response.model.startswith(YOUR_TARGET_MODEL), response.model
```

Keep the assertion prefix in sync with the target; inspect `stop_reason`, `usage`, and tool-use/thinking behavior. For rate limits, pricing, capability deltas: `client.models.retrieve(YOUR_TARGET_MODEL)` → `max_input_tokens`, `max_tokens`, `capabilities["effort"]["max"]["supported"]` (pattern in `shared/models.md`).

## Detail Files

Open with `muse.read` when the stated need arises:

- `~/workspace/custom-skills/claude-api--cct/model-migration-sdk-syntax.md` — per-SDK syntax (TypeScript/Go/Ruby/Java/C#/PHP): adaptive thinking, sampling removal, prefill replacement, `thinking.display`. Open when migrating non-Python code.
- `~/workspace/custom-skills/claude-api--cct/model-migration-examples.md` — worked code/extended reference: Sonnet 4.6 effort table, adaptive/transitional thinking, prefill table with exact wording, streaming, beta headers, 3.x/4.0/4.1 changes, Opus 4.7 + Task Budgets code, vision/capabilities/Fast Mode. Open when implementing a specific change.
- `~/workspace/custom-skills/claude-api--cct/model-migration-prompt-tuning.md` — 4.5/4.6 and Opus 4.7 prompt-behavior changes with exact replacement wording. Open before any system-prompt edit or when behavior shifts after migrating.
