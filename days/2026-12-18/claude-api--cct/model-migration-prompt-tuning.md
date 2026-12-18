# Model Migration — Prompt-Behavior Changes and Tuning

Detail file for `shared/model-migration.md`. Open when a migration involves system-prompt edits or when behavior shifts after moving to the 4.6 family or Opus 4.7. These changes don't break code, but prompts tuned for earlier models may over- or under-trigger. All prompt edits are optional tuning, never mandatory — quote before/after to the user and offer them item-by-item.

## Opus 4.5 / 4.6 and Sonnet 4.6

**1. Aggressive instructions cause overtriggering.** Opus 4.5 and 4.6 follow the system prompt much more closely than earlier models. Prompts written to *overcome* the old reluctance are now too aggressive:

| Before (worked on 4.0 / 4.5) | After (use on 4.6) |
|---|---|
| `CRITICAL: You MUST use this tool when...` | `Use this tool when...` |
| `Default to using [tool]` | `Use [tool] when it would improve X` |
| `If in doubt, use [tool]` | *(delete — no longer needed)* |

If the model is now overtriggering a tool or skill, the fix is almost always to dial back the language, not to add more guardrails.

**2. Overthinking and excessive exploration (Opus 4.6).** At higher `effort` settings, Opus 4.6 explores more before answering. If that burns too many thinking tokens, lower `effort` first (`medium` is often the sweet spot) before adding prose instructions to constrain reasoning.

**3. Overeager subagent spawning (Opus 4.6).** Opus 4.6 has a strong preference for delegating to subagents. If it spawns one for something a direct `grep` or `read` would solve, add: *"Use subagents only for parallel or independent workstreams. For single-file reads or sequential operations, work directly."*

**4. Overengineering (Opus 4.5 / 4.6).** Both may add extra files, abstractions, or defensive error handling beyond what was asked. For minimal changes, prompt explicitly: *"Only make changes directly requested. Don't add helpers, abstractions, or error handling for scenarios that can't happen."*

**5. LaTeX math output (Opus 4.6).** Defaults to LaTeX (`\frac{}{}`, `$...$`) for math and technical content. For plain text, instruct: *"Format all math as plain text — no LaTeX, no `$`, no `\frac{}{}`. Use `/` for division and `^` for exponents."*

**6. Skipped verbal summaries (4.6 family).** More concise; may skip the summary paragraph after a tool call and jump to the next action. If you rely on those summaries, add: *"After completing a task that involves tool use, provide a brief summary of what you did."*

**7. "Think" as a trigger word (Opus 4.5 with thinking disabled).** When `thinking` is off, Opus 4.5 is particularly sensitive to the word *think* and may reason more than you want. Use `consider`, `evaluate`, or `reason through` instead.

## Opus 4.7 behavioral shifts

Opus 4.7 is more steerable than 4.6, so small prompt nudges usually close the gap.

**More literal instruction following.** Interprets prompts more literally and explicitly than Opus 4.6, particularly at lower effort levels. It will not silently generalize an instruction from one item to another, and will not infer requests you didn't make. The upside is precision and less thrash; it generally performs better for API use cases with carefully tuned prompts, structured extraction, and pipelines where predictable behavior matters. A prompt and harness review may be especially helpful.

**Verbosity calibrates to task complexity.** Scales response length to judged complexity rather than a fixed verbosity — shorter on simple lookups, much longer on open-ended analysis. If the product depends on a particular length or style, tune explicitly. To reduce verbosity: *"Provide concise, focused responses. Skip non-essential context, and keep examples minimal."* Target specific kinds of over-verbosity (e.g. over-explaining) directly. Positive examples showing the desired concision beat negative examples or "do not" instructions. Do **not** assume existing "be concise" instructions should be removed — test first.

**Tone and writing style.** More direct and opinionated, with less validation-forward phrasing and fewer emoji than Opus 4.6's warmer style. If the product relies on a specific voice, re-evaluate style prompts against the new baseline. For a warmer voice: *"Use a warm, collaborative tone. Acknowledge the user's framing before answering."*

**`effort` matters more than on any prior Opus.** Respects `effort` levels more strictly, especially at the low end. At `low` and `medium` it scopes work to what was asked — good for latency and cost, but on moderate tasks at `low` there is some risk of under-thinking.

- Shallow reasoning on complex problems → raise `effort` to `high` or `xhigh` rather than prompting around it.
- `effort` must stay `low` for latency → add targeted guidance: *"This task involves multi-step reasoning. Think carefully through the problem before responding."*
- At `xhigh` or `max`, set a large `max_tokens` so the model has room to think and act across tool calls and subagents; start at 64K and tune. (`xhigh` is a new effort level on Opus 4.7, between `high` and `max`.)

Adaptive-thinking triggering is also steerable. If the model thinks more often than wanted — which can happen with large or complex system prompts — add: *"Thinking adds latency and should only be used when it will meaningfully improve answer quality — typically for problems that require multi-step reasoning. When in doubt, respond directly."*

**Uses tools less often by default.** Tends to use tools less and reasoning more than 4.6 — better in most cases, but products that rely on tools (search/retrieval, function-calling, computer-use steps) can see tool-use rate drop. Two levers:

- **Raise `effort`** — `high` or `xhigh` show substantially more tool usage in agentic search and coding, and are especially useful for knowledge work.
- **Prompt for it** — be explicit in tool descriptions or the system prompt about when and how to use the tool, and encourage erring toward using it: *"When the answer depends on information not present in the conversation, you MUST call the `search` tool before answering — do not answer from prior knowledge."*

**Fewer subagents by default.** Tends to spawn fewer subagents than 4.6; give explicit guidance on when delegation is desirable. For a coding agent: *"Do NOT spawn a subagent for work you can complete directly in a single response (e.g. refactoring a function you can already see). Spawn multiple subagents in the same turn when fanning out across items or reading multiple files."*

**Design and frontend coding.** Stronger design instincts than 4.6, with a consistent default house style: warm cream/off-white backgrounds (around `#F4F1EA`), serif display type (Georgia, Fraunces, Playfair), italic word-accents, and a terracotta/amber accent. Reads well for editorial, hospitality, and portfolio briefs; feels off for dashboards, dev tools, fintech, healthcare, or enterprise apps — and it appears in slide decks as well as web UIs.

The default is persistent: generic instructions ("don't use cream," "make it clean and minimal") tend to shift the model to a different fixed palette rather than producing variety. Two approaches work reliably:

1. **Specify a concrete alternative.** The model follows explicit specs precisely — give exact hex values, typefaces, and layout constraints.
2. **Have the model propose options before building.** This breaks the default and gives the user control: *"Before building, propose 4 distinct visual directions tailored to this brief (each as: bg hex / accent hex / typeface — one-line rationale). Ask the user to pick one, then implement only that direction."*

If the caller previously relied on `temperature` for design variety, use approach (2) — it produces meaningfully different directions across runs.

Opus 4.7 also needs less frontend-design prompting than previous models to avoid generic "AI slop" aesthetics; where earlier models needed a lengthy anti-slop snippet, a much shorter nudge works alongside the variety approaches: *"NEVER use generic AI-generated aesthetics like overused font families (Inter, Roboto, Arial, system fonts), cliched color schemes (particularly purple gradients on white or dark backgrounds), predictable layouts and component patterns, and cookie-cutter design that lacks context-specific character. Use unique fonts, cohesive colors and themes, and animations for effects and micro-interactions."*

**Interactive coding products.** Token usage and behavior can differ between autonomous, asynchronous coding agents with a single user turn and interactive, synchronous ones with multiple user turns: Opus 4.7 tends to use more tokens in interactive settings, primarily because it reasons more after user turns. This can improve long-horizon coherence, instruction following, and coding capabilities in long sessions, but with more token usage. For both performance and efficiency, use `effort: "xhigh"` or `"high"`, add autonomous features (like an auto mode), and reduce required human interactions. Specify the task, intent, and relevant constraints upfront in the first human turn — well-specified descriptions upfront maximize autonomy and intelligence while minimizing extra tokens after user turns; ambiguous or underspecified prompts conveyed progressively tend to reduce token efficiency and sometimes performance.

**Code review.** Meaningfully better at finding bugs than prior models, with higher recall and precision. But a harness tuned for an earlier model may initially show *lower* recall — a harness effect, not a capability regression. When a review prompt says "only report high-severity issues," "be conservative," or "don't nitpick," Opus 4.7 follows it more faithfully: it investigates just as thoroughly, identifies the bugs, then declines to report findings below the stated bar. Precision rises; measured recall can fall.

Recommended prompt language: *"Report every issue you find, including ones you are uncertain about or consider low-severity. Do not filter for importance or confidence at this stage — a separate verification step will do that. Your goal here is coverage: it is better to surface a finding that later gets filtered out than to silently drop a bug. For each finding, include your confidence level and an estimated severity so a downstream filter can rank them."*

This can be used without an actual second step, but moving confidence filtering out of the finding step often helps. If the harness has a separate verification/dedup/ranking stage, tell the model its job at the finding stage is coverage, not filtering. If single-pass self-filtering is wanted, be concrete about the bar rather than qualitative ("important") — e.g. *"report any bugs that could cause incorrect behavior, a test failure, or a misleading result; only omit nits like pure style or naming preferences."* Iterate on prompts against a subset of evals to validate recall or F1 gains.
