# Preserved Thinking - Keeping Earlier Reasoning Valid Across a Conversation

> **If you arrived via `/claude-api preserved-thinking-migration` (or opened this file directly):** this is the right file. Execute the steps below in order rather than summarizing the guide back to the user - presenting the break profile, the ranked causes, and the measured result of each fix IS part of the execution. Start with Step 0 (scope, quality bar, baseline) and finish with Step 4's two deliverables: the break profile and the changes. Open each detail file when its step sends you there.

Preserved thinking is measured in **conversations that keep their reasoning, not requests that pass**: one earlier edit invalidates every later block, and the stale block refails on every replay, so per-request counts overstate damage. Whether a conversation broke, and at which turn, is the number that shows a fix worked.

**The check.** On preserved-thinking models (Claude Fable 5.1, Opus 5.5, Sonnet 5.5, Haiku 5.5 today; the Preserved thinking page lists models/enforced accounts and says go append-only regardless of age), each `thinking` block's `signature` records the `system` prompt, the set of `tools`, every message before the block, and the producing model. On replay the API recomputes that record from what you sent and requires a match (a separate model check decides whether the current model can read the block; see `shared/preserved-thinking-migration/causes.md`, "Switching models mid-conversation"). Append-only integrations never notice; rewrites of earlier turns - truncation, client-side compaction, re-rendered system prompt, growing tool list, reminder injected then stripped, trimmed tool results, media size caps, lossy round trips through app message types - lose the reasoning after the edit (`drop_block`) or fail (`error`). The comparison uses the conversation *as sent*, before any server-side edit, so server-side compaction/context editing never count. Published explanation: `shared/model-migration.md` -> Fable 5.1 migration -> **Breaking change 3** (read first if new to you); the `migrate` subcommand explains it; this workflow is its executable form - scan, measure, fix, re-measure. `cost-optimize` is a sibling, not a prerequisite: invalidating thinking also restarts the prompt cache there (a fix here usually shows in its cache-hit numbers, and a prefix edit found there is the same finding), so the two disciplines are very nearly one and an append-only-for-caching harness pays nothing extra. With an eval, Step 3 is a hill-climb on the drop count (`hillclimb` subcommand).

Two dependency-free Python 3 scripts ship under `shared/preserved-thinking-migration/` (credentials only for the probe's live modes, never printed). Paths are relative to this skill's base; prefix that directory and run from the user's project so capture paths resolve there.

- `prefix_diff.py` - diffs consecutive request bodies in the parts the check compares, naming differences in the API's vocabulary; `--scan` greps a repository for the usual culprits.
- `drop_block_probe.py` - replays a captured conversation with the controls on and records what the API dropped and why, per turn and per conversation; `--self-test` is the three-request proof the check is running (Step 0.5) and exits non-zero when it is not.

## Severity tiers - one-off vs. recurring

Tier every cause before planning, ranking by tier first, then reasoning lost within a tier (Step 3). **Tiers 0-2 are one-time fixes; tiers 3-4 keep costing** on every conversation reaching them, so measure those before deciding. A tier is a property of the cause, not of one conversation.

| Tier | Causes | What to do |
|---|---|---|
| 0 Fine, not an edit | `cache_control`; `tools` reordering; server-side compaction/context editing; retry; regenerate/rewind/checkpoint/branch; latest turn edited and resubmitted; model switch (separate check) | Nothing; keep out of the report |
| 1 Accidental | System prompt re-rendered with per-request content; SDK/domain round-trip drift | Remove the edit |
| 2 Fixable | Tool set changed mid-conversation; same-name tool description/schema rebuilt; reminder injected then stripped; tail state re-rendered | Append-only recipe (Step 3): `tool_addition`/`tool_removal` leaving the entry in `tools`; same-name change only under `inline-tools-2026-09-15` (Claude API), else keep first-sent bytes or a new name; append tail state |
| 3 Recurring | Tail-kept or background compaction; rolling truncation; pinned document rewritten every turn | Measure and decide: without `compact-2026-09-04` no append-only client form exists (`drop_block` from the swap, or strip kept thinking; simple synchronous compaction recommended); with the beta, append-only |
| 4 Stop | Prefix surgery (snip/redact/prune old tool results/remove after a cache breakpoint); missing predecessor; unrecorded strip-and-retry | No workaround; stop |

## Step 0: Establish scope, quality bar, and baseline

**Does your harness change earlier turns, the system prompt, or the tool list? If not, stop** - saying so plainly is the finding. A mismatched replayed block defaults to a **400**. Dropping is opt-in, not a fix: silent reasoning loss, and though dropped blocks aren't billed, usage may rise as Claude re-thinks them (see `causes.md`, "Failure modes to avoid").

This workflow is interactive: captures, a test slice, and live replays need the user's involvement or approval, and only they can say which edits are deliberate. Establish three things (request/repository first, user where they don't) and state them atop the report (baseline may read "pending Step 2").

1. **Scope.** If an official Claude product/SDK (Claude Code, claude.ai, Managed Agents, Agent SDK) manages the history, nothing to migrate - say so and stop. Otherwise: named files/directories, or every builder of `system`/`tools`/`messages` plus every path touching them between requests - compaction/truncation, injection, media, persistence/resume, restart/deploy, plugin/MCP, sub-agents, model switching. Traffic classes (interactive chat vs. background loop) are separate harnesses for profile, fixes, and validation. Older-model captures may carry shapes Fable 5.1 rejects pre-check (`thinking.type` `enabled`/`disabled`, forced `tool_choice`, assistant prefill last, `temperature`/`top_p`/`top_k` with thinking): list them to convert before measuring (probe conversions are in Step 2's detail; a prefill is left alone and its 400 reads "not evaluated"). Establish **platform** (Claude API, Claude Platform on AWS, Bedrock, Vertex AI, Foundry) and **model**; beta names match on Bedrock/Google Cloud where available, other platforms need their own docs and `shared/platform-availability.md`. Establish **enforcement**: per the Preserved thinking page on 2026-09-29, Fable 5.1/Opus 5.5/Sonnet 5.5 enforce by default for accounts created on/after August 31, 2026 00:00 UTC (API and cloud alike); setting `prefix_mismatch_behavior` opts in at any age; go append-only either way. Confirm from production: enforced = `input_transformations` (with header) or "bound to a different conversation" 400s; unenforced = neither until the field is set, header alone yielding `thinking_mismatch_allowed`. Page probe: edited history without header - 400 naming the header = enforced, 200 = not (Batches: 200 either way; confirm by resending with header, no field). Step 0.5 uses a test key, never production.
2. **Quality bar.** The project's eval/tests/outcome checks. Fixes change *how* history is carried, not what the model is told, so they are behavior-preserving except replacing a compaction scheme and dropping thinking at a boundary, which need the eval. No eval: say so prominently, don't stop - the drop count is a measurement, edit-removing fixes are safe to propose, and Step 3's minimal eval recipe covers the other two.
3. **Baseline.** From Step 2's probe on the same slice, before any fix: share of conversations with at least one break, and each one's first-break turn; plus the existing eval score with preserved thinking off, if any (Arm 1).

## Step 0.5: Prove the mechanism is wired

Before trusting any measurement, run one deliberately broken conversation and confirm the API reports it. The self-test mints a thinking block, replays it honestly as turn two (expect `input_transformations: []`), then replays it with the first user message edited (expect one `thinking_dropped` entry, `reason: "prefix_binding_mismatch"`, and on the Claude API the diagnosis header naming `pattern=first_message_rewritten`):

```text
python3 shared/preserved-thinking-migration/drop_block_probe.py --self-test --model <the target model id> --yes
python3 shared/preserved-thinking-migration/drop_block_probe.py --self-test --model <the target model id> --yes --mode error   # expect the 400 instead
```

The probe always sends `thinking-binding-controls-2026-08-01` (`--beta` adds production's others) and is first-party only (`ANTHROPIC_API_KEY` as `x-api-key`, or `ANTHROPIC_AUTH_TOKEN` as bearer - token only when both are set; Bedrock/Vertex captures need the account's own client). Three billed requests: state cost, get approval first. No drop on the edited replay (`NOT WIRED`, exit 1): stop - wrong model/platform/header/field, or a gateway stripping header/`block_binding` (test through production's path); later numbers would be meaningless. A drop on the *honest* replay: stop - the path itself edits history; that is finding number one. Record both responses.

## Step 1: Find the edits

Evidence in order: API diagnosis (Step 2), consecutive-body diff, code. **Read `shared/preserved-thinking-migration/finding-edits.md` now** - capture rules/handling, diff verdicts, `--scan`, and the mandatory hand checklist are there. Essentials: capture exact wire bodies at the HTTP layer or as they leave any gateway, one conversation per `.jsonl`, 10-30 doubling as Step 2's slice, body + `anthropic-beta` only, never keys, unredacted, never committed, deleted when done; no capture yet means adding it is the first diff. In pair diffs, `replayed thinking blocks: N` with N=0 proves nothing and a `CHAIN-BREAK` is a break, not a warning; `pattern` is a guess, the API header is the authority. `--scan` leads are not findings and no leads is not compliance; the hand checklist is mandatory. Record each edit's `pattern`, site, traffic class, and **deliberate** vs. **accidental** (1.4 in the detail file); read `shared/preserved-thinking-migration/causes.md` by now - its cause table is the lookup, its keep list gates the report.

## Step 2: Measure with `drop_block` on a test slice

The API's response is the only ground truth. **Read `shared/preserved-thinking-migration/measurement.md` before running anything** - request shape, response surfaces, commands, logging, three-arm protocol, and caveats are there. Non-negotiables:

- Every slice request carries `anthropic-beta: thinking-binding-controls-2026-08-01` and sets `"thinking": {"type": "adaptive", "block_binding": {"prefix_mismatch_behavior": "drop_block"}}` explicitly; that opts unenforced organizations in and adds the report. Header without field only records `thinking_mismatch_allowed` (zero-risk production detection); field without header is a 400 (`Extra inputs are not permitted`), unlike an enforced account's "bound to a different conversation" 400 - only the second means the check ran. Keep everything else as production sends it.
- Detect from the request diff; confirm with `input_transformations`, the unpublished diagnosis header if present (never depend on it; absence is not "no break"), and the `error`-mode 400 text. `count_tokens` runs the same check free - cheapest first-break pass before a paid replay.
- Nothing sends without `--yes`. Replays are billed: estimate from the slice at current rates (fetch them) and get approval once for the whole measurement budget first. Replay with a key from the capture's organization; another organization's key teaches nothing.
- **Count new dropped blocks per conversation, not entries per request** - one edit fails on every later replay. Identify blocks by `signature` (`data` for `redacted_thinking`), not path. The probe's `first_break_turn` / `distinct_dropped_blocks` / patterns give the baseline.
- **Suspect the slice before the harness**: a slice replaying no thinking scores perfectly and proves nothing, and it must be captured on the target model. Little production thinking is an exposure finding, not a pass; zero counts only when most turns replay thinking.
- With an eval, run the three arms (current / +`drop_block` in the eval runner only / fixed+`drop_block`) per traffic class. Only `prefix_binding_mismatch` is the metric; `model_binding_mismatch` is counted apart. Never copy the field into production before fixes land - it lifts an unenforced account's exemption on every request at once.

## Step 3: Fix one cause per diff, re-measure, keep or revert

Work causes in order of **turns of reasoning lost** (sum `distinct_dropped_blocks` over conversations whose first break carried that pattern): breaking every conversation at turn 2 precedes breaking a tenth at turn 30.

**Several causes on one request** (the usual case): the unit of work is the *attribution line*, not the pattern - the API reports only the earliest edit (kind `multiple`). Fix each line as its own diff, judged by that line disappearing from the first-break pair. Re-run the probe only once the whole set is gone; the drop count cannot move while any remains, so unchanged breaks after one correct fix are not grounds to revert - read the pair diff.

Each cause is **its own diff**, **proposed by default** (attribution line cleared + proving measurement) and **applied only when the user asks**. Measure pair diff first, then probe the same slice once clean (break share/first-break turn vs. previous kept state), plus Arm 3 for behavior-affecting changes with an eval. Line to MATCH: keep. No change: a miss (extend the slice, not the claim) or wrong diagnosis. Clears its line but moves the eval: revert and record. The slice, never one conversation, is the unit.

Accidental edits are removed. Deliberate ones take the recipes in **`shared/preserved-thinking-migration/fixes.md`** (read it for a named cause; `causes.md` maps patterns to recipes and covers model routing), under one principle: **the transcript is the source of truth; add at the tail, never write into the head** - frozen prompt with appended deltas, initial tool set never edited (late tools/withdrawals by reference), reminders kept in history, content sized before first send, wire bytes echoed not rebuilt, compaction only in honoured shapes, thinking removed only as a recorded contiguous run, conversations kept apart. A newer beta's append-only form (`compact-2026-09-04`; `inline-tools-2026-09-15` on the Claude API) is one more scheme to measure after checking availability. Where no form exists, the diff is the decision: measure (Arm 2), choose `"error"`/`"drop_block"` explicitly, log either way, record *measured and decided* with its cost. The detail file holds the minimal eval recipe for when no eval exists.

**The production setting is its own diff, and the last one.** Under the header, choose `"error"` or `"drop_block"` and set it explicitly - defaults differ by surface and account age, and unset on an unenforced account means recorded, not applied. Apply it only with the user's explicit approval, only after the slice shows zero new drops for every fixed cause, and never `"error"` in production while a measured-but-unfixed cause remains; `"error"` belongs in CI, where one multi-turn capture per traffic class replays with it so a new prefix edit fails the build. In production, alert on the first `prefix_binding_mismatch` entry per conversation, not the count. Before the report, check the run against "Failure modes to avoid" in `causes.md`.

## Step 4: Deliverables

1. **Break profile and plan**: Step 0 assumptions, Step 2 baseline (break share, first-break distribution, replayed-thinking coverage), causes ranked by reasoning lost (pattern, site, deliberate?, turns cost); no-form causes *measured and decided* with setting chosen.
2. **Changes**: one diff per cause in proposed order (applied when asked), tagged *applied and measured* (before/after break share and first-break turn; Arm 3 where applicable), *proposed*, or *needs an eval*; plus the production setting as last approved diff, CI replay, and alert. "No changes recommended" (thinking replayed on most turns, nothing dropped) is success - say it plainly.

**Report skeleton** (section order and required columns - keep the rest flexible):

- **Scope / traffic classes / platform and model / enforcement status / quality bar** (Step 0)
- **Baseline** - conversations with a break (share), first-break turn (median and range), replayed-thinking coverage of the slice (Step 2)
- **Causes found** - columns: `Pattern | Site (file:line) | Traffic class | Deliberate? | Conversations affected | First-break turn | Reasoning lost (turns)` - captioned "ranked by reasoning lost"
- **Changes** - one diff per cause, numbered in application order, tagged *applied and measured* / *proposed* / *needs an eval*, with before-and-after break share
- **Causes measured and decided** - no append-only form: what was measured, cost of keeping it, setting chosen
- **Reasoning lost by routing** - `model_binding_mismatch` conversations, turns affected, routing decision recommended
- **Production setting, CI replay, alert** - what was set where
- **Next step / approvals needed** - measurement budget, eval prerequisite, or "no changes recommended"

## Sources and live references

Snapshots; the pages win where they differ, and hold the full write-ups/current availability. Preserved thinking: `https://platform.claude.com/docs/en/build-with-claude/preserved-thinking` (check, `prefix_mismatch_behavior`, `input_transformations`, enforcement, Bedrock/Google beta names, FAQ; anchors `#tool-changes`, `#custom-compaction-on-the-client`, `#keep-tail-compaction`). Fable 5.1 migration guide breaking-changes item 3: `https://platform.claude.com/docs/en/models/fable-5-1/migration-guide` (same material in `shared/model-migration.md` § "Breaking change 3"). Extended thinking, which models read which blocks: `https://platform.claude.com/docs/en/build-with-claude/thinking#preserved-for-model`. Tool search / `defer_loading`: `https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool`. Mid-conversation system messages, `clear_at`, `tool_addition`/`tool_removal`, inline tools: `https://platform.claude.com/docs/en/build-with-claude/mid-conversation-system-messages`. Compaction/context editing incl. on-demand (`compact-2026-09-04`): `https://platform.claude.com/docs/en/build-with-claude/compaction`. Opt-in control availability per platform: `shared/platform-availability.md` and the Preserved thinking page.

## Detail Files

- `shared/preserved-thinking-migration/finding-edits.md` - Step 1: capture/handling, pair-diff and chain breaks, `--scan`, hand checklist. Open at Step 1 with `muse.read`.
- `shared/preserved-thinking-migration/measurement.md` - Step 2: request shape, response surfaces, commands/cost/logging, counting, slice validity, three arms, caveats. Open at Step 2, before any replay, with `muse.read`.
- `shared/preserved-thinking-migration/fixes.md` - Step 3: append-only recipes and minimal eval recipe. Open when fixing a named cause, with `muse.read`.
- `shared/preserved-thinking-migration/causes.md` - model-switch rules, cause->detection->fix table, newer-beta forms, keep list, failure modes. Open by Step 1.4, again in Steps 2-3 and before the report, with `muse.read`.
