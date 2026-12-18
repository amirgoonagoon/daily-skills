# Build-eval report: artifacts and verification

Detail for `build-eval.md` Step 3 (§Report builder, §Make artifacts visible) and Step 4. Open when cases carry artifacts, or before handing over `report.html`.

## Make artifacts visible

If cases consume or produce artifacts — input PDFs/images, computer-use screenshots, generated HTML/SVG/plots, files the model wrote — the full viewer has prebuilt rendering; the runner just fills the slot. The lite report renders none of this (it links the trace file and the user opens the `ref`'d paths directly), so keep every `ref` relative to the flow root either way.

- **One slot per artifact:** put the output in `Turn.attachments` once and let the viewer render it. Do not also screenshot it into a separate file or rely on a fenced block in the response text; the viewer suppresses its inline-render toggle on any turn that already has attachments, so the structured slot is the single source.
- **Input artifacts** go on the `results.jsonl` row: `"attachments": [{"kind":"pdf","ref":"baseline/inputs/case_3.pdf","alt":"source doc"}]`, rendered above the first user turn.
- **Output artifacts** go on the trace turn that produced them: `{"role":"assistant","content":"...","attachments":[{"kind":"html","ref":"baseline/out/case_3.html"}]}` — write the file under the variant dir and `ref` it relative to the flow root.
- Fenced ` ```html `, ` ```svg `, ` ```json ` blocks inside an assistant turn's `content` get a "> Render" toggle automatically.
- The full viewer handles `image`/`svg` inline, `html` in a sandboxed scrollable iframe, `pdf` via the browser's native viewer, `json`/`text` in a `<pre>`, anything else (`file`: docx, pptx, ...) as a download chip, each with a Hide/Show toggle. Paths under ~2 MB are inlined into `report.html`; larger ones stay as download links.

Before grading sign-off, artifacts must be visible to the user: fill the `attachments` slots for the full viewer; with the lite report, name the artifact paths in the handover message.

## Verify the report before handing it over

Open `report.html` yourself first. This check is for you to catch render bugs, not to narrate to the user.

**Lite report:** the header's variant and case counts, and every per-variant column showing numbers rather than blanks. A blank column means `grade` is not the `{metric_id: number}` dict form, or every rep had a non-ok `status`.

**Full viewer:**

- Header variant count matches expectation. Baseline plus one variant showing "1 variant" means a directory was named something other than `baseline` / `v<N>` and got silently skipped; rename it and rebuild.
- Summary chart y-axis ticks are short readable numbers; a tick like `6.838607594936709` means a formatter is missing. Any lower-is-better metric (latency, cost, error rate) reads as such; a chart or colour scale implying higher-is-better for one makes the first impression backwards.
- With more than one variant, click each non-baseline row in the Summary table: every diff drawer shows a diff and a rationale. An empty drawer means that variant's `change.md` / `change.patch` are missing.
- In Transcripts, click into at least two examples: system prompt as a collapsible card, distinct user and assistant bubbles, tool calls and results as their own cards — not raw JSON inside a text bubble. One giant blob, missing turns, or `{"type": "tool_use", ...}` rendered literally means the trace writer is emitting the wrong format; fix it per `build-eval-runner.md` and rebuild (`build-report.mjs <flow> --check` runs the trace lint without rendering).
- In the Eval table, click a passing and a failing case: every declared metric column shows a number, not a dash (dashes mean `grade` is not the dict form). Every perf column carries a non-trivial value; a column of `$0.000` or `0` means the runner did not emit that field. The metric panel above the table reads cleanly without explanation; a cryptic metric id needs a `label`.

Fix any of these in `_state.json` / the runner's `grade` output and rebuild.
