# Build-eval inputs: sourcing, sizing, approval format

Detail for `build-eval.md` Step 1. Open when sourcing cases, sizing the set, or preparing the inputs sign-off.

## Reusing what exists

**Whatever exists, use it; build only what's missing.** Wrap an existing grader, don't rewrite it; give an existing harness a thin adapter emitting `results.jsonl`/`traces/` in the Step 3 shape (that shape is the only contract the report needs — `report/SCHEMA.md`), don't replace it with the scaffold. Say which pieces you're reusing and which you're adding before writing anything.

**If there are cases:** read them, run `eval-audit.md` against cases, runner, and grader, and report per its §6 before deciding how much to reuse. Ask the user directly rather than inferring: are the inputs still representative of real traffic, and **where did the expected outputs come from** — human-written, human-verified, or a model's outputs (which model)? Gold derived from a model under comparison, the incumbent in a migration especially, makes reference-match scoring reward imitation of that model; say so and prefer a rubric or pairwise judge, or human-verify a sample first. If audit and user both trust it, start from it and reuse the grading. If only partly ("the inputs are fine but the grading is vibes"), keep the inputs and rebuild the grading. If not, treat it as one source among several.

## Sources, in priority order

Work down this list, using the first source available that the user is comfortable using:

1. **Production transcripts or logs** — highest fidelity. Ask where they live (Datadog, a database, S3, a logging endpoint) and whether you can pull a sample. Before pulling anything, confirm the source is **usable in practice**: *Is there a retention policy that will force you to delete this data? Does it contain PII that can't sit in a repo?* An eval built on data the user can't keep is one they can't re-run next quarter — worse than a synthetic one they can. If either answer is yes: store only the **identifiers** in the repo and fetch the real inputs at eval time (nothing sensitive lands on disk); have the user pull and anonymize a sample themselves; or rewrite each real input into a synthetic one preserving shape and difficulty but replacing identifying content, showing the rewrites before using them.
2. **Bug reports, support tickets, or "this went wrong" examples** — often the most valuable inputs. Ask if there's a channel or tracker where these collect.
3. **Hand-written by the user** — five to ten examples off the top of their head. Skewed toward what's salient rather than frequent, so a seed, not the whole set.
4. **Synthesized by you from the codebase** — read the system prompt, tool descriptions, docs, and tests, and generate candidates. Lowest fidelity; make that clear, and don't do it cold: first get three to five real examples (source 3) plus a sentence on what makes a case *hard* in this domain, then synthesize variations of those. Evals synthesized with nothing real to anchor on come out simplistic, and steering them afterwards costs more than writing cases would have.

## Sizing

Aim for fifteen to a hundred inputs for a first eval. Fewer than fifteen and one flaky case swings the score; well past a hundred and the user won't review them all, defeating the sign-off — for a big set, have them read a stratified sample and lean on `eval-audit.md` §1's programmatic checks for the rest. The set can grow later.

Caveat: if the user already knows they'll **hill-climb** on this eval, size the set against the change they hope to detect, not just reviewability — `eval-audit.md` §5 has the arithmetic (noise floor ~ `1/sqrt(n·reps)` for a pass-rate; 25 cases × 2 reps is about ±14 points). Show that number next to the improvement they'd act on and budget cases and reps together now: fifty-plus inputs with a random held-out slice, or fewer inputs with more reps, are two routes to the same resolution. Finding out after several paid rounds that the eval couldn't have seen the win is the expensive way.

## Approval format

Show the actual inputs — all of them, not a summary. Any observation about the set should be quantitative: counts, named cases, measured scores, not "looks reasonable." Default to a markdown file — a table (`id`, `tags`, `expected`, path of any attached file) followed by one section per case with the input text in a fenced block whose fence is longer than any run of backticks in that text (so a line of backticks in a case cannot close it) — and point the user at it; or, if the cases are already in the Step 3 row shape, run the report builder and hand over `report.html`. **Prefer whatever the user already uses to look at prompts and transcripts** — an existing viewer, a notebook they like, a markdown convention. Match their workflow; the point is that they actually read them.

Don't author an ad-hoc HTML page: inputs sourced from transcripts, tickets, and logs are untrusted text, and interpolating them into HTML you wrote is how a `<script>` in a support ticket ends up running in the reviewer's browser. The report builder escapes, sanitizes, and sandboxes case text; route through it or stay in markdown.

Ask:

> Here are the N inputs I'm proposing to use. Please skim them. Are these representative of what your app actually sees? Are there obvious cases missing, or cases in here that don't matter?

If you need the user to label or classify a specific case, quote its relevant lines in your question — don't send them hunting for "case 17."

Do not proceed until the user has looked and said yes. If they say "mostly, but...", fix the "but" and show them again. For production-sourced inputs, this is also the point to confirm they're comfortable with this exact set living in their repo. **This sign-off is what makes them trust the final number** — skipping it produces an eval that is technically runnable and practically ignored.
