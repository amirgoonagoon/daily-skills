# Tool Use Concepts

Tool-use foundations. Code: `python/`, `typescript/`, other language folders. Tool exposure, long-run context, caching: `agent-design.md`. Detail files below.

## User-Defined Tools

### Tool Definition Structure

Tool Runner (beta) schemas are generated from function signatures (Python), Zod schemas (TypeScript), annotated classes (Java), `jsonschema` struct tags (Go), or `BaseTool` subclasses (Ruby). Raw JSON schema — name, description, `input_schema` — is for the manual approach (including PHP's `BetaRunnableTool`, a run closure around a hand-written schema) or SDKs without a runner:

```json
{"name": "get_weather", "description": "Get current weather for a location",
 "input_schema": {"type": "object", "required": ["location"], "properties": {
   "location": {"type": "string", "description": "City and state, e.g., San Francisco, CA"},
   "unit": {"type": "string", "enum": ["celsius", "fahrenheit"], "description": "Temperature unit"}}}}
```

- Descriptive names (`get_current_weather`, not `weather`); describe each property; `enum` for fixed sets; `required` only for truly required params, others optional with defaults.
- Descriptions decide when Claude calls: be **prescriptive about *when***, not just what (e.g. "Call this when the user asks about current prices or recent events") — on recent Opus models, which reach for tools conservatively, trigger conditions measurably lift should-call rate.
- Keep the set focused (too many tools confuse the model) and test usage across scenarios. Sample calls in the definition reduce parameter errors on complex schemas: `https://platform.claude.com/docs/en/agents-and-tools/tool-use/implement-tool-use`

### Eager input streaming (default for streaming requests with client tools)

By default the API **buffers and validates each parameter** before any `input_json_delta` — invisible for small inputs, but a file/document parameter arrives only when fully generated (20K tokens = minutes of silence). `eager_input_streaming: true` streams fragments as generated (first immediately, fragments longer); events are unchanged, only timing and the validation guarantee change.

**Default rule:** on streamed requests (`client.messages.stream(...)`, `stream=True`, streaming tool runner) with user-defined tools, set it on each. Never on non-streaming requests (ignored), server tools (`web_search`, `code_execution`, `mcp_toolset` — invalid field), or clients that can't handle invalid JSON. Per-language syntax, exception mechanics, and availability (older Bedrock/proxies reject it) are in `tool-use-eager-streaming.md`.

**Cost:** no server validation/coercion, so `partial_json` may truncate at `max_tokens` or be invalid JSON — and the SDKs' tolerant parsers often return a silently truncated object (unescaped inner quote ends the string; trailing garbage dropped) instead of raising. Always:

1. **Validate parsed input against the schema before running.** Typed helpers do it and never call `run` on failure (`betaZodTool`, typed `@beta_tool`, Java annotated classes, Go struct tags, Ruby `BaseTool`); raw helpers don't (TS `betaTool()`, PHP `BetaRunnableTool` — validate in `run` or leave eager off). Manual loop: validate yourself (`safeParse`, pydantic, type checks), treat failure as invalid JSON. Raw SSE/cURL: strict `JSON.parse`, then validate.
2. `stop_reason == "max_tokens"` with a `tool_use` present = truncated input (it usually parses as a valid partial object): retry with higher `max_tokens`, don't run. `stop_reason == "refusal"` can also cut a `tool_use` mid-input: never execute that turn's tools.
3. Guard the JSON exceptions the SDKs do raise (detail file), catching only that error, never typed API errors; cap retries.
4. Validation failure with the block in hand: return raw text as an `is_error` `tool_result` (`INVALID_JSON`, built via the JSON library) for Claude to retry. SDK raised before the block completed: no `tool_use_id` exists, re-issue the request.

### Tool Choice Options

| Value | Behavior |
|---|---|
| `{"type": "auto"}` | Claude decides whether to use tools (default) |
| `{"type": "any"}` | Claude must use at least one tool |
| `{"type": "tool", "name": "..."}` | Claude must use the specified tool |
| `{"type": "none"}` | Claude cannot use tools |

Any `tool_choice` value can also include `"disable_parallel_tool_use": true` to force at most one tool per response; by default Claude may request multiple calls in one response.

**Fable 5.1, Mythos 5.1, Opus 5.5, and Sonnet 5.5 reject forced tool use** — `any`/`tool` return 400 (`tool_choice: type "tool" and "any" are not supported for this model.`, also on `count_tokens` and Batches); Fable 5 and Opus 5 accept them. There, use `auto`, state the expectation in the prompt ("Use the get_weather tool to answer"), verify a call was made and retry if not; `strict: true` keeps the schema-valid-arguments guarantee, or use structured outputs (`output_config.format`) if the forced call only extracted JSON. `auto`/`none` are unaffected, `disable_parallel_tool_use` with `auto` still caps at one call, and `any`+`strict` applies only where forced use is supported. See `model-migration.md` -> Migrating to Claude Fable 5.1.

### Tool Runner vs Manual Loop

**Tool Runner (default for any custom-tool agent):** the SDK runs the loop until Claude stops calling tools. Python, TypeScript, Java, Go, Ruby, PHP, C# (beta); Python MCP conversion helpers (tools/prompts/resources) in `anthropic.lib.tools.mcp` (`python/claude-api/tool-use.md`).

Not a black box: each iteration yields the assistant message *before* tools run, so "I need control" rarely justifies a manual loop.

- **Approval gating** — gate in the run function (return "user declined"), or inspect the yielded call and override the pending request with `set_messages_params()` / `setMessagesParams()` / `append_messages()` / `pushMessages()` before execution; it auto-runs your function only if you don't intervene.
- **Error interception / result modification** — inspect or mutate the result before it returns (`generate_tool_call_response()` / `generateToolResponse()`; e.g. add `cache_control`, transform output).
- **Per-turn retries / param changes** — e.g. bump `max_tokens`, re-run a truncated turn; bound with `max_iterations`. Streaming and automatic compaction are supported.

Hooks are SDK helpers, not API parameters (exact names via `live-sources.md` SDK repos, `tools.md`/`helpers.md`; setup in `python/`/`typescript/` `tool-use.md`). No Zod/Pydantic required (`betaTool()`/`@beta_tool` take raw JSON Schema); the final turn is *easier* to detect — iteration ends when tool calls stop (one-shot: `until_done()`/`runUntilDone()`/`RunToCompletion()`).

**Manual loop** only to own the *entire* loop: control the runner doesn't expose (custom transport, request shapes the SDK can't build, per-token streaming where the runner lacks it), no beta dependency, or flow that doesn't fit per-turn hooks. Approval, logging, interception, modification, and conditional execution do **not** require it. Loop until `stop_reason == "end_turn"`, append the full `response.content`, match each `tool_result` to its `tool_use_id`.

> **Security:** the runner auto-executes tool functions on Claude's request. Validate inputs and gate destructive/side-effecting operations (emails, database writes, payments) behind human approval — in the run function, via the yielded message, or inline in a manual loop.

**`pause_turn` (server-side tools):** the server-side sampling loop defaults to 10 iterations; hitting it returns `stop_reason: "pause_turn"`. Re-send the user message + assistant response in a new request and the server resumes — do NOT add a "Continue." message; the trailing `server_tool_use` block triggers resume. Cap with `max_continuations` (e.g. 5). Guide: `https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons`. Runners do not auto-resume it (as of `@anthropic-ai/sdk` 0.110.0 / `anthropic` 0.116.0) — it ends the runner as the final message, no error; resume code/pattern in `tool-use-server-tools.md`.

### Handling Tool Results

On a `tool_use` block: execute with the given input, return a `tool_result`, continue. Failures: `"is_error": true` plus an informative message — Claude adapts or asks. Multiple calls in one response: handle all, return every result in a single `user` message.

## Server-Side Tools

Run on Anthropic's infrastructure — declare in `tools`, execute nothing client-side. Specs, examples, advisor tables: `tool-use-server-tools.md`.

### Code Execution

Sandboxed container (no internet, Python 3.11, persists 30 days, reusable via `container_id`); declare `{"type": "code_execution_20260120", "name": "code_execution"}` with no schema. Claude gains `bash_code_execution` and `text_editor_code_execution`; responses interleave `text`, `server_tool_use`, and `*_tool_result` blocks (check `return_code`). Specs, libraries, pricing, upload types: `tool-use-server-tools.md`. Sanitize downloaded filenames with `os.path.basename()`/`path.basename()` into a dedicated directory (path traversal).

### Web Search and Web Fetch

Declare `{"type": "web_search_20260209", "name": "web_search"}` and/or `{"type": "web_fetch_20260209", "name": "web_fetch"}`. The `_20260209` versions have built-in **dynamic filtering** (Opus 5.5 / 5 / 4.8 / 4.7 / 4.6, Fable 5, Sonnet 5.5 / 5 / 4.6): Claude writes and runs code to filter results before they reach context, improving accuracy and token efficiency — automatic, no separate `code_execution` or beta header. `web_search_20250305` remains available without it. Add standalone `code_execution` only for your own purposes (analysis, files, visualization); beside `_20260209` web tools it creates a second environment that can confuse the model.

### Programmatic Tool Calling and Tool Search

Programmatic tool calling: Claude composes chained calls into a container script; results return to the code, not Claude's context, and only final output reaches Claude — for many calls or large intermediates to filter first. Docs: `https://platform.claude.com/docs/en/agents-and-tools/tool-use/programmatic-tool-calling`

Tool search lets Claude discover tools from large libraries without loading every definition into context (many tools, few relevant per request); discovered schemas are appended, not swapped in, preserving the prompt cache (`agent-design.md` § Caching for Agents). Docs: `https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool`

### Advisor (Beta)

Faster, cheaper **executor** (top-level `model`) + higher-intelligence **advisor** (tool's `model`) consulted mid-generation; executor generates most tokens. Availability: `platform-availability.md`.

```json
{"type": "advisor_20260301", "name": "advisor", "model": "claude-opus-4-8"}
```

Optional: `max_uses` (cap; exceeding returns `advisor_tool_result_error`/`max_uses_exceeded` content), `max_tokens` (bounds advisor thinking+text; at cap `stop_reason: "max_tokens"` + truncation note + remaining-budget block), `caching` (`{"type": "ephemeral", "ttl": "5m"|"1h"}`, default `"5m"`; each call writes an entry later calls read; omitted = uncached).

**Advisor must be at least as capable as executor**, else `400 invalid_request_error` (pairing table in `tool-use-server-tools.md`). Switch on `advisor_tool_result.content` type: `advisor_result` (`text`, plaintext), `advisor_redacted_result` (`encrypted_content` — Opus 5.5/5, Fable 5.1/5, Mythos 5.1/5, Sonnet 5.5, Haiku 5.5; unreadable, replay only, so unconditional `.text` reads get nothing), or `advisor_tool_result_error` (`error_code`; full table in the detail file).

Call via `client.beta.messages.create(...)`, `betas=["advisor-tool-2026-03-01"]`. Append full `response.content` including advisor blocks each turn; removing the tool while history holds those blocks returns 400. On Managed Agents it is a `{"type": "advisor", "model"}` multiagent-roster entry instead — no `max_uses`/`max_tokens`/`caching`, advice as thread events (`managed-agents-multiagent.md` -> Advisor).

## Mid-conversation tool changes (Beta)

**Beta `mid-conversation-tool-changes-2026-07-01`; Opus 5 / 5.5 / 4.8, Fable 5 / 5.1, Mythos 5 / 5.1, Sonnet 5.5 — not Sonnet 5, not Microsoft Foundry** (`platform-availability.md`). Normally `tools` is fixed for the conversation — editing it invalidates the whole prompt cache (`prompt-caching.md` § Invalidation hierarchy); this adds/removes tools between turns with the cached prefix intact. Both are blocks on a `{"role": "system", ...}` message in `messages[]`, referencing a tool by `tool_reference`:

```python
# Removal — immediately before an assistant message, or last in messages.
{"role": "system", "content": [{"type": "tool_removal", "tool": {"type": "tool_reference", "name": "get_weather"}}]}
# Addition — surfaces a tool declared up front with defer_loading.
{"role": "system", "content": [{"type": "tool_addition", "tool": {"type": "tool_reference", "name": "get_forecast"}}]}
```

**An addable tool must already be in `tools[]` with `"defer_loading": True`** (known to the request, not in model context until surfaced). To change a definition: `tool_removal` on one request, updated `tools[]` entry on the next. Earlier preview header/shapes are deprecated. SDK typings lag — plain dicts in Python, `@ts-expect-error` in TypeScript. Versus tool search (*discovery* by Claude from a large library), this is *control*: the application declares the set changed (mode switch, new resource, revoked capability).

## Agent Skills (Messages API)

Task instructions/files Claude loads when relevant (pre-built `pptx`/`xlsx`/`pdf`/`docx`), via `container` + code execution — **not** Managed Agents (`client.beta.agents` etc.); availability: `platform-availability.md`. Every request needs: (1) `client.beta.messages.create(...)` with beta `code-execution-2025-08-25` (no `skills-2025-10-02` header — Skills is out of beta); (2) `container={"skills": [{"type": "anthropic", "skill_id": "<id>", "version": "latest"}]}`; (3) `tools=[{"type": "code_execution_20260521", "name": "code_execution"}]`. Generated files return Files API IDs; example in `tool-use-server-tools.md`.

## MCP Connector (Beta)

Claude calls remote MCP-server tools from the Messages API, Anthropic connecting server-side. Beta `mcp-client-2025-11-20`; availability: `platform-availability.md`. Required together: `mcp_servers` (`[{"type": "url", "url": "...", "name": "<server-name>", "authorization_token": "<optional>"}]`) and a `tools` entry `{"type": "mcp_toolset", "mcp_server_name": "<server-name>"}` whose name matches — omitting the toolset is a validation error, and every server needs exactly one toolset. Example, Go constant, `default_config`/`configs` in `tool-use-server-tools.md`.

## Client-Side Tools

### Computer Use

Client-side desktop control: your app provides the environment and executes actions; Anthropic processes screenshots/requests in real time, hosts/retains nothing. Current shape: **computer toolset**, GA on Claude API/Google Cloud, no beta header — `{"type": "computer_toolset_20260801"}`, no `name`/dimensions, optional `configs` to disable members (all 17 incl. `zoom` on by default). Calls are `tool_use` blocks named by member (`screenshot`, `left_click`, `type`, `zoom`, ...) with `"toolset_name": "computer"`, often several per turn; one `tool_result` per call echoing it (image only for `screenshot`/`zoom`, `OK` otherwise). Coordinates are full-screenshot pixel space, also after `zoom`; screenshots must fit image limits.

The earlier `computer_20251124` (beta `computer-use-2025-11-24`, `name: "computer"`, display dimensions, `input.action`) still works where offered — Bedrock, Claude Platform on AWS, and Foundry offer only the earlier betas — and the forms can't share a request. **Opus 5.5 accepts only the toolset** (400 otherwise; test migration on Opus 5, which accepts both). **Sonnet 5.5 accepts only the toolset on the Claude API/Google Cloud** (Bedrock still accepts `computer_20251124`; no platform accepts `computer_20250124`). Migration detail: `model-migration.md` Breaking change 4 for each model; full shapes in `tool-use-client-tools.md`; docs: `https://platform.claude.com/docs/en/agents-and-tools/computer-use/overview`

### Memory

Persistent `/memories` file directory across conversations (`view`, `create`, `str_replace`, `insert`, `delete`, `rename`); client-side storage you control, with Python/TypeScript/Java backend helpers. **Never store API keys, passwords, tokens, or secrets in memory files**; check PII rules (GDPR, CCPA) before persisting user data; reference implementations have no access control, so multi-user systems need per-user directories and authentication in the handlers. Examples: `https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool.md`

### Bash and Text Editor

Anthropic-defined, **schema-less**: declare `{"type": "bash_20250124", "name": "bash"}` / `{"type": "text_editor_20250728", "name": "str_replace_based_edit_tool"}` by type+name only, never an `input_schema`; a custom tool named `"bash"` has no built-in behavior. Client-executed (your code acts, returns `tool_result`); the API is stateless, so your app maintains the shell session/filesystem. Declarations per language and the command table: `tool-use-client-tools.md`.

> **Bash commands are untrusted model output:** isolate (container/VM/restricted user), **allowlist** executables, reject shell operators (`&&`, `|`, `;`, `` ` ``, `$()`), set timeouts/resource limits, log everything. A blocklist is not sufficient.
>
> **Text-editor `path` is untrusted:** canonicalize and confine to a fixed project root, rejecting `..`, symlinks, outside absolute paths, and URL-encoded traversal (`%2e%2e%2f`) — e.g. `pathlib.Path.resolve()` + `is_relative_to(root)`. Never `open()`/`writeFile`/`unlink` the raw path.

## Context Editing

Prunes stale tool results and thinking blocks as turns accumulate — removed, not summarized (unlike compaction), keeping the transcript lean and its structure intact. Beta `context-management-2025-06-27` on `client.beta.messages.*`; `context_management.edits` strategy `clear_tool_uses_20250919` (old tool results; `clear_tool_inputs: true` also clears `tool_use` params) or `clear_thinking_20251015`. Not compaction — that is `compact_20260112` with beta `compact-2026-01-12`. Docs: `https://platform.claude.com/docs/en/build-with-claude/context-editing`

## Structured Outputs

Constrain responses to a JSON schema with guaranteed valid, parseable output — not a separate tool, but two Messages API features: **JSON outputs** (`output_config.format`) and **strict tool use** (`strict: true`, guaranteeing valid tool parameters). Supported models and JSON Schema limits (`additionalProperties: false` required on all objects) are in `tool-use-client-tools.md`.

Prefer `client.messages.parse()` (auto-validates against your schema); with `messages.create()` use `output_config: {format: {...}}`, the canonical parameter — `output_format` is only an SDK convenience on some methods. New schemas pay one-time compilation, then a 24-hour cache. Refusals (`stop_reason: "refusal"`) may not match the schema and `max_tokens` may truncate it. Incompatible with citations (400) and message prefilling; works with Batches, streaming, token counting, extended thinking. Docs: `https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview`

## Detail Files

- `shared/tool-use-eager-streaming.md` — per-language syntax, JSON-exception handling, `INVALID_JSON`, Bedrock/proxy availability. Open when implementing/debugging streamed inputs, with `muse.read`.
- `shared/tool-use-server-tools.md` — container specs/libraries, `pause_turn` code, Skills/MCP examples, advisor tables. Open for those, with `muse.read`.
- `shared/tool-use-client-tools.md` — computer-use fields, bash/text-editor tables, structured-output limits. Open when wiring a client tool, with `muse.read`.


