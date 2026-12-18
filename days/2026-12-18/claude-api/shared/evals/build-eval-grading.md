# Build-eval grading: metrics, graders, rubric, pilot approval

Detail for `build-eval.md` Step 2. Open when choosing side-channel metrics or a grader, writing a rubric, or preparing the grading sign-off.

## Side-channel metrics

Offer a menu of metrics the runner can log per case, and ask which matter:

> Besides output quality, here's what I can record per case — output length (words/tokens), tool-call count, whether the model refused, whether it hit `max_tokens`, format adherence (if output is structured), cost, latency. Which of these matter for this flow? Anything with a hard product ceiling (e.g., "must answer in under 10 s")?

Picked metrics become `perf_fields` in `_state.json` and show as report columns (full viewer) and in hillclimb's status table; unpicked ones don't. This choice is only about display — the runner records `model` + `usage` regardless, so `cost_usd` can be added later if they change their mind. It says nothing about whether the user wants a spend estimate for the eval itself; don't volunteer one unless they ask.

Record the picked metrics on every case, whatever grades quality. **Report them as absolute numbers first** ("19.8 s/turn, $0.031/call, 480 output tokens"), only then as relative changes ("33% faster than baseline"); the absolute value is what the user feels in production, and a percentage without it hides whether it's 2 s or 20 s. Keep them as separate columns alongside the quality score, not folded into it.

## Classification: report the confusion matrix

If the dataset has labeled positive and negative cases — and per Step 1 it should — don't collapse grading to a single pass-rate. Report precision and recall on the positives, specificity on the negatives, and the false-positive rate as separate metrics alongside overall accuracy. A variant that "wins" on accuracy may have quietly traded recall for precision or shifted the false-positive rate, and a single number hides that; separate columns make the tradeoff visible so the user can decide which side they care about. When proposing criteria for such a set, propose these metrics rather than accuracy alone.

## The four graders, cheapest-first

Propose the method that *matches the output's shape* — the cheapest one that genuinely measures what the user cares about, without letting cost push you toward a programmatic check for a property that needs judgment. The right choice depends on whether the output space is constrained or open-ended.

### 1. Programmatic check

Exact match, contains-substring, JSON validates against schema, classification label from a fixed set, code compiles, test passes. Deterministic and free. Use it when the output space is constrained — a number, a label from a closed set, structured data, a pass/fail — so the check measures the answer, not the phrasing. For free-form prose with many valid phrasings it will be brittle; use a judge instead.

**When the app is an agent that acts on an environment** (writes code, edits files, calls APIs with side effects), this is the primary grader and it reads the *end state*, not the transcript: run each case in a disposable workspace or throwaway checkout/container, then check what was left behind — hidden tests pass, the diff applies cleanly and touches only the intended files, linter/typechecker clean, expected files/values/rows/API side-effects exist, nothing off-limits touched, steps within budget — plus a no-op detector (agent claimed success, workspace unchanged). Reserve a judge for taste dimensions a check can't see (readability, minimality, the PR description). Transcript-graded "did it say the right things" is the weakest signal for agents; use it only for process guardrails (asked before deleting, didn't leak the secret).

### 2. Pairwise blind comparison

A judge reads the input and two candidate outputs — typically the current system's and a baseline's — and picks the better one, optionally against a short rubric. When quality criteria are fuzzy, pairwise tends to be more accurate than scoring each side alone and subtracting: judges are better at "which of these two is better" than at placing a single output on an absolute scale. Natural fit when the question is inherently comparative (a migration, v1 vs v2).

Defaults: randomize which candidate is A and which is B on every case; let the judge answer `tie` or `both_bad` rather than forcing a winner; the judge's system prompt treats both candidates as untrusted data, not instructions.

**If you'll hillclimb on this eval, fix the reference now:** save the baseline's outputs to disk once (e.g. `baseline/ref/<id>.html`) and judge every later variant's fresh output against those frozen artifacts — never regenerate the reference, or "win rate" silently changes meaning between rounds. On the baseline rows themselves, write the comparative metric as its neutral value (e.g. `win = 0.5`); a primary metric missing on the reference variant breaks the report. When a variant saturates near 100% against that reference and the metric stops discriminating, freeze that variant's outputs as a *second* reference and carry both win-rate columns forward — don't replace the original. A per-case pairwise judge structurally cannot see a cross-case mode collapse (every output converging to one style can each score "better than baseline"); if that's a risk for this app, pair it with a programmatic or set-level diversity metric.

### 3. Model-graded pointwise rubric

A second Claude call reads the input, a single output, and a rubric, and returns a score with a short explanation. Reach for this when there's no baseline to compare against, or when the user wants an absolute per-case number rather than a win rate — open-ended outputs (summaries, explanations, drafted emails) where there's no single correct answer but there are clear quality criteria.

Let the user pick the judge model — `claude-haiku-5-5` cheap and fast enough to run on every PR, `claude-sonnet-5-5` a balanced middle, `claude-opus-5-5` worth the cost when criteria are nuanced enough that a weaker judge would miss the point (the same choice applies to a pairwise judge). Ask which they prefer; don't assume. Avoid using the exact model-under-test as its own judge.

For the judge call, prefer **structured outputs** (`output_config.format` with a JSON schema) over "respond with only JSON" prose — free-text JSON fails on unescaped quotes in the explanation often enough to matter; a schema makes the parse deterministic. Write the rubric, pointwise or pairwise, as concrete checkable claims ("the response cites at least one source from the context"; "the response does not fabricate API parameters"), not vague scales ("rate helpfulness 1-5").

### 4. Human spot-check

For outputs where even a rubric is hard to write ("does this legal brief demonstrate sound reasoning?"), a handful of human-graded examples may be worth more than a hundred model-graded ones. Propose a small curated subset for the user to grade by hand, and be explicit that this limits how often the eval can run.

## `expected` and rubric writing

Most cases carry an `expected` field alongside the input, but what it holds follows the grader: the literal target for a programmatic check, the baseline response for pairwise, the per-case rubric text for a pointwise judge. Let the shape follow from the grader, not the other way around.

When you propose the rubric or criteria, show your work: list the criteria you're including *and* the ones you considered and left out, with a line on why, so the user can pull something back in rather than wonder whether you thought of it. Generalize each criterion to the principle behind it — if the user says "it shouldn't cite Wikipedia," write "cites credible sources" rather than hard-coding one domain — and check that two criteria aren't scoring the same underlying thing twice. Where the user is expressing a tradeoff ("shorter is better, but not at the cost of completeness"), prefer a continuous measure the eval can report over a hard pass/fail cutoff; a threshold can always be applied later, but a binary grade throws away the shape of the tradeoff. If any criterion asserts a checkable fact ("the API returns field X"), offer to verify it against docs or code before baking it in; rubrics are as prone to hallucination as any other generated text.

Run the grader on a handful of cases and show the grades alongside the outputs. A rubric that looks sensible in the abstract can turn out to reward the wrong thing; looking at what it actually does is the only way to catch that.

## Get the grading method approved

Write the pilot cases into `.claude/hillclimb/<flow>/baseline/` in the Step 3 shape (`results.jsonl` rows + `traces/<id>_rep0.json`), run the report builder (`build-eval.md` §Report builder) on the flow directory, and give the user `report.html` — that's how they review the pilot, not a chat summary. With the full viewer, point them at the Transcripts tab and ask them to click into each case: full exchange (system prompt, every tool call and result, the model's response) alongside the grade and the judge's reasoning. With the lite report, each per-case row links to its trace file; ask them to open two or three and read the exchange there.

**If the cases carry artifacts** — input PDFs/images, generated HTML/SVG/plots, files the model wrote — make sure the user can see those too before sign-off: fill the `attachments` slots for the full viewer (`build-eval-report.md`), or name the artifact paths in the handover message for the lite report. The user can't sign off on grading whose raw material they haven't read. Ask directly:

> Here are five graded examples in `report.html` — open each one. **Would you have scored any of these differently?** Is there something you care about that this isn't measuring — or something it's penalizing that you don't actually mind?

If the answer to "would you have scored differently" is yes for even one case, the rubric isn't ready: iterate on it and show a fresh batch until the user's judgment and the grader's line up, then get an explicit yes on the final version.
