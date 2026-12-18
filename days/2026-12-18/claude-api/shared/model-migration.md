# Model Migration Guide

> **If you arrived via `/claude-api migrate`:** this is the right file. Execute the steps below in order - do not summarize them back to the user. Start with Step 0 (confirm scope) before touching any file.

How to move existing code to newer Claude models: breaking changes, deprecated parameters, and replacements for retired models. This file holds what applies to every migration - scope, classification, target selection, verification - and routes to one detail file per target. Read Step 0 and Step 1 first, then only your chain's files.

For the latest, authoritative version (with code samples in every supported language), WebFetch the **Migration Guide** URL from `shared/live-sources.md`. Use this guide as the consolidated, skill-resident reference; fall back to the live docs whenever a model launch or breaking change may have shifted the picture. Model IDs in this guide and its detail files are authoritative as written - write them exactly, do not WebFetch to verify them, and do not append date suffixes to aliases (`claude-opus-4-6`, not `claude-opus-4-6-20251101`). Guessing an ID will 404. The full model list is in `shared/models.md`.

**Migrations layer.** Each target's detail file is written against its immediate predecessor. Coming from further back, apply each version's file in order up to the target, honoring the exceptions the later file states (for example, Claude Sonnet 5.5 replaces parts of the Claude Sonnet 5 file, and Claude Opus 5.5 removes Claude Opus 5's thinking-disabled route). The chains are in the destination table below.

**The recurring shape:** swap the model ID; replace `budget_tokens` with adaptive thinking plus `output_config.effort` (deprecated on 4.6, a 400 from Opus 4.7 / Sonnet 5 / Haiku 5.5 on); remove last-assistant-turn prefills (400 from 4.6 on); strip non-default sampling parameters where the target rejects them; on newer models expect thinking on by default and `thinking.display` defaulting to `"omitted"`, so size `max_tokens` for thinking plus reply and read blocks by `type`; handle `stop_reason: "refusal"` before reading `content` where the target runs classifiers; re-tune prompts and `effort` per target. Your target's detail file says exactly which of these bite.

---

## Step 0: Confirm the migration scope

**Before any Write, Edit, or MultiEdit call, confirm the scope.** If the user's request does not explicitly name a single file, a specific directory, or an explicit file list, **ask first - do not start editing**. This is non-negotiable: even imperative-sounding requests like "migrate my codebase", "move my project to X", "upgrade to Sonnet 4.6", or bare "migrate to Opus 4.7" leave the scope ambiguous and require a clarifying question. Phrases like "my project", "my code", "my codebase", "the whole thing", "everywhere", or "across the repo" are **ambiguous, not directive** - they tell you *what* to do but not *where*. Ask before doing.

Offer the common scopes explicitly and wait for the answer before touching any file:

1. The entire working directory
2. A specific subdirectory (e.g. `src/`, `app/`, `services/billing/`)
3. A specific file or a list of files

Surface this as a single clarifying question so the user can answer in one turn. **Proceed without asking only when the scope is already unambiguous** - the user named an exact file ("migrate `extract.py` to Sonnet 4.6"), pointed at a specific directory ("migrate everything under `services/billing/` to Opus 4.6"), listed specific files ("update `a.py` and `b.py`"), or already answered the scope question in an earlier turn. If you can answer the question "which files is this change going to touch?" with a precise list from the prompt alone, proceed. If not, ask.

**Worked example.** If the user says *"Move my project to Opus 4.6. I want adaptive thinking everywhere it makes sense."* you do not know whether "my project" means the whole working directory, just `src/`, just the production code, or something else - the `everywhere` makes the intent clear (update every call site *within scope*) but the scope itself is still not defined. Do not start editing. Respond with:

> Before I start editing, can you confirm the scope? I can migrate:
> 1. Every `.py` file in the working directory
> 2. Just the files under `src/` (production code)
> 3. A specific subdirectory or list of files you name
>
> Which one?

Then wait for the answer. The same applies to *"Migrate to Opus 4.7"* and bare *"Help me upgrade to Sonnet 4.6"* - ask before editing.

**Sizing the scope question (large repos).** Before asking, get a per-directory count so the user can pick concretely:

```sh
rg -l "<old-model-id>" --type-not md | cut -d/ -f1 | sort | uniq -c | sort -rn
```

Present the breakdown in your scope question (e.g. *"Found 217 references across 3 directories: api/ (130), api-go/ (62), routing/ (25). Which to migrate?"*). Also confirm `git status` is clean before surveying - unexpected modifications mean a concurrent process; stop and investigate before proceeding.

---

## Step 1: Classify each file

Not every file that contains the old model ID is a **caller** of the API. Before editing, classify each file into one of these buckets - the right action differs:

| # | Bucket | What it looks like | Action |
|---|---|---|---|
| 1 | **Calls the API/SDK** | `client.messages.create(model=...)`, `anthropic.Anthropic()`, request payloads | Swap the model ID **and** apply the breaking-change checklist for the target version (detail file below). |
| 2 | **Defines or serves the model** | Model registries, OpenAPI specs, routing/queue configs, model-policy enums, generated catalogs | The old entry **stays** (the model is still served). Ask whether to (a) add the new model alongside, (b) leave alone, or (c) retire the old model - never blind-replace. **If you can't ask, default to (a): add the new model alongside and flag it** - replacing would de-register a model that's still in production. |
| 3 | **References the ID as an opaque string** | UI fallback constants, capability-gate substring checks, generic test fixtures, label parsers, env defaults | Usually swap the string and verify any parser/regex/substring match handles the new ID - but check the sub-cases below first. |
| 4 | **Suffixed variant ID** | `claude-<model>-<suffix>` like `-fast`, `-1024k`, `-200k`, `[1m]`, dated snapshots | These are deployment/routing identifiers, not the public model ID. **Do not assume a new-model equivalent exists.** Verify in the registry first; if absent, leave the string alone and flag it. **Exception: `-fast` strings (e.g. `claude-opus-4-6-fast`) are handled by the Fast Mode section in `model-migration-opus-4-7.md`**, which rewrites them to Claude Opus 5.5 plus `speed="fast"` and the `fast-mode-2026-02-01` beta rather than leaving them in place. |

**Bucket 3 sub-cases - before swapping a string reference, check:**

- **Capability gate** (e.g. `if 'opus-4-6' in model_id:` enables a feature) -> **add the new ID alongside**, don't replace. The old model is still served and still has the capability, so replacing would silently disable the feature for any old-model traffic that still flows through. If you know no old-model traffic will hit this gate (single-caller codebase fully migrating), replacing is fine; if unsure, add alongside.
- **Registry-assert test** (e.g. `assert "claude-X" in supported_models`, `test_X_has_N_clusters`) -> **add an assertion for the new model alongside; keep the old one.** The old model is still served, so its assertion stays valid - but the registry should also include the new model, so assert that too. Heuristic: if the test references multiple model versions in a list, it's a registry test; if one model in a struct compared only to itself, it's a generic fixture.
- **Frozen / generated snapshot** -> **regenerate**, don't hand-edit.
- **Coupled to a definer** (e.g. an integration test that passes model authorization via a shared `conftest` seed list, or asserts on a billing-tier / rate-limit-group enum or a generated SKU/pricing catalog) -> **verify the definer has a new-model entry first.** If not, add a seed entry (reusing the nearest existing tier as a placeholder); if you can't confidently do that, ask the user how to populate the definer. **Do not skip the test.** Swapping without populating the definer will make the test fail at runtime.

When migrating tests specifically: breaking parameters (`temperature`, `top_p`, `budget_tokens`) are usually absent - test fixtures rarely set sampling params on placeholder models. The breaking-change scan is still required, but expect mostly clean results.

**Find intentionally-flagged sync points first.** Many codebases tag spots that must change at every model launch with comment markers like `MODEL LAUNCH`, `KEEP IN SYNC`, `@model-update`, or similar. Grep for whatever convention the repo uses *before* the broad model-ID grep - those markers point at the load-bearing changes.

---

## Explain every change you make

**For each edit, tell the user what you changed and why**, tied to the specific API or behavioral change, as you work - not just at the end. Be especially explicit about **system-prompt edits** (judgment calls, not hard requirements): quote before and after, state the behavioral shift, and separate **optional tuning** from code edits **required to avoid a 400**. Never present an optional prompt change as mandatory; offer several prompt edits as a list the user can accept or decline item-by-item.

Each detail file's checklist tags items the same way: **`[BLOCKS]`** items cause a 400, truncation, or silent failure if missed - apply them as code edits; **`[TUNE]`** items are quality/cost adjustments to surface as recommendations. Conditional `[BLOCKS]` items ("If...", "At...") apply only where the file matches the condition - scan for the condition first.

---

## Before you migrate

1. **Confirm the target model ID** from the table below / `shared/models.md`, exactly as written.
2. **Check which features the code uses**, then read the matching detail file: `budget_tokens` thinking; assistant-turn prefills; top-level `output_format` (deprecated API-wide - move to `output_config.format`); sampling parameters; forced `tool_choice`; computer-use tool version; `thinking: {type: "disabled"}` routes; code that reads `content[0]` or surfaces thinking text; history-editing harnesses (preserved thinking, from Claude Fable 5.1 on); beta headers that have gone GA (`effort-2025-11-24`, `fine-grained-tool-streaming-2025-05-14`, `interleaved-thinking-2025-05-14` - remove and drop back from `client.beta.messages.create` to `client.messages.create` once on adaptive thinking); system prompts with `CRITICAL` / `MUST` / `If in doubt, use X` language, which overtrigger on 4.6 and later.
3. **Stream for `max_tokens > ~16K` on any model** - non-streaming requests hit SDK HTTP timeouts above that. The streamable ceiling is 128K for every current model except Haiku 4.5, which caps at 64K.
4. **Test on a single request first.** Run one call against the new model, inspect the response, then roll out. Changing the model string invalidates the existing prompt cache - the first request on the new model writes it fresh, though `cache_control` breakpoints keep working.

Examples in the detail files are Python. The same fields exist in every official SDK (Stainless generates all 7 from one OpenAPI spec); `model-migration-sdk-syntax.md` translates the common edits, and type/method names for typed SDKs must be verified against the SDK source, not guessed.

**Platforms.** On **Claude in Amazon Bedrock** (`AnthropicBedrockMantle` and equivalents), every breaking change applies unchanged but IDs carry an `anthropic.` prefix (`anthropic.claude-opus-5-5`) - never a bare `claude-*` ID - and the `code_execution_*` tool-version item and Task Budgets are skipped (not offered there). Full ID table and the legacy `InvokeModel`/`Converse` boundary: legacy detail file; per-feature availability: `shared/platform-availability.md`. On **Claude Platform on AWS** (`AnthropicAWS` and equivalents), IDs are bare, everything applies, nothing is skipped. Google Cloud / Foundry differ per feature; detail files flag what affects migration (notably computer use, fallbacks).

---

## Destination models (recommended targets)

Default to the latest Opus (Claude Opus 5.5) for the caller's tier unless they explicitly chose otherwise. The Sonnet target is Claude Sonnet 5.5 (`claude-sonnet-5-5`) and the Haiku target is Claude Haiku 5.5 (`claude-haiku-5-5`). **Claude Fable 5.1 is never the default upgrade** - migrate there only when the user explicitly chose it; for "upgrade to the latest model", the target is `claude-opus-5-5`.

| If you're on... | Migrate to | Apply, in order |
|---|---|---|
| Claude Mythos Preview (`claude-mythos-preview`) | `claude-mythos-5-1` (Project Glasswing) or `claude-fable-5-1` (GA) | Fable 5.1 file, then from-Fable-5 and Fable behavior files |
| Claude Fable 5 (`claude-fable-5`) | `claude-fable-5-1` | From-Fable-5 file, then Fable behavior file |
| Claude Mythos 5 (`claude-mythos-5`) | `claude-mythos-5-1` | From-Fable-5 file, then Fable behavior file (§ Claude Mythos 5.1) |
| Claude Opus 5 (`claude-opus-5`) | `claude-opus-5-5` | Opus 5.5 file |
| Opus 4.8 | `claude-opus-5-5` | Opus 5 file, then Opus 5.5 file (which replaces Opus 5's thinking-disabled route and `computer_20251124`) |
| Opus 4.7 | `claude-opus-5-5` | Opus 4.8 file, then Opus 5, then Opus 5.5 |
| Opus 4.6 | `claude-opus-5-5` | Opus 4.7 file, Opus 4.8 file, then Opus 5, then Opus 5.5 |
| Opus 4.0 / 4.1 / 4.5 / Opus 3 | `claude-opus-5-5` | Legacy 4.6 file, then 4.7, 4.8, Opus 5, Opus 5.5 |
| Claude Sonnet 5 (`claude-sonnet-5`) | `claude-sonnet-5-5` | Sonnet 5.5 file |
| Sonnet 4.6 | `claude-sonnet-5-5` | Sonnet 5 file, then Sonnet 5.5 file (which replaces its thinking-disabled route, Bedrock forced `tool_choice`, `computer_20251124`, and effort advice) |
| Sonnet 4.0 / 4.5 / 3.7 / 3.5 | `claude-sonnet-5-5` | Legacy 4.6 file, then Sonnet 5, then Sonnet 5.5 |
| Claude Haiku 4.5 (`claude-haiku-4-5`) | `claude-haiku-5-5` | Haiku 5.5 file |
| Haiku 3 / 3.5 | `claude-haiku-5-5` | Legacy file (§ 3.x additions), then Haiku 5.5 file |

Stopping at an intermediate target (Opus 4.7, 4.8, Claude Opus 5, Claude Sonnet 5) is the same chain cut short: apply files up to that target. A 4.7 -> 4.8 move has no new breaking changes - model-ID swap plus prompt re-tuning. Older aliases (`claude-opus-4-7`, `claude-sonnet-4-6`, `claude-haiku-4-5`, etc.) are still active and can be pinned if you need time before upgrading; the source-to-target rename table is in the legacy detail file.

## Retired models (return 404 - update immediately)

| Retired model | Retired | Drop-in replacement |
|---|---|---|
| `claude-3-haiku-20240307` | Apr 19, 2026 | `claude-haiku-5-5` |
| `claude-opus-4-20250514` | June 15, 2026 | `claude-opus-4-8` |
| `claude-sonnet-4-20250514` | June 15, 2026 | `claude-sonnet-5-5` |
| `claude-3-7-sonnet-20250219` | Feb 19, 2026 | `claude-sonnet-5-5` |
| `claude-3-5-haiku-20241022` | Feb 19, 2026 | `claude-haiku-5-5` |
| `claude-3-opus-20240229` | Jan 5, 2026 | `claude-opus-4-8` |
| `claude-3-5-sonnet-20241022` | Oct 28, 2025 | `claude-sonnet-5-5` |
| `claude-3-5-sonnet-20240620` | Oct 28, 2025 | `claude-sonnet-5-5` |
| `claude-3-sonnet-20240229` | Jul 21, 2025 | `claude-sonnet-5-5` |
| `claude-2.1`, `claude-2.0` | Jul 21, 2025 | `claude-sonnet-5-5` |

The two Opus rows name `claude-opus-4-8` as the drop-in replacement; that is the minimal move off a retired ID. A tier upgrade from there follows the destination table to `claude-opus-5-5`.

---

## Verify the migration

After updating, spot-check that the new model is actually being used. Replace `YOUR_TARGET_MODEL` with the model string you migrated to and keep the assertion prefix in sync:

```python
YOUR_TARGET_MODEL = "claude-opus-5-5"  # or "claude-fable-5-1", "claude-opus-5", "claude-opus-4-8", "claude-sonnet-5-5", "claude-sonnet-5", "claude-haiku-5-5", ...
response = client.messages.create(model=YOUR_TARGET_MODEL, max_tokens=64, messages=[...])
assert response.model.startswith(YOUR_TARGET_MODEL), response.model
```

Prefix collision: `claude-opus-5-5` starts with `claude-opus-5`, so when your target is `claude-opus-5`, also assert `not response.model.startswith("claude-opus-5-5")`. The same holds for Sonnet: `claude-sonnet-5-5` starts with `claude-sonnet-5`, so a `claude-sonnet-5` check also asserts `not response.model.startswith("claude-sonnet-5-5")`.

For rate-limit headroom changes, pricing, or capability deltas (vision, structured outputs, effort support), query the Models API:

```python
m = client.models.retrieve(YOUR_TARGET_MODEL)
m.max_input_tokens, m.max_tokens
m.capabilities["effort"]["max"]["supported"]
```

See `shared/models.md` for the full capability lookup pattern.

## Ground the migration with an eval

A spot-check confirms the new model answers; it doesn't confirm the app still behaves the way the user wants. When the user reports a behavioral regression on the new model - e.g. *"it refuses things the old one handled fine"*, *"tool calls dropped off after the swap"*, *"responses got twice as long"* - don't tune the prompt by feel. Read `shared/evals/build-eval.md` and build a small eval that captures the regression, then read `shared/evals/eval-hillclimb.md` to iterate the prompt or harness against that eval until the score moves. Grounding the fix in an eval keeps the migration decision honest and leaves the user with a regression test for the next model swap.

For a standing, model-general audit of dated prompt text beyond this migration - skills and tool descriptions included - read `shared/prompt-audit.md` (or invoke `/claude-api prompt-audit`).

## Detail Files

All under `~/workspace/custom-skills/claude-api/shared/`. Open with `muse.read` only the files your chain needs.

- `model-migration-sdk-syntax.md` — Per-SDK spelling of the common edits across Python, TypeScript, Go, Ruby, Java, C#, PHP. Open for a non-Python SDK.
- `model-migration-legacy-4-6.md` — 4.6 breaking changes, prefill replacement and rename tables, beta headers, 3.x additions, 4.6 prompt behavior, Bedrock ID table, checklist. Open for sources at 4.5 or older.
- `model-migration-opus-4-7.md` — Opus 4.7 breaking changes, effort, silent defaults, task budgets, Fast Mode, behavioral shifts, checklist.
- `model-migration-opus-4-8.md` — Opus 4.8: no new breaking changes, mid-session system prompts, re-tuning, checklist.
- `model-migration-opus-5.md` — Claude Opus 5: thinking defaults, disabled-thinking cap/failure modes, fallbacks, tool changes, checklist.
- `model-migration-sonnet-5.md` — Claude Sonnet 5: adaptive thinking, sampling, tokenizer, effort, checklist.
- `model-migration-fable-5-1.md` — Fable/Mythos 5.1 from Opus-tier or Mythos Preview: always-on thinking, `refusal` handling and fallback patterns, retention, checklist. Open for any Fable 5.1 target.
- `model-migration-fable-5-1-from-fable-5.md` — Fable 5.1 from Fable 5: forced `tool_choice`, preserved thinking and the history-editing check, per-message effort, progress updates. Also the shared mechanics other files point to.
- `model-migration-fable-5-1-behavior.md` — Fable/Mythos 5.1 continued: coming from Opus 5, Mythos 5.1 differences, behavioral shifts, checklist.
- `model-migration-opus-5-5.md` — Claude Opus 5.5 (default Opus): thinking can't be disabled, forced `tool_choice`, preserved thinking, computer toolset, effort `medium`, checklist.
- `model-migration-sonnet-5-5.md` — Claude Sonnet 5.5 (default Sonnet): `between_tools`, forced `tool_choice`, preserved thinking, computer toolset, advisor pairings, checklist.
- `model-migration-haiku-5-5.md` — Claude Haiku 5.5 (default Haiku): adaptive thinking, sampling/prefill rejection, computer toolset, effort, safeguards, checklist.
