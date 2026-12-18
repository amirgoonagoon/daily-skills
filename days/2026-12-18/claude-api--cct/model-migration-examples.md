# Model Migration — Code Examples and Extended Reference

Detail file for `shared/model-migration.md`. Open for the worked code examples, the prefill-replacement table, Sonnet 4.6 effort starting points, beta-header and older-model details, Task Budgets code, and Opus 4.7 capability notes. The main file states each rule; this file shows it.

## Sonnet 4.5 → Sonnet 4.6: effort starting points

Sonnet 4.6 defaults `effort` to `high` (4.5 had no such parameter), so set it explicitly:

| Workload | Start at | Notes |
|---|---|---|
| Chat, classification, content generation | `low` | With `thinking: {"type": "disabled"}` you'll see similar or better performance vs. Sonnet 4.5 no-thinking |
| Most applications (balanced) | `medium` | The default sweet spot for quality vs. cost |
| Agentic coding, tool-heavy workflows | `medium` | Pair with adaptive thinking and a generous `max_tokens` (up to 64K with streaming — Sonnet 4.6's ceiling) |
| Autonomous multi-step agents, long-horizon loops | `high` | Scale down to `medium` if latency/tokens become a concern |
| Computer-use agents | `high` + adaptive | Sonnet 4.6's best computer-use accuracy is on adaptive + high |

Non-thinking chat workloads:

```python
client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=8192,
    thinking={"type": "disabled"},
    output_config={"effort": "low"},
    messages=[{"role": "user", "content": "..."}],
)
```

## Adaptive thinking (Opus 4.6 / Sonnet 4.6)

```python
# Old (still works on older models, deprecated on 4.6)
response = client.messages.create(
    model="claude-sonnet-4-5",
    max_tokens=16000,
    thinking={"type": "enabled", "budget_tokens": 8000},
    messages=[...]
)

# New (Opus 4.6 / Sonnet 4.6)
response = client.messages.create(
    model="claude-opus-4-6",  # or "claude-sonnet-4-6"
    max_tokens=16000,
    thinking={"type": "adaptive"},
    output_config={"effort": "high"},  # optional: low | medium | high | max
    messages=[...]
)
```

Transitional escape hatch — manual thinking kept briefly on 4.6 for a hard ceiling while `effort` is tuned (`budget_tokens` must be strictly less than `max_tokens`):

```python
# Transitional only — deprecated, plan to remove
client.messages.create(
    model="claude-sonnet-4-6",
    max_tokens=16384,
    thinking={"type": "enabled", "budget_tokens": 8192},  # must be < max_tokens
    output_config={"effort": "medium"},
    messages=[...],
)
```

## Prefill replacements (Opus 4.6 / Sonnet 4.6)

Final-assistant-turn prefills return 400 on both 4.6 models; assistant messages elsewhere (few-shot) still work. Pick by what the prefill was doing:

| Prefill was used for | Replacement |
|---|---|
| Forcing JSON / YAML / schema output | `output_config.format` with a `json_schema` — see example below |
| Forcing a classification label | Tool with an enum field containing valid labels, or structured outputs |
| Skipping preambles (`Here is the summary:\n`) | System prompt instruction: *"Respond directly without preamble. Do not start with phrases like 'Here is...' or 'Based on...'."* |
| Steering around bad refusals | Usually no longer needed — 4.6 refuses far more appropriately. Plain user-turn prompting is sufficient. |
| Continuing an interrupted response | Move continuation into the user turn: *"Your previous response was interrupted and ended with `[last text]`. Continue from there."* |
| Injecting reminders / context hydration | Inject into the user turn instead. For complex agent harnesses, expose context via a tool call or during compaction. |

```python
# Old (fails on Opus 4.6 / Sonnet 4.6) — prefill forcing JSON shape
messages=[
    {"role": "user", "content": "Extract the name."},
    {"role": "assistant", "content": "{\"name\": \""},
]

# New — structured outputs replace the prefill
response = client.messages.create(
    model="claude-opus-4-6",
    max_tokens=1024,
    output_config={"format": {"type": "json_schema", "schema": {...}}},
    messages=[{"role": "user", "content": "Extract the name."}],
)
```

## Streaming above ~16K `max_tokens`

```python
with client.messages.stream(model="claude-opus-4-6", max_tokens=64000, ...) as stream:
    message = stream.get_final_message()
```

Ceilings: Sonnet 4.6 and Haiku 4.5 cap at 64K; Opus 4.6 alone reaches 128K.

## Beta headers to remove on 4.6

Leaving them in is harmless but misleading; removing them lets you move from `client.beta.messages.create(...)` back to `client.messages.create(...)`.

| Header | Status on 4.6 | Action |
|---|---|---|
| `effort-2025-11-24` | Effort parameter is GA | Remove |
| `fine-grained-tool-streaming-2025-05-14` | GA | Remove |
| `interleaved-thinking-2025-05-14` | Adaptive thinking enables interleaved thinking automatically | Remove when using adaptive thinking; still functional on Sonnet 4.6 *with* manual extended thinking, but that path is deprecated |
| `token-efficient-tools-2025-02-19` | Built in to all Claude 4+ models | Remove (no effect) |
| `output-128k-2025-02-19` | Built in to Claude 4+ models | Remove (no effect) |

```python
# Before
response = client.beta.messages.create(
    model="claude-opus-4-5",
    betas=["interleaved-thinking-2025-05-14", "effort-2025-11-24"],
    ...
)

# After
response = client.messages.create(
    model="claude-opus-4-6",
    thinking={"type": "adaptive"},
    output_config={"effort": "high"},
    ...
)
```

## Coming from 3.x / 4.0 / 4.1 → 4.6

Apply the 4.6 changes plus these. Users already on Opus 4.5 / Sonnet 4.5 can skip this section.

**Sampling: `temperature` OR `top_p`, not both** — passing both errors on every Claude 4+ model:

```python
# Old (3.x only — errors on 4+)
client.messages.create(temperature=0.7, top_p=0.9, ...)

# New
client.messages.create(temperature=0.7, ...)  # or top_p, not both
```

**Tool versions.** Legacy versions are not supported on 4+. Both the `type` and the `name` field change — `text_editor_20250728` and `str_replace_based_edit_tool` are a pair; updating one without the other 400s. Also remove the `undo_edit` command:

| Old | New |
|---|---|
| `text_editor_20250124` + `str_replace_editor` | `text_editor_20250728` + `str_replace_based_edit_tool` |
| `code_execution_*` (earlier versions) | `code_execution_20250825` |
| `undo_edit` command | *(no longer supported — delete call sites)* |

```python
# Before
tools = [{"type": "text_editor_20250124", "name": "str_replace_editor"}]

# After — BOTH fields change
tools = [{"type": "text_editor_20250728", "name": "str_replace_based_edit_tool"}]
```

**`refusal` stop reason (Claude 4+).** Add a branch if the code only handles `end_turn` / `tool_use` / `max_tokens`:

```python
if response.stop_reason == "refusal":
    # Surface the refusal to the user; do not retry with the same prompt
    ...
```

**`model_context_window_exceeded` stop reason (4.5+).** Distinct from `max_tokens`: the *context window* limit was hit, not the requested output cap:

```python
if response.stop_reason == "model_context_window_exceeded":
    # Context window exhausted — compact or split the conversation
    ...
elif response.stop_reason == "max_tokens":
    # Requested output cap hit — retry with higher max_tokens or stream
    ...
```

**Trailing newlines in tool-call string parameters (4.5+).** 4.5 and 4.6 preserve trailing newlines older models stripped. Exact string matching against tool-call `input` values (e.g. `if name == "foo"`) can break on `"foo\n"`; normalizing with `.rstrip()` on the receiving side is usually the simplest fix.

**Haiku rate limits reset between generations.** Haiku 4.5 has its own rate-limit pool separate from Haiku 3 / 3.5. Check your tier's Haiku 4.5 limits at [API rate limits](https://platform.claude.com/docs/en/api/rate-limits) — a quota that comfortably served Haiku 3.5 traffic may need a tier bump for the same volume on 4.5.

## Opus 4.7 code changes

Extended thinking removed; sampling parameters removed:

```python
# Before (Opus 4.6)
client.messages.create(
    model="claude-opus-4-6",
    max_tokens=64000,
    thinking={"type": "enabled", "budget_tokens": 32000},
    messages=[{"role": "user", "content": "..."}],
)

# After (Opus 4.7)
client.messages.create(
    model="claude-opus-4-7",
    max_tokens=64000,
    thinking={"type": "adaptive"},
    output_config={"effort": "high"},  # or "max", "xhigh", "medium", "low"
    messages=[{"role": "user", "content": "..."}],
)

# Sampling — before (errors on Opus 4.7) / after
client.messages.create(temperature=0.7, top_p=0.9, ...)
client.messages.create(...)  # no sampling params
```

Thinking content is omitted by default on 4.7; opt back in per request (values: `"omitted"` default | `"summarized"`):

```python
thinking={"type": "adaptive", "display": "summarized"}
```

## Task Budgets (beta, Opus 4.7)

Requires beta header `task-budgets-2026-03-13`. Minimum `task_budget.total` is 20,000 tokens.

```python
client.beta.messages.create(
    betas=["task-budgets-2026-03-13"],
    model="claude-opus-4-7",
    max_tokens=64000,
    thinking={"type": "adaptive"},
    output_config={
        "effort": "high",
        "task_budget": {"type": "tokens", "total": 128000},
    },
    messages=[...],
)
```

## Opus 4.7 capability improvements

**High-resolution vision.** First Claude model with high-resolution image support: maximum **2576 pixels on the long edge** (up from 1568px on Opus 4.6 and prior), automatic — no beta header, no client-side opt-in. Coordinates returned map 1:1 to actual image pixels, so no scale-factor math is needed. Gains are largest on computer use and screenshot/artifact/document understanding; low-level perception (pointing, measuring, counting) and natural-image bounding-box localization and detection also improve.

**Image token cost.** Full-resolution images can use up to ~3× more image tokens than prior models (up to ~4784 tokens per image vs. the previous ~1,600-token cap). If the extra fidelity isn't needed, downsample client-side — but **do not add downsampling by default during a migration**; if unsure whether the pipeline needs the fidelity, ask the user. Use `count_tokens()` on representative images on Opus 4.7 to re-baseline before reacting to any measured cost shift.

**Knowledge work.** Meaningful gains where the model visually verifies its own output — `.docx` redlining, `.pptx` editing, programmatic chart/figure analysis (e.g. pixel-level data transcription via image-processing libraries). If prompts have scaffolding like *"double-check the slide layout before returning"*, try removing it and re-baselining.

**Memory.** Better at writing and using file-system-based memory; an agent with a scratchpad, notes file, or structured memory store across turns should improve at jotting down notes and leveraging them in future tasks.

**User-facing progress updates.** More regular, higher-quality interim updates during long agentic traces. If the system prompt has scaffolding like *"After every 3 tool calls, summarize progress"*, try removing it to avoid excessive user-facing text; if length or contents are miscalibrated, describe what updates should look like and give examples.

**Computer use.** Works across resolutions up to the 2576px / 3.75MP maximum. Sending images at **1080p** balances performance and cost; **720p** or **1366×768** are lower-cost options with strong performance. Test to find the ideal settings; experimenting with `effort` can also help tune behavior.

**Fast Mode.** Not available on Opus 4.7; Opus 4.6 Fast remains supported. When code uses a Fast Mode string, leave it unchanged with this comment and tell the user their options (stay on 4.6 Fast, or move latency-tolerant traffic to standard Opus 4.7) — do not rewrite it yourself:

```python
# Opus 4.7 has no Fast Mode — keeping on 4.6 Fast (caller's choice to switch to standard Opus 4.7).
model="claude-opus-4-6-fast",
```
