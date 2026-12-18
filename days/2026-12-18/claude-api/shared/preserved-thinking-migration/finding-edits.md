# Preserved Thinking — Finding the Edits (Step 1 detail)

Detail for `shared/preserved-thinking-migration.md` Step 1. Open it when capturing request bodies, diffing consecutive pairs, or scanning/reading harness code for edits. Step numbers refer to that guide.

### 1.1 Capture what the harness actually sends

Capture the exact request bodies of a few normal conversations - every request, in send order, JSON as it went over the wire, including the assistant turns with their `thinking` blocks and `signature` values exactly as the API returned them. Include one conversation long enough to trigger compaction or truncation, one that connects a plugin or tool mid-session, and one resumed from storage or after a restart, where the product has them. Capture at the HTTP layer where possible (an SDK hook, a logging transport, a proxy) rather than from the application's own message objects - the second kind of capture hides exactly the re-serialization this check catches. If requests pass through a gateway, proxy, or model router on the way to the API, capture them as they leave that layer: a router can rewrite the system prompt, the tools, or the history after your code has built the request. Store one conversation per `.jsonl` file, one request body per line. Ten to thirty conversations are enough; they are also Step 2's test slice.

Capture the request body and the `anthropic-beta` header only - never `x-api-key` or `Authorization`; an MCP server's `authorization_token` in the body is sent as the harness sent it (the connector's tools are part of what the check compares), so capture with a test-scoped token and rotate it afterwards. The probe reads nothing else and warns when a capture carries a credential.

**Handling captures.** A capture is the conversation as the end users had it, and it cannot be redacted without breaking the measurement (the check compares the bytes). Keep captures outside the repository (or ignored by version control), never commit them or an eval set derived from them, run the scripts on a machine that may hold that data, and delete them when the work is done. The probe's `--json` output is safe to share - it holds request ids, statuses, entries, headers, digests, token counts and file names, no message content; error text for the conversation check's own 400s is stored as a reconstruction of their fixed form (the block path, the fixed clause, and the first-changed-message diagnostic - never the server line itself), and every other error is reduced to its type and field path because API validation messages can echo request values (the full text still prints on the terminal); `prefix_diff.py`'s output is not, because its attribution lines quote excerpts of the changed content.

If the application cannot capture bodies yet, adding that capture is itself the first diff of this workflow: it is the measurement channel for everything after it.

### 1.2 Diff consecutive pairs

```text
python3 shared/preserved-thinking-migration/prefix_diff.py captures/conversation-0001.jsonl
```

For each pair of consecutive requests the script reports `MATCH`, `MISMATCH` with a verdict in the API's vocabulary - `kind=system_changed; pattern=system_rerendered; sections=system; changed_validated=system.0` - and an attribution line that names the site and the first changed character:

```text
system[0] changed at char 53: "... Be concise." -> "... Be concise. Current time: 2026-09-02T15:04:05Z."
tools: lookup_order description changed at char 23: "...order by id." -> "...order by id. Today is 2026-09-02."
messages[2] (user) content[1] (text) removed: {"text":"<reminder>Answer in one sentenc...
messages[1..2] removed (assistant, user)
```

Two lines matter as much as the verdict. `replayed thinking blocks in the later request: N` - when N is 0 the pair proves nothing about preserved thinking (there was no block to check), which is common for the first pair of every conversation and for harnesses that strip thinking; and the `!` chain line (printed as `CHAIN-BREAK`, counted in the exit status), which is a break, not a warning - it fires when the already-sent turns come back with their thinking blocks changed in a way the API rejects: the kept blocks must be a contiguous window of the original sequence (dropping from the front, from the back, or both is fine), so a block removed from the middle, or a reorder, fails the block after the gap even though the rest of the prefix is untouched.

The comparison ignores what the API ignores: `cache_control` markers, string content versus a single text block, leading and trailing whitespace of a text block, whitespace-only text blocks, key order, the order of tools in the array (they are compared as a name-keyed set), a `defer_loading` tool that no tool result, tool-search result, or `tool_addition` has named yet, request parameters outside `system` / `tools` / `messages`, everything before the last server-side compaction block (the check restarts there; the diff says when it compared from one), and the thinking blocks themselves. Interior whitespace, `tool_use.input` bytes, tool-result text, image bytes, and everything else count. Treat the script's `pattern` as a guess in the API's words - the API's own header in Step 2 is the authority when the two differ.

### 1.3 Read the code

```text
python3 shared/preserved-thinking-migration/prefix_diff.py --scan path/to/repo
```

The scan prints `file:line` leads grouped by cause - timestamps and environment reads inside prompt builders, slicing of the messages array, tool lists mutated after session start, the opening message rebuilt from state, tool results trimmed after the fact, reminder tags stripped with a regex, thinking blocks filtered out, round trips through the app's own message model, media caps and URL re-signing. **They are regex leads, not findings**: read each one, and confirm it with the pair diff or the API's response before it goes in the report. The scan is optional; the checklist below is not. An application can always express an edit in words the patterns do not know, so a scan with no leads is not proof of compliance, and a scan with leads is a reading list - the pair diff is the instrument.

Whatever the scan finds, read these by hand - this checklist is the mandatory part of Step 1.3; they are where the edits hide:

- **Prompt assembly**: is anything in `system` or in the first user message computed per request - date or time, working directory, account or user line, git status, memory or instruction files re-read from disk, feature flags, model or client version strings, a token or turn counter?
- **Tool declaration**: is `tools` built from live state (connected MCP servers, plugins, permissions, a feature flag) so that it can differ between request 1 and request 2? Are descriptions or schemas rendered with anything dynamic?
- **History management**: any path that shortens, summarizes, reorders, or rewrites messages already sent - sliding windows, keep-last-N, client-side summaries, "micro-compaction" of old tool results, media caps, context-length recovery after an error - and whether any turns are replayed verbatim after a summary (that decides which recipe applies - `fixes.md`, or the betas section of `shared/preserved-thinking-migration/causes.md`).
- **Injection**: anything appended to a user turn for one request only (reminders, status lines, token counts) and removed or rebuilt on the next.
- **Modes**: does entering a mode (plan, read-only) swap the tool list or the system prompt in place? Withdraw and re-offer tools with `tool_removal` / `tool_addition`, and deliver the mode's instructions as an appended message.
- **Tools listed in the prompt**: are the callable tools named in the system prompt, behind one generic dispatcher tool? Then adding or removing one is a system prompt edit: keep the prompt fixed and announce each change in an appended message ("You can now call X").
- **Persistence and resume**: does the conversation round-trip through a database or an ORM, and does the replay rebuild messages from those objects rather than from the stored wire JSON? Does a restart, a resume, a deploy, or a new template version re-render the system prompt or the opening message?
- **Thinking handling**: does any code filter `thinking` / `redacted_thinking` blocks (a serializer that skips a block with empty `thinking` text counts: the text is empty by default and the `signature` carries the reasoning), reorder them, store their text truncated or re-wrapped (a modified thinking block is its own 400), or retry a 400 by stripping them without recording that it did?
- **Sessions**: can a thinking block from one conversation be replayed under another (shared session keys, multiplexed users)?

### 1.4 Name each edit and decide whether it is deliberate

For every pair-diff verdict and every confirmed lead, record: the cause in the API's words (the `pattern`), the site in the code, which traffic class it is on, and whether the edit is **deliberate** (a compaction the product relies on; a user-invoked reset that starts a new conversation) or **accidental** (a timestamp nobody needed in the system prompt; a plugin landing inline on request 2). Accidental edits are removed outright in Step 3. Deliberate ones are replaced by their append-only form, or - where none exists yet - measured and decided (Step 2's caveats in `measurement.md`, Step 3 in the main guide). The table under "Cause -> detection -> fix" in `shared/preserved-thinking-migration/causes.md` is the lookup for both: read that file now if you have not yet, and check every candidate against its "Keep list" before it goes in the report.
