# Build-eval runner contract

Detail for `build-eval.md` Step 3. Open when writing or adapting the runner, its output files, or the scaffold. Field reference: `report/SCHEMA.md`.

## Runner properties

Write output to `.claude/hillclimb/<flow>/baseline/` (hillclimb adds `v1/`, `v2/`, ... siblings). Keep an existing layout the user likes if each case still carries the full transcript, `usage`, cost inputs, and grade from the same model call.

- **Write each row as the case completes**, not in one batch at the end, and make resume idempotent at the **(case, rep)** key: restarting skips exactly what is written and never produces a duplicate-rep row whose score and transcript came from different calls.
- **Hard per-case wall-clock ceiling, independent of stream liveness.** A hung streaming connection can emit keepalives indefinitely, defeating an inactivity timer. Fail the case when it fires and record a timeout, not a zero. The ceiling reclaims the slot and stops further retries; it cannot abort the underlying request, which may keep running in the background.
- **Jittered backoff on 429/overloaded, retries visible.** A zero-delay retry loop multiplies cost invisibly and can turn one transient 429 into a torn-down batch. Back off with jitter, cap attempts, record the retry count with the attempt: attempts run vs. attempts scored belongs in the data, not just the bill.
- **Explicit case-retry semantics.** Decide which attempt's grade, transcript, and usage land in the results. Default to scoring strict per attempt — a case that passed only on retry is a fail unless the user decides otherwise — and count every attempt in cost.
- **A failure class on every failed attempt** — refusal / harness-or-serving error / timeout / genuine failure — in `grade` or the row's `meta` for graded outcomes such as refusals; an errors sidecar for harness failures, which must not occupy the `(case, rep)` slot in `results.jsonl` or resume will never re-run them. The sidecar is append-only across resumes: a `(case, rep)` appears once per failed attempt, and a later success in `results.jsonl` supersedes its error rows. Carry the attempt's `model` and `usage` on the error row when the call completed and count that usage in spend accounting; billed-but-failed spend is still spend. Zeros with different causes need different handling and are indistinguishable in the score column.

## Files per run

**`errors.jsonl`** — sidecar for attempts that failed before producing a scorable output (API error after retries, tool exception, wall-clock ceiling, grader crash, served-model mismatch): one line per failed attempt with failure class, retry count, and `model`/`usage` if the call completed. Never put these in `results.jsonl`: a row at the `(case, rep)` key makes resume skip it forever and scores plumbing as a model failure. The report shows the error count per variant next to the case count.

**`results.jsonl`** — one JSON object per case: `prompt_id`, `prompt` (full text), ordered `tags`, `stop_reason`, `status` (`ok`, or `truncated` when the response hit `max_tokens` — the report counts truncated rows and leaves them out of the means rather than scoring a clipped answer as wrong), `grade`, and the side-channel metrics picked in Step 2.

- `tags[0]` is the primary grouping key (topic, task type, difficulty bucket — whichever cut the user cares about most) and becomes the section header in the eval table. Further `tags` render as chips next to the prompt in both views: put there any short label needed at a glance to read a score — difficulty, source, user segment, language. Sidecar data (provenance IDs, raw annotator notes) goes in `meta`, carried through but never rendered.
- `grade` is a bool, a number, or a `{metric_id: number}` dict, with an optional `explanation: {metric_id: str}` sibling for judge rubrics. With more than one quality metric (precision/recall/specificity, say) `grade` must be the dict form, e.g. `{"precision": 1.0, "recall": 1.0, "specificity": 0.0}`: the adapter reads per-case scores from `grade` and nowhere else, so a bare bool or number alongside multiple declared metrics renders as dashes in every metric column. Declare metric ids and labels in `.claude/hillclimb/<flow>/_state.json` under `metrics` (full `_state.json` shape in `eval-hillclimb.md`) and populate every id on every case.
- **Order matters:** the headline metric (Summary tab, lite report, trajectory file, `--verify`) is the first `kind: "binary"` entry, else the first entry. List the metric actually cared about first, not a constant format check. Keep each `label` to ≤14 characters — the full viewer's legend truncates — and put qualifiers, units, and definitions in `metrics.md`.
- Perf keys are read by exact name — `latency_s`, `tool_calls`, `web_searches`, `usage: {input_tokens, output_tokens, cache_read_input_tokens, cache_creation_input_tokens}` — and are the full viewer's default perf columns. If the runner did not track some, or this flow's meaningful fields differ, declare `perf_fields` in `_state.json` so the table shows what was measured instead of zeros.
- Record `model` from the response, not config. `cost_usd` is **derived** from each row's `model` × `usage` plus, when present, `judge_model` × `judge_usage` (so judge spend is visible; otherwise up to half the real cost is hidden) — by the full viewer when on disk, otherwise by you when reporting, per `build-eval.md` § Before the first paid call. The runner does not compute cost, so a model swap cannot carry a stale rate and a swap that did not take is visible.
- **Assert the served model:** fail the attempt loudly when a response's `model` differs from the requested one beyond documented alias→snapshot resolution; a silently substituted model (provider fallback, capacity reroute) invalidates the comparison. Silent fallback may not appear in response fields at all, so where the provider exposes usage or billing records, cross-check the aggregate against them. For models not in the full viewer's price table, add `prices: {model_id: {in, out}}` to `_state.json`.

**`traces/<id>_rep<k>.json`** — the full conversation as a JSON list of `{role, content, thinking?, name?, attachments?}` turns, `role` one of `system | user | assistant | tool_call | tool_result`. Each tool call is its own `{role: "tool_call", name, content}` entry (content = args, pretty-printed), each tool result a `{role: "tool_result", content}`, and extended thinking goes in the optional `thinking` field on the assistant or tool_call turn it preceded:

```json
[
  {"role": "system", "content": "You are a helpful trading assistant."},
  {"role": "user", "content": "What's AAPL trading at?"},
  {"role": "tool_call", "name": "get_quote",
   "content": "{\n  \"symbol\": \"AAPL\"\n}",
   "thinking": "Need the current price."},
  {"role": "tool_result", "content": "{\"price\": 187.42}"},
  {"role": "assistant", "content": "AAPL is trading at $187.42."}
]
```

Images, screenshots, and generated files go in the structured `attachments` slot — see `build-eval-report.md`.

## Per-variant contract

| file | scope | purpose | if missing |
|---|---|---|---|
| `results.jsonl` | every variant | per-case scores, perf, tags | no data |
| `traces/<id>_rep<k>.json` | every variant | per-case transcript | no click-through; can't audit behaviour |
| `change.md` | non-baseline | what changed and why; first non-heading line is the variant's one-line description | Harness Changes panel has no rationale |
| `change.patch` | non-baseline | unified diff of edited harness files, cut against the user's real source paths | no diff view in Harness Changes |
| `<name>.before.<ext>` + `<name>.<ext>` | non-baseline | before/after snapshot pair per edited file, in the variant dir | no cumulative vs-baseline diff |
| `summary.json` | optional | `{"description", "label", "target": "system_prompt"\|"skill"\|"tools"\|"code", "suspicious"}` | falls back to first line of `change.md` |

Variant directories must be named exactly `baseline` or `v<N>` (`v1`, `v2`, ...). The report builder silently ignores `v1-better-prompt`, `variant_a`, or anything else; put the descriptive name in `change.md`'s first line. For a baseline-only eval, `results.jsonl` + `traces/` is the whole job; the non-baseline rows matter the moment a `v1/` is added, and missing them does not error — it produces a quietly empty Harness Changes panel.

## Scaffold, or writing your own

With no existing runner to adapt, **start from `report/runner-scaffold.mjs`** (in this skill's `shared/evals/`): copy it into the user's repo and fill in `loadCases` / `runCase` / `gradeCase`. Its CLI surface (`--variant` / `--model` / `--reps` / `--timeout-s`), rep-aware filenames and resume, frozen-pairwise-reference handling, read-only `_state.json`, jittered backoff, per-case wall-clock ceiling, served-model assertion, harness-integrity gate, and failure sidecar are already hillclimb-shaped, so adding `v2` later is one flag, not a refactor. Run it with `node` or `bun`, whichever is on PATH.

The gate means the first run exits 2 until the user runs it once with `--approve-harness`, recording a sha of the runner, any lockfile beside it or in the directory it is run from, plus `_state.json.harness_paths`. That flag is the user's to pass, not yours. It is a change detector for the files it digests only — it does not cover `node_modules/` or anything not listed in `harness_paths` — and when the hillclimb loop later allowlists the runner command for unattended rounds, that allowlist entry is the security boundary, not the sha.

If there is an existing runner, keep it, but check it has those same properties before any loop starts. If neither `node` nor `bun` is installed (common in Python-only projects), do not ask the user to install one: write the runner in the project's language against the contract above and `report/SCHEMA.md`, keeping the scaffold's properties — `--variant` / `--model` / `--reps` flags, rep-aware filenames with resume, backoff, per-case wall-clock ceiling, failure sidecar, and the harness-integrity gate (a sha over the runner file plus `_state.json.harness_paths`, refusing to run on mismatch until the user re-approves; that approval is theirs, never yours, exactly as with `--approve-harness`).
