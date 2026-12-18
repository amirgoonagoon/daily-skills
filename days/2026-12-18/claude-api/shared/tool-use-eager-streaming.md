# Eager Input Streaming — Detail

Mechanics behind the default rule in `tool-use-concepts.md` § Eager input streaming: per-language syntax, exception handling, error-result construction, and platform availability. Open this when implementing or debugging streamed tool inputs.

## Example tool definition

```json
{
  "name": "write_file",
  "description": "Write text to a file",
  "eager_input_streaming": true,
  "input_schema": {
    "type": "object",
    "properties": {
      "path": {"type": "string"},
      "contents": {"type": "string", "description": "Full file contents"}
    },
    "required": ["path", "contents"]
  }
}
```

## Setting it per language

- Python tool runner: `@beta_tool(eager_input_streaming=True)` passes it through.
- TypeScript: `betaZodTool()` has no option for it — spread the field onto the returned tool: `{ ...betaZodTool({ name, description, inputSchema, run }), eager_input_streaming: true }`.
- Go/Java/Ruby/C#/PHP: the field is on the tool param type (`EagerInputStreaming`, `.eagerInputStreaming(true)`, `eager_input_streaming:`).

## Exceptions the SDKs do raise

The tolerant partial-JSON parsers swallow most malformed input (see the main doc), but JSON they cannot parse at all still raises. Guard that error, and only that error:

- **Python** raises `ValueError` from the stream iterator — wrap the `with client.messages.stream(...)` block.
- **TypeScript** materializes the input at `content_block_stop`, so the error rejects whatever you are awaiting at that moment — the `for await (const event of stream)` loop if you iterate events, otherwise `await stream.finalMessage()`. Wrap the whole consumption of the stream (iteration and final read together), as the Python guidance wraps the whole `with` block.
- **Tool runners** surface the same error from their iteration — wrap the loop.
- Catch only that JSON error; rethrow the SDK's typed API errors (`RateLimitError`, `AuthenticationError`, ...) so an auth or rate-limit failure is not mistaken for bad JSON. Cap retries.

## Returning invalid input for retry

Error result for a validation failure while holding the `tool_use` block (manual loop after `finalMessage()` / `get_final_message()`, raw SSE):

```json
{
  "type": "tool_result",
  "tool_use_id": "toolu_01...",
  "is_error": true,
  "content": "{\"INVALID_JSON\": \"<the unparseable input you received>\"}"
}
```

When the SDK raised before the block completed (Python stream, either tool runner), there is no `tool_use_id` to answer, so re-issue the request instead.

Build that wrapper with the JSON library (not string concatenation) so quotes in the bad input are escaped. With the buffered default the server would have delivered the same broken parameter as a single string value instead; eager mode moves that failure to the client, it does not create it.

## Availability

Claude API, Claude Platform on AWS, Vertex AI, and Microsoft Foundry for all current models (`platform-availability.md`). On Amazon Bedrock only the newer serving stack accepts the field (Opus 4.7 / 4.8 / 5, Fable 5, Sonnet 4.6 / 5); older Bedrock deployments (Opus 4.5 / 4.6, Sonnet 4.0 / 4.5, Haiku 4.5) return 400 on the unknown field — drop it there. `platform-availability.md` is the source of truth for this list. Any proxy or gateway in front of the API may likewise reject it; if the user's code points at a custom `base_url`, leave it off unless they confirm the upstream is the real API.
