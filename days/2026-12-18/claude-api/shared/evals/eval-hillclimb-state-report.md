# Hill-Climb State, Schemas, and Report Detail

Detail for `eval-hillclimb.md`. Open this at Step 3 (state layout and exact file/field contracts), when making artifacts visible in traces, and at Step 4 Record (status table, `narrative.md`, HTML report, and putting a new metric on the record). `shared/...` paths are relative to the skill base directory; `.claude/hillclimb/...` paths are relative to the user's project.

## Exact on-disk layout (Step 3)

If the user already has a results directory and layout from a prior eval, keep theirs — what matters is that each run produces the per-case data from Step 0 (full transcript, `model`, `usage`, grade dict, all from the same model call). Otherwise create `.claude/hillclimb/<flow-name>/` (or wherever fits the repo). The report generator reads this tree directly, so file and field names are an exact contract:

```
.claude/hillclimb/<flow>/
  _state.json            # loop state + report config - shape below
  metrics.md             # free-text rubric (markdown) - what each metric means; the full viewer renders it
  narrative.md           # model-authored running exec summary - rewritten after every round; final version in Step 5
  trajectory/
    scores.tsv           # derived by the report builder (full or lite): per-case mean of the primary metric, one column per round
  baseline/
    results.jsonl        # one JSON object per (case, rep) - shape below
    summary.json         # per-variant header - shape below
    traces/
      <id>_rep<k>.json   # full transcript, one file per rep, every case (the analyzer is handed only the train ones)
  v1/
    change.md            # what changed this round and why (from the analyzer)
    change.patch         # the actual diff applied to the codebase
    results.jsonl  summary.json  traces/<id>_rep<k>.json
  v2/
    ...
```

**`_state.json`** — everything optional except the split ids; `metrics` and `perf_fields` override what the report infers. `best.round` is 0-indexed (0 = baseline). With multiple metrics, **the first `binary`-kind metric (else `metrics[0]`) is the report headline** — order accordingly. `goal` records the Step 1 answer so `best` is picked against the goal, not blindly against the headline:

```json
{ "current_round": 2, "reps": 2,
  "goal": {"target": "pass", "direction": "higher", "hold": ["cost_usd"]},
  "approve_each_round": false,
  "best": {"round": 1, "test_score": 0.70},
  "train_ids": ["case_01", "..."], "test_ids": ["..."],
  "harness_paths": ["eval/run-eval.mjs", "eval/grade.mjs"],
  "harness_sha": "...written by the runner on --approve-harness; never edit by hand...",
  "metrics": [
    {"id": "pass",      "kind": "binary", "label": "Pass"},
    {"id": "quality",   "kind": "judge"},
    {"id": "verbosity", "kind": "float",  "better": "lower"}
  ],
  "perf_fields": [
    {"id": "cost_usd",  "label": "Cost",    "unit": "$"},
    {"id": "latency_s", "label": "Latency", "unit": "s"}
  ],
  "prices": { "my-custom-model": {"in": 2.0, "out": 8.0} } }
```

**`results.jsonl`** — one line per case per rep, **appended as each case completes** so a crash doesn't lose finished work. `grade` is a bool, a number, or a `{metric_id: number}` dict; `explanation` is an optional `{metric_id: "judge reasoning"}` sibling for judge-kind metrics. Put the full prompt text in `prompt` (the report shows it). `tags` is ordered — `tags[0]` is the primary grouping key. Record `model` from the response, not config: `cost_usd` is derived from each row's `model` × `usage` (plus `judge_model` × `judge_usage` when present), so a model swap can't carry a stale rate and the runner doesn't compute cost. The full viewer derives it when on disk; otherwise compute `cost_usd` per row yourself with the recipe in `build-eval.md` § Before the first paid call (Current Models prices in `SKILL.md`; cache writes 1.25× input, cache reads 0.1× input) — that is where the status table's `$/run` and `spend` come from. The adapter is forgiving: `prompt_id` may be spelled `id` or `case_id`, and if `_state.json` omits `metrics` they are inferred from the union of grade keys. Perf keys are read by exact name:

```json
{ "prompt_id": "case_17", "rep": 0, "prompt": "...full prompt text...",
  "tags": ["topic-a", "hard"],
  "grade": {"pass": 1, "quality": 7.2, "verbosity": 3.0},
  "explanation": {"quality": "Cites two sources; balanced."},
  "model": "claude-opus-5-5",
  "latency_s": 12.4,
  "tool_calls": 2, "web_searches": 1,
  "usage": {"input_tokens": 1200, "output_tokens": 480} }
```

Two more optional per-row keys: `attachments` (list of `{kind?, ref, alt?}` shown alongside the prompt; `kind` is `"image" | "svg" | "html" | "pdf" | "json" | "text" | "code" | "file" | "url"`, inferred from `ref` if omitted) and `meta` (arbitrary dict surfaced in the transcript header).

**`summary.json`** — per-variant header, not aggregate stats (the report recomputes those from `results.jsonl`). All optional; `target` is `"system_prompt" | "skill" | "tools" | "code"`:

```json
{ "description": "Enable web_search tool",
  "target": "system_prompt",
  "suspicious": "val lift not replicated on a second seed" }
```

**`traces/<id>_rep<k>.json`** — verbatim conversation as a JSON list of `{role, content, thinking?, name?}` turns, `role` in `system | user | assistant | tool_call | tool_result`. Per-round, one file per rep, so by round 3 the analyzer can diff `baseline/traces/case_17_rep0.json` against `v2/traces/case_17_rep0.json`. `trajectory/scores.tsv` (row per case, column per round, cell = mean primary-metric score) is derived by the report builder, full or lite identically, from the `results.jsonl` files — the runner doesn't write it, so it can't drift.

With only a single variant on disk (just `baseline/`, or no `_state.json` yet) the full viewer shows only the Evals and Transcripts tabs; the Summary tab auto-hides until a second variant exists.

## Make artifacts visible; non-text payloads

If the flow consumes or produces visual or structured artifacts (input images/PDFs, computer-use screenshots, generated HTML/SVG/plots, files the model wrote), a human reviewing a case must see them, not just a filename — rendered in the Transcripts tab with the full viewer, opened from the referenced path otherwise. The runner fills the viewer's prebuilt slots:

- **Input artifacts** — on the `results.jsonl` row: `"attachments": [{"kind":"pdf","ref":"baseline/inputs/case_3.pdf","alt":"source doc"}]`. Renders above the first user turn.
- **Output artifacts** — on the trace turn that produced them: `{"role":"assistant","content":"...","attachments":[{"kind":"html","ref":"v2/out/case_3.html"}]}`. Renders below that turn. Write the artifact under the variant dir; `ref` is relative to the flow root.
- **Rich content in response text** — fenced ` ```html `, ` ```svg `, ` ```json ` blocks in an assistant turn's `content` get a "> Render" toggle automatically.

The full viewer renders `image`/`svg` inline, `html` in a sandboxed scrollable iframe, `pdf` in the browser's native viewer, `json`/`text`/`code` in a `<pre>`, each with Hide/Show; `file` (docx, pptx, ...) and `url` are download/open chips. Paths under ~2 MB are inlined into `report.html`; larger stay download links. **One slot per artifact**: when a turn has `attachments`, the viewer suppresses its inline-render toggle for fenced blocks in that turn — put the output in `attachments` once and keep response text plain source. The lite report renders none of this — it links each trace file and the analyzer/user open the `ref`'d files directly — so keep every `ref` relative to the flow root either way. For something the viewer doesn't cover, edit `report/frontend/atoms.jsx` (`ArtifactView`) and rebuild via `frontend/scripts/build.sh` (frontend sources are not extracted with this skill).

Don't embed raw base64 or binary blobs in trace text. Write each image/binary payload to a sidecar file and put a markdown reference at the point in the turn where it appeared — `![](<path from flow root>)` for an image, a link otherwise — so the report shows a thumbnail and the analyzer can open the real file. Fall back to a bare placeholder like `<[binary: 12kB]>` only when the payload genuinely isn't worth keeping.

## Record and report (Step 4)

Update `_state.json` (round number; `best` if this round's test score beats it). Any number you'll report — including privately-authored held-out cases and their raw results — must land in the recorded `vN/` layout, never only in a run log. If the session or machine is ephemeral (CI runner, remote session), copy each round's `vN/` to storage that survives it. Don't report a round's score until every case has landed — partial reads can flip sign; mid-run, flag `N/total`.

After every round, write the status table at the top of `narrative.md` and keep it current — it is the per-round record on disk even when headless — then report in chat a one-line headline ("v3 test 0.71 -> 0.74, change: <one line>"). With the full viewer, follow with a pointer to `report.html#tab=summary` instead of the table (the Summary tab is this table, sortable, diff drawer one click away). With the lite report (primary metric only), paste the markdown table under the headline — it carries the guardrail, perf, `$/run`, and `spend` columns. `$/run` and `spend` come from `cost_usd` (derived by the full viewer when on disk, otherwise computed from each row's `model` × `usage`). Cumulative spend against a budget is `sum(cost_usd)` over every `vN/results.jsonl` plus billed `usage` on failed attempts in each variant's `errors.jsonl` sidecar (failed spend is still spend) — never a maintained counter. Row layout:

> | round | change (one line)    | test  | train | s/turn | out toks      | tool calls   | $/run          | spend  |
> |-------|----------------------|-------|-------|--------|---------------|--------------|----------------|--------|
> | 0     | baseline             | 0.62  | 0.60  | 19.8   | 480           | 3.1          | $2.60          |  2.60  |
> | 1     | when-to-search rule  | 0.70  | 0.73  | 19.5   | 492 (1.0×)    | 4.2 (1.4×) (up) | $2.97 (1.1×)   |  9.70  |
> | 2     | effort=medium        | 0.68  | 0.71  | 11.2   | 310 (0.6×) (down)  | 3.0 (1.0×)   | $1.40 (0.5×) (down) | 12.90  |
>
> Best so far: round 1 (test 0.70). Next: combine round-1 rule with `effort=medium` and re-check latency.

Also **rewrite `narrative.md`** after each round: read all `vN/change.md` rationales and `vN/summary.json` results and write one short paragraph saying which variant is winning and *why*, in terms of the changes ("v4 has the best recall, but v3's prompt tightening traded a little recall for precision and nets the higher overall score"). Overwrite wholesale — a snapshot, not an append-only log — keeping the status table above the paragraph. The full viewer's NARRATIVE panel renders it; without the full viewer it is the file to open. Either way the user or a resumed session can read the state of play in one screen.

## HTML report

Regenerate alongside the status table: run the report builder on `.claude/hillclimb/<flow>/` — `shared/evals/report/build-report.mjs` when on disk, else `shared/evals/report/build-report-lite.mjs`, with `node` or `bun` (selection line and no-runtime fallback in `build-eval.md` § Report builder). The full viewer writes a self-contained `report.html` (exec-summary table and trend charts, side-by-side transcript comparison, per-round diffs); the lite builder writes a summary table plus per-case rows with the primary metric per round and links to each trace file. Both write `trajectory/scores.tsv`. It reads the same `summary.json` / `results.jsonl` / `traces/` / `change.*` files — nothing extra to produce. Run it **after the runner has exited**, not while appending: a partial variant shows scores from however many cases landed (full viewer badges `N/M cases`, lite shows the lower count) — don't publish either.

**The report is there for when the user wants it, not news to deliver:** give its path once after the baseline and again in the final summary, end each round's status message with the path as a bare last line, and otherwise don't bring it up — no remarks on size, notes, or that they should open it — unless the build exits non-zero or they ask. If they ask for more than it shows (with lite: a chart, the diff on the page, a dashboard), build that as an extra page beside `report.html`, never in place of it, per `shared/evals/report/SCHEMA.md` § Pages beyond `report.html`; don't offer one unprompted.

**Re-apply the Step 0.5 spot-checks to the new round's row** (status table and, with the full viewer, Summary tab) before pointing the user at it: every metric and perf column present, plausible, and consistent with this round's change. A `$0.00` cost, `0.0s` latency (or the `usage` / `latency_s` fields behind them missing), or a column that didn't move as the change predicts is a runner bug, not a result. Also spot-check that one transcript renders as distinct turn cards, not a single text blob (full viewer), or that a linked trace file is a JSON list of `{role, content}` turns (lite).

Full-viewer extras: `build-report.mjs <flow> --check` flags common trace-format mistakes without rendering; `build-report.mjs --index .claude/hillclimb/` writes an `index.html` linking every child flow's report when several flows run in parallel; a run directory of a different shape takes a small adapter per `shared/evals/report/SCHEMA.md` — typically a few dozen lines: assemble `Turn[]` from raw content blocks, compute `RepResult.perf` from `usage`, declare metrics — handed to `render()` directly.

## Every recommendation metric on the record

**Every metric that informs your recommendation must be on the record — on the rows, in the status table, in the report — before you make the call.** If mid-loop you compute a new metric in a scratch script and it changes which variant you'd pick, stop and fold it in: add it to the runner's grader so every row carries it, declare it in `_state.json` under `metrics`, re-grade existing variants in place so the comparison is apples-to-apples, and rebuild the report and status table — *then* recommend. The user must be able to verify every number behind the recommendation from the flow directory alone (`report.html`, `narrative.md`, the `vN/` files), without your chat history. For inherently aggregate metrics — inter-rep consistency, anything computed across cases rather than per-row — put a per-variant comparison table in `metrics.md` (the full viewer renders it), not just prose.

If the grader is a model-as-judge and the score jumps by more than the change could plausibly explain, **treat it as suspicious before treating it as good news**: spot-check a handful of outputs by hand, show the user, and confirm the judge isn't rewarding a surface pattern the change introduced. Record the concern as a one-line `suspicious` string in that round's `summary.json` (the full viewer shows a warning badge). An LLM judge being gamed looks exactly like a breakthrough until you check.

## Detail Files

- `~/workspace/custom-skills/claude-api/shared/evals/eval-hillclimb.md` — the main hill-climb guide (Steps 0–5) this file details. Open with `muse.read` to return to the loop.
- `~/workspace/custom-skills/claude-api/shared/evals/eval-hillclimb-loop-detail.md` — background runner, cost estimation, analyzer prompt, run gates, stall table, final-report checklist. Open with `muse.read` before the first run, at Step 2 budgeting, Step 4 Analyze/Run, Step 4.5, and Step 5.
