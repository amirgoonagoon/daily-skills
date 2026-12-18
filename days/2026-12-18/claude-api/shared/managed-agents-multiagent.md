# Managed Agents - Multiagent Sessions

A coordinator agent can delegate to other agents within one session. All agents **share the container and filesystem**; each runs in its own **thread** - a context-isolated event stream with its own conversation history, model, system prompt, tools, MCP servers, and skills (from that agent's own config). Threads are persistent: the coordinator can send a follow-up to a subagent it called earlier and that subagent retains its prior turns.

The SDK sets the `managed-agents-2026-04-01` beta header automatically on all `client.beta.{agents,sessions}.*` calls; no additional header is required for multiagent. Platform guide: `https://platform.claude.com/docs/en/managed-agents/multiagent-orchestration.md`.

## When to use it - start with `self`, then add cheaper workers

**If the agent's work splits into independent pieces** - several sources to research, many files or records to process, anything shaped like "look into N things, then summarize" - or one piece would fill its context with reading, **use a multiagent session instead of one long single-threaded loop.** Each piece runs in its own thread in parallel in the same container; only reports come back, so the coordinator's context stays small. No orchestration code: delegation tools are automatic, and your client still creates one session and reads one stream. For work too big to hand out one task at a time (reviewing hundreds of documents, cross-checking many sources), dynamic workflows fit better than a roster - see § Dynamic workflows.

**Not for one question at a time.** An agent that answers questions or solves problems one at a time (Q&A over documents, a tutoring solver, a support agent) works out each answer itself: no roster of extra solvers, checkers, voters or auditors that redo or grade the same answer, and no client-side second pass - a re-check loop, another session or another model call - that checks it, votes on it or asks for another answer. This holds however strongly the request stresses accuracy; each extra pass multiplies every answer's cost. A non-model code check (e.g. each cited quote appears word for word in the source) is fine, as is resending a failing answer to the same session a few times at most. For accuracy, give it the documents and tools it needs, tell it in `system` to check its own work, and raise its effort above the model's default (`model: {"id": ..., "effort": ...}` - `shared/managed-agents-core.md` § Effort on the agent model). An advisor (§ Advisor) is a separate choice, not an extra pass. If the user explicitly asks for a checker, build it and say what it adds to every answer's cost. Delegating reading is still fine when one question needs many sources/files, and hundreds of documents can use dynamic workflows.

**Step 1 - the smallest useful roster is the agent itself.** Add a `multiagent` block whose only entry is `{"type": "self"}`. The coordinator can then hand self-contained sub-tasks to copies of itself - same model, system prompt, and tools, minus the ability to delegate further - and combine what they report. Nothing else changes; `sessions.create(agent=agent.id, environment_id=env.id)` is unchanged.

```python
agent = client.beta.agents.create(
    name="Research assistant",
    description="Researches a question end to end. A copy can be spawned to own one well-scoped sub-question.",
    model="claude-opus-5-5",
    system="You are a research assistant. When a request splits into independent sub-questions, delegate each to a copy of yourself, one self-contained task per copy, then verify and combine their reports.",
    tools=[{"type": "agent_toolset_20260401",
            "default_config": {"permission_policy": {"type": "auto"}},
            "configs": [{"name": n, "enabled": True} for n in ("web_fetch", "web_search")]}],  # research needs the web
    multiagent={"type": "coordinator", "agents": [{"type": "self"}]},  # the only change vs. a single agent
)
```

**Step 2 - move reading-heavy work to a cheaper model** (Claude Haiku 5.5, or Sonnet 5.5 when the worker needs more judgment): narrow `system`, only needed tools, listed next to `self`. A roster entry is only a reference - the worker runs on its own `model`/`system`/`tools`, billed at its own rates; the large model plans, checks, and synthesizes.

**Step 3 - add dedicated specialists** when sub-tasks call for different skills: each its own agent, rostered by ID next to `self` (one can be spawned many times, e.g. several read-only reviewers). The lead de-duplicates, checks findings against the source, and keeps integration and the summary. Same shape for a pipeline (extractor -> verifier -> lead writing `/mnt/session/outputs/`); put input/output paths in every task. Full Step 2/3 code: Detail Files.

- **Good fits:** parallel research across sources; reading large amounts without filling the coordinator's context; narrow specialists rather than one agent carrying every tool. **Poor fit:** a small single-step task - every delegation costs a round-trip and a re-briefing.
- **Write `name` and `description` for the coordinator to read.** It chooses whom to spawn from each entry's name and description (the `self` entry is listed under the coordinator's own name), so say what each agent is good at and what to hand it. Names must be unique across the roster; don't name an agent `self`.
- **Say how to delegate in the coordinator's `system` prompt** - what to hand off and to whom, how many at once, what to keep, what is too small (sample: `shared/model-migration.md`). Subagents see none of the coordinator's conversation, so each task carries its paths, constraints, and report format. Spawning returns immediately; the report arrives in a later turn.
- **Web domain lists layer, never widen:** a roster agent is bound by its own `allowed_domains`/`blocked_domains`, every caller's, and the coordinator's current lists (allow intersect, block union). Keep roster allow-lists inside the coordinator's, or every call fails `url_not_allowed` (see `shared/managed-agents-tools.md`).
- **Limits:** 1-20 roster entries (at most one `self`; each rostered agent can be spawned many times), one level of delegation (a roster member must not have its own `multiagent`), at most 25 child threads per session, idle ones included - archive finished threads if a long session needs more.

## Declare the roster on the coordinator

`multiagent` is a **top-level field** on `agents.create()`/`agents.update()` - **not** a `tools[]` entry, and nothing changes on `sessions.create()`: the roster is resolved from the coordinator's config. (The other variant, `{"type": "multiagent_20261001"}`, puts the roster under `subagents.predefined_agents`, turns dynamic workflows on unless `workflows` is `{"type": "disabled"}`, and turns delegating on unless `subagents` is disabled - for a roster only, use `coordinator`.)

```python
multiagent={
    "type": "coordinator",
    "agents": [
        reviewer.id,                                            # bare string - latest version
        {"type": "agent", "id": test_writer.id, "version": 4},  # pinned version
        {"type": "self"},                                       # the coordinator itself
    ],
}
```

Roster entries: a bare string references the latest version of a stored agent; `{type: "agent", id, version?}` omits `version` to pin the latest at coordinator save time; `{type: "self"}` spawns copies of the coordinator; `{type: "advisor", model}` is a model the primary thread consults mid-turn, at most one per roster (§ Advisor).

`agent_with_overrides` applies to the **coordinator and its `self` copies**; ID-referenced roster agents always use their as-created config. The coordinator gets `list_agents`/`send_to_agent` tools. **One level of delegation only**, enforced: rostering an agent with `multiagent` set (either type) is a validation error. **Inference geo pins must be roster-uniform** (`model.inference_geo` same on coordinator and every member, or all unset; mismatch is 400 at save and at session-create override).

## Dynamic workflows - for work too big to hand out one task at a time

When the job is too big to hand out one task at a time - reviewing hundreds of documents, cross-checking many sources, repeating the same step across many items - turn on **dynamic workflows**: the agent writes a plan that runs many agents in phases and combines what they return; the server carries out the plan in the background as a **workflow run**, so the agent can keep working or end its turn while the run goes on. This is `multiagent: {"type": "multiagent_20261001", "workflows": {"type": "enabled"}}` on the Managed Agents agent you are writing code for - not Claude Code's own dynamic workflows (its `Workflow` tool).

**If the user has said they do not want dynamic workflows** - in the request, or at any point while you build - leave them off, and say in your closing reply that they are off. For a roster only, use the `coordinator` type; if you use `multiagent_20261001`, write `workflows: {"type": "disabled"}`, because workflows are on by default on that type. A user who has said nothing has not said no: when the work is too big to hand out one task at a time, turn them on.

**What to tell the user.** In your closing reply, say the agent is built on Claude Managed Agents (if chosen because the project/CLAUDE.md/memory already uses it, say so). If workflows are on, say so, what they do here, that every run agent uses tokens so the session needs a budget, and how to turn them off.

**Choosing:** a roster fits several well-scoped tasks, cheaper workers, or specialists. Workflows fit more pieces than 25 child threads can hold at once - if a roster would batch the whole job, use workflows. Workflows combine with a roster (`subagents`) and advisor; a plan uses `workflows.predefined_agents` and agents it defines, not the roster. Neither fits simple or one-question-at-a-time agents.

**Configuration essentials** (full rules, TypeScript/`ant` forms, and update/merge semantics: Detail Files):
- `workflows.predefined_agents` lists up to 20 agents a plan may use (roster forms minus advisor). `inline_agents` defaults to enabled for both `workflows` and `subagents`; disabled requires at least one listed agent, or 400. Advisor is `advisor: {"type": "enabled", "model": ...}` - never a predefined entry. Create defaults: `workflows`/`subagents` enabled, `advisor` disabled.
- Turn off with `workflows: {"type": "disabled"}` in `agents.update()`; never `null` (restores enabled). Existing sessions copy the setting at create. An agent with `multiagent` set can't be rostered or predefined elsewhere.
- **Budget:** set it at session create (can't add later); runs pause at the budget, resume when raised/removed.
- Use the SDK's types (`BetaManagedAgentsMultiagent20261001Params`); on an older release ask to upgrade, else cURL/`ant` plus a note. Don't cast or silence the checker.

**Always add a conditional system-prompt line saying when to start a run** - no API starts one; the agent plans and decides from your `user.message`. Never "always use a workflow run". E.g. "When you're asked to review more than a few contracts, start a workflow run that reads them in parallel and combines the findings. Review one or two yourself, without a run." The prompt can also shape a run (second review of every item when a miss is costly, failure isolation, date/time to every agent, a time limit); exact wordings in Detail Files.

**What a run's agents get:** listed agents run with their own config; plan-defined agents get their system from the plan, the session model, and the session agent's tools/MCP/skills (all today, not promised), permission policies kept.

### Following a run

Follow a run via `workflow_run.*` events on the primary stream (also in the event list; no webhooks); the plan itself isn't returned. Track `workflow_run.created` to `workflow_run.status_ended` - `workflow_run.error` is not the end. After `status_ended` the agent takes a turn on an off-stream ending notice. **Work is done at the first `session.status_idle` with `stop_reason` `end_turn` and no run open**; other idles say nothing about the notice, and a paused run is still open. Limits: 1,000 threads per run, 24-hour default lifetime, 10 open runs per session. Payloads, phases, follow loops, reading the plan, interrupting, budget/archive handling: Detail Files.

## Threads, events, and previews

The session-level stream is the **primary thread**: coordinator trace plus condensed subagent activity (status transitions and cross-thread messages, not every tool call). Per-thread endpoints: `client.beta.sessions.threads.*` `.list`/`.retrieve`/`.archive`/`.events.list`/`.events.stream`. Each `SessionThread` has `id`, `status`, an `agent` snapshot, `parent_thread_id` (null for the primary), `workflow_run_id` (null except run threads), `archived_at`, optional `stats`/`usage`. Any thread `running` makes the session `running`. Max **25 child threads** including idle until archived; advisor/run threads exempt. Per-thread `usage.list_cost` doesn't sum to the session total, which is authoritative. The session budget is one shared cap; threads pause independently (`budget_reached`).

Multiagent events on the session stream: `session.thread_created`, `session.thread_status_running`, `session.thread_status_idle` (inspect its `stop_reason`), `session.thread_status_rescheduled`, `session.thread_status_terminated`, `agent.thread_message_sent`, and `agent.thread_message_received`. **Direction is relative to the thread whose stream carries the event**, not to the coordinator: the same delegated task is `_sent` on the primary stream and `_received` on the child's own stream, so `_received` does not mean "a subagent finished" on a child stream.

**Previews are thread-scoped and plain-text only.** A child's `event_deltas[]` previews arrive only on that child's stream, never cross-posted to the session stream. A subagent's reply to its coordinator rides `agent.thread_message_sent` and is never previewed, so a worker that only reports back streams no deltas; to preview it, its prompt must make it write the answer as a plain assistant message in its own thread first, then report. Full tables and field variants: Detail Files.

## Advisor

An `{"type": "advisor", "model": "<model id>"}` roster entry (exactly those two fields; on `multiagent_20261001`, the `advisor` member instead) gives the **primary thread** a model it can consult mid-turn for strategic guidance. It can sit alongside any roster forms, or be the only entry. Unlike the Messages API advisor tool (`advisor_20260301`), there are no `max_uses`, `max_tokens`, or `caching` fields, and advice arrives through thread events, not `advisor_tool_result` blocks.

Claude Opus 5.5, the default advisor, is redacted: the agent reads advice server-side, the client sees `[{"type": "redacted"}]`. Plaintext advice (e.g. `claude-opus-4-8`) requires the agent's model to be `claude-opus-4-8` or below; newer agents (Opus 5.5/5, Sonnet 5.5, Fable 5.1, Mythos 5.1) pair only with redacted advisors. Pairing is validated at save (agent not more capable than advisor; equals OK; invalid is 400).

At most one advisor, under the reserved name `anthropic.advisor`, echoed last. Only the primary thread consults it (invisible to `list_agents`/`send_to_agent`). Each consultation is a self-terminating thread; advice arrives as `agent.thread_message_received`, not guaranteed before its idle/terminated events. A failed consultation never fails the turn. Advisor threads are exempt from the 25 limit, billed at advisor rates, caching automatic. Remove by omitting the entry (`"multiagent": null` if sole; `advisor: {"type": "disabled"}` on `multiagent_20261001`). Details: Detail Files.

## Tool permissions, interrupting, and archiving

When a subagent needs your client (a tool call paused for approval, or a custom tool result), the request is **cross-posted to the primary thread** with `session_thread_id` identifying the originating thread - you only need to watch the session stream. Reply with `user.tool_confirmation` (`tool_use_id`) or `user.custom_tool_result` (`custom_tool_use_id`); the server routes by that id, so do not send `session_thread_id` back. A workflow run's threads cross-post too; answer those as each event arrives, without waiting for a `requires_action` idle. Under `auto`, only your `user.message` events on the primary thread can lead the server to allow a call it would otherwise deny; a denied call is not cross-posted - it appears only on the subagent's own stream and the subagent keeps running.

- **`user.interrupt` without `session_thread_id` interrupts every non-archived thread, including the primary** - it is not a primary-only stop. Pass `session_thread_id` to target one thread. With runs open, an interrupt ends no run; to stop runs, send a `user.message` asking the agent to stop them.
- Against a child thread blocked on `requires_action`, the interrupt closes each pending tool call with an error tool result and re-emits `session.thread_status_idle` with `stop_reason: end_turn` directly. Against a thread idle with `end_turn` or `budget_reached` it is a no-op; naming a terminated thread is a 400.
- **Archive requires the thread to be idle, and `requires_action` counts as idle.** Only a running thread must be interrupted first. A workflow run's thread can't be archived while its run is open.

## Pitfalls

- **Don't put the roster on `sessions.create()` or in `tools[]`.** `multiagent` is a top-level agent field; update the coordinator, then start a session that references it.
- **Don't assume shared context.** Threads share the filesystem but not conversation history or tools. If the coordinator needs a subagent to act on something, it must say so in the delegated message (or write it to disk).
- **Depth > 1 is a validation error.** Rostering an agent that itself has `multiagent` set (either type, even with workflows disabled) fails the create or update - only the session's coordinator delegates.
- **Don't turn workflows on by accident.** On `multiagent_20261001`, `workflows` and `subagents` (with `inline_agents`) are enabled by default, including when an update sends `workflows: null`. For a roster-only agent use the `coordinator` type, or set `workflows: {"type": "disabled"}`; to keep a roster but stop self-defined delegates, set `subagents.inline_agents` to `{"type": "disabled"}`. Later updates that leave `workflows` out keep it off.
- **Don't turn on dynamic workflows without a conditional system-prompt line saying when to start a run.** The setting gives the ability; the line tells it when to use it. Leave workflows off for simple agents.

## Detail Files

- `shared/managed-agents-multiagent-examples.md` - full Step 2 (cheaper worker) and Step 3 (specialists) code and the pipeline variant. Open with `muse.read` when writing a roster beyond `{"type": "self"}`.
- `shared/managed-agents-dynamic-workflows.md` - dynamic-workflow configuration, system-prompt shaping, update/merge and turning-off rules. Open with `muse.read` when configuring or updating `multiagent_20261001`.
- `shared/managed-agents-workflow-runs.md` - following a run: `workflow_run.*` events, phases, run threads, when work is done, follow loops, and reading the plan. Open with `muse.read` when writing client code that follows runs.
- `shared/managed-agents-workflow-runs-open.md` - interrupting with runs open, session status, archive/delete, tool calls, budget, and limits. Open with `muse.read` when handling a session while a run is open.
- `shared/managed-agents-threads-advisor.md` - thread endpoints and fields, event table, previews, advisor consultations and delivery, subagent tool permissions, interrupt/archive semantics. Open with `muse.read` when implementing per-thread streams, an advisor, or confirmations.
