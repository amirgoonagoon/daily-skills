# Advanced Architecture

Read this when the user wants more than a static markdown wiki — a **living,
self-improving system**: multi-agent collaboration, structured memory,
schema-enforced rules, multimodal ingest, observability, integrations.

Everything is **opt-in**; the base skill (Phases 0–7, file-only) stands alone.
Offer as a menu, never install silently; each capability is independently
useful — the user need not take all seven.

In rough order of how often they are worth turning on:

1. The reflection loop — self-improving memory with an auditor
2. Structure layers — knowledge graph + episodic/semantic split
3. The agent team — multi-agent collaboration beyond the KB Curator
4. Schema-as-code — symbolic rules the linter enforces
5. Multimodal ingest and derived outputs
6. Observability — wiki health score and telemetry
7. External integrations — MCPs for GitHub, Linear, meetings, web

Handoff modes (GSD / Superpowers / raw Claude Code / AP list) are documented
in `handoff-formats.md` — cross-reference it rather than duplicating it.

---

## 1. The reflection loop

The base skill lints reactively (Phase 6, plus mini-lints after each phase).
The reflection loop makes the wiki **self-improving**: the LLM periodically
reads its own outputs, nominates new rules or connections, and an **auditor
agent** validates them before promotion into the schema — the "schema you
steer" idea made operational. The human rarely edits content directly;
instead they review changes proposed to the rules governing the wiki, so it
notices its own drift without becoming something the human did not ask for.

```
Reflector (kb-linter) ──proposes──▶ Auditor (agent hook) ──approves──▶ Schema
   ▲                                    │ rejects                        │ enforced by
   │                                    ▼                                ▼
   └──────────── findings ──────── Trash with reason                 Linter pass
```

### What the Reflector looks for

After each major phase (or on demand), the Reflector reads `blueprint/` and
nominates:

- **New rules** — repeating patterns to codify ("every component file has Failure Modes — make it required").
- **New connections** — entities in multiple files, not yet cross-linked (e.g. two components referencing `token.issued` events).
- **Rule violations** — wiki vs its own rules (use the project's actual rule IDs).
- **Promotion candidates** — stabilized `raw/` notes ready for `plan/` or `research/`.
- **Demotion candidates** — plan content overruled in conversation, never updated in file.
- **Context engineering failure modes** — the four named patterns from Anthropic and Weaviate's context engineering writeups, translated to the wiki:
  - **Context Poisoning** — incorrect/hallucinated info entered and is propagating (a wrong signature cited in one AP, inherited by another). Highest severity — compounds.
  - **Context Distraction** — past detail buries the decisions. Medium — propose summarization.
  - **Context Clash** — two files contradict (idempotent in one, not the other). High — must reconcile.
  - **Context Anxiety** (architectural) — over-scoped hedging (multi-tenancy fields for an explicitly single-tenant system). Medium — propose pruning.

  These *runtime*-agent failure modes apply equally to a static planning
  artifact; the Reflector is their linter.

Nominations go to `blueprint/.reflection/proposals/<timestamp>-<slug>.md`, one
file per proposal, with type, severity, confidence, observation, proposal,
reasoning, and risk if approved/rejected. Template in `advanced-templates.md`.

### The Auditor — an agent hook, separate from the proposer

The Auditor only validates proposals, separate from the Reflector and KB
Curator: **the agent that wrote a proposal must not approve it** —
self-evaluation is a documented production failure mode (evidence in
`advanced-reflection-evidence.md`). Disjoint write permissions (Reflector:
proposals only; Auditor: verdicts only) make this structural. The Auditor
reads the actual files a proposal references, not just its summary.

Implement it as an **`agent` hook** on `SubagentStop` matched to `kb-linter`:
when the linter finishes, the hook spawns a verifier with Read, Grep, Glob
plus Write scoped to `.reflection/` (never the wiki or proposals) returning
approve/reject/escalate — no marker files, no user attention, no separate
`.claude/agents/kb-auditor.md` needed (add one only for explicit named
invocation). Full hook JSON in `advanced-templates.md`; verdict rules:

- **APPROVE** if evidence is solid and the change doesn't touch architecture, data model, or the AP dependency graph.
- **ESCALATE** if it touches any of those — write `blueprint/.reflection/escalations/<id>.md` with a yes/no question for the human.
- **REJECT** if the proposal lacks file-path evidence or contradicts an existing schema rule without retiring that rule.
- One verdict file per proposal at `blueprint/.reflection/verdicts/<id>.md`.

Escalations surface next session via `SessionStart`
(`claude-code-integration.md`); approved verdicts are applied by the Curator
next cycle.

### Wiring the Reflector

The Reflector is the kb-linter subagent (§3), ideally run in the user's idle
time (sleep-time computation; `advanced-reflection-evidence.md`). Preference:

1. **Scheduled task** ([scheduled tasks](https://code.claude.com/docs/en/scheduled-tasks), or cron calling `claude -p`) at midnight/idle time — choose if scheduling is enabled.
2. **Stop hook with counter** — every Nth run (default 5; counter in `blueprint/.reflection/`). Cheap; adds latency to one in N sessions.
3. **On demand** — `@kb-linter run a reflection pass`. Manual baseline, no surprise.

### Guardrails

Reflection here is closer to Reflexion (Shinn et al., 2023) than one-off
reflection — verdicts and rules persist across cycles. Risks and mitigations:

- **Memory bloat** — every rule carries `status: active|deprecated`; the Linter retires unused rules.
- **Enshrined mistakes** — escalate-to-human for any rule touching architecture, data model, or AP dependency graph.
- **Drift** — the health score (§6) tracks rule-violation density; spikes surface at `SessionStart`.
- **Local-minima trap** — creative escapes are the human's job, via the architecture escalation path.

Verification is layered: Curator discipline, Linter checking actual files,
Auditor judging by explicit rubric. Cheaper model for the Linter (Haiku —
pattern-matching), stronger for the Auditor (Sonnet — judgment); invert if
missed proposals, not bad approvals, are the failure pattern.

---

## 2. Structure layers — graph + episodic/semantic memory

Markdown is the substrate; two structure layers go on top.

### 2A. Knowledge graph overlay

A lightweight graph of entities, concepts, and backlinks at
`blueprint/.graph/graph.json` (example in `advanced-templates.md`), **derived**
from the markdown, never authoritative: on disagreement markdown wins and the
graph is rebuilt. Each compile/lint cycle the Curator extracts nodes
(components, entities, APs, research, external services) and edges
(`@blueprint/...` links, "depends on", "calls into", "consumed by").
**Regenerate from scratch every cycle; never hand-edit `graph.json`.**

Uses:

- **Obsidian-style views** — markdown uses `[[wiki-links]]`-compatible references, so Obsidian's graph view works; `graph.json` serves programmatic queries.
- **MCP-queryable** — a small MCP server (or CLI) answers "what depends on `auth-service`?" during research and lint.
- **Lint signals** — dangling edges (pointing to a non-existent node) are high-severity findings; orphan nodes (no edges) are medium-severity.

### 2B. Episodic vs semantic memory

- **Episodic** — `blueprint/raw/transcripts/<timestamp>.md` (the `PreCompact` hook already writes here) and `blueprint/raw/decisions/<timestamp>.md` ("user chose Postgres over SQLite at 2026-04-07 14:32"). Time-stamped, situational, high-volume, append-only.
- **Semantic** — synthesized `blueprint/plan/` and `blueprint/research/` articles: context-detached, low-volume, high-edit, curated current understanding.

Compile is **semantization**: **never copy raw content into plan files
verbatim** — extract the principle, name the source, link back ("Per
raw/intake.md, support up to 10K concurrent users", not raw wording).

**Bidirectional linking:** semantic articles carry `## Sources` (episodic
files behind them); episodic files get `## Synthesized into` (Curator-added).
Drift — e.g. an episodic decision later overruled — then surfaces via the link.

**Strategic forgetting.** Prune episodic memory aggressively (summarize and
archive old transcripts after a few weeks); never silently prune `plan/`.
Don't treat all memory as equally valuable — the split keeps semantic memory
pristine while episodic stays prunable. (Theory: `advanced-memory-and-agents.md`.)

---

## 3. The agent team

Four roles, locked tool whitelists, one job each, handing off through files:

| Agent | Job | Tools | Reads | Writes | Implemented as |
|---|---|---|---|---|---|
| **Researcher** | Web research; ingests external content into `raw/research/` with citations | `WebFetch, WebSearch, Read, Write` | external web | `blueprint/raw/research/` | `.claude/agents/researcher.md` |
| **Curator** | Compiles `raw/` into `plan/`; rebuilds `index.md` and `.graph/graph.json` | `Read, Write, Edit, Glob, Grep` | `blueprint/` | `blueprint/plan/`, `blueprint/index.md`, `blueprint/.graph/` | `.claude/agents/kb-curator.md` |
| **Linter** | Reflection pass; finds gaps, contradictions, rule violations | `Read, Write, Glob, Grep` | `blueprint/`, `.claude/rules/` | `blueprint/.reflection/proposals/` | `.claude/agents/kb-linter.md` |
| **Auditor** | Validates Linter proposals; approves/rejects/escalates | Read/Grep/Glob + Write scoped to `.reflection/` (set by hook) | `blueprint/.reflection/proposals/` | `blueprint/.reflection/verdicts/`, `blueprint/.reflection/escalations/` | **Agent hook** on `SubagentStop` matched to `kb-linter` (no separate agent file) |

The KB Curator (`claude-code-integration.md`) is the Curator role. Researcher
stages captures in `raw/research/` (episodic); Curator promotes cited findings
to `research/` (semantic). Without a team, research goes straight to `research/`.

Why four and not one:

- **Tool isolation** — web access, filesystem write, and read-only-against-canonical-content are separate whitelists; one agent with all four is a wider attack surface, prone to "while I'm at it" drift.
- **Proposer–validator separation** — Linter proposes, Auditor validates; one agent doing both is self-approval.
- **Parallel execution** — Researcher and Curator run on different files without context contamination.
- **Audit trail** — distinct output directories show which agent touched what.

**Handoff protocol (hooks, not manual invocation):**

1. **Researcher → Curator:** `raw/research/<topic>.md` written; `FileChanged` hook (basename match, path-filtered in script) marks `blueprint/.curator-pending/`; next prompt/`SessionStart` surfaces it, main agent invokes Curator.
2. **Curator → Linter:** curator frontmatter `Stop` hook counter; every Nth run (default 5) invokes kb-linter.
3. **Linter → Auditor:** `SubagentStop` on `kb-linter` fires the agent hook automatically.
4. **Auditor → Curator:** approved verdicts applied next cycle; escalations wait for the human via `SessionStart`.

**Scaling down.** Small project on a recent Opus model: collapse to **Curator**
plus agent-hook **Auditor** on every Stop — minimal viable
proposer–validator separation — adding Researcher/Linter as it outgrows that.
Under ~10 APs with no integrations or team collaboration, the single KB
Curator is enough; team overhead (files, hooks, loop risk) pays off only on
substantial blueprints. (Planner/Generator/Evaluator mapping and subagent
frontmatter features — `memory: project`, `skills: [bleu]`,
`isolation: worktree`, `background: true`, frontmatter `hooks`, inline
`mcpServers` — in `advanced-memory-and-agents.md`.)

---

## 4. Schema-as-code

Schema-as-code makes the base skill's implicit, scattered rules **explicit**
and **enforceable** in **`.claude/rules/blueprint-schema.md`** — a
path-conditional file Claude Code loads automatically (`InstructionsLoaded`
event) when a file matching its `paths:` glob (`blueprint/**`) is accessed.
Linter, main agent, and every subagent touching `blueprint/` thus already
have the rules in context, and loading is auditable via that event. Starter
ruleset R-01–R-05 (AP Verification, component Failure Modes, cited research,
AP paths named in architecture, components in `index.md`): `advanced-templates.md`.

Rules are **prose**, not regex — the Linter is an LLM and interprets them
without a parser; this is the symbolic layer on the LLM's reasoning. Two
enforcement paths:

1. **Continuous (passive)** — auto-loading keeps rules in every agent's scope, so quiet violations from forgetting are unlikely.
2. **Explicit lint (active)** — Linter files violations in `.reflection/proposals/` (`type: rule-violation`; AP/file, rule ID, suggested fix). ERROR blocks Phase 7 sign-off; WARN only surfaces. Auditor approves trivial fixes, escalates the rest.

**Rules evolve through the reflection loop, not by hand:** Reflector proposes,
Auditor reviews, human approves escalated text, rule lands in the schema file
and is enforced next cycle. Schema co-evolves with the wiki; the human
refines rules rather than writing content.

**Symbolic ontology (optional, substantial blueprints):**
`.claude/rules/blueprint-ontology.md` lists core concept types (Component,
Entity, ActionPoint, Service, Research) and allowed relationships, giving the
graph (§2A) a typed schema; edges matching no allowed relationship become lint
findings. Template in `advanced-templates.md`.

---

## 5. Multimodal ingest and derived outputs

**Ingest.** PDFs/images/screenshots dropped in `blueprint/raw/` are processed
by the Curator (or a dedicated Ingester subagent):

- **Images** — vision description to `raw/<image-name>.description.md` (contained text OCR-style, UI elements, holistic paragraph); image copy kept at `raw/<image-name>`.
- **PDFs** — text page by page to `raw/<pdf-name>.text.md`; diagram pages rasterized as images.
- **Conversation/whiteboard/notebook screenshots** — as images, emphasizing intent over literal description.

Ingested materials then become candidate inputs for compile mode, like text.

**Derived outputs** live in `blueprint/derived/`: architecture diagrams
(mermaid/SVG from `plan/01-architecture.md` + graph), dependency graphs
(mermaid from `action-points/README.md` + graph), one diagram per pipeline in
`plan/02-pipelines.md`, health charts (§6). Fully regenerable build artifacts:
`.gitignore` under git auto-commits, regenerate on demand or schedule.
Separating them from curated `plan/` makes derivation direction obvious and
prevents derived-file edits being lost on regeneration.

---

## 6. Observability

**Telemetry** — `blueprint/.telemetry/events.jsonl`, append-only JSON lines
(compile/lint/audit/reflection-cycle; agent, inputs, outputs, tokens,
counts). Every agent logs at end of run: cheap, complete audit trail.
Examples in `advanced-templates.md`.

**Wiki health score** — a single number 0–100 from:

- **Coverage:** % of components with all required schema sections (R-01 through R-05).
- **Linkage:** % of entities mentioned in multiple files that are bidirectionally cross-linked.
- **Citation density:** % of plan claims tracing to a research file or codebase reference.
- **Lint debt:** open ERROR-level violations / total components, inverted (more = worse).
- **Reflection freshness:** time since last reflection cycle, decaying.

`blueprint/.telemetry/health.md` is regenerated every Curator cycle (score,
trends, fix-first, weekly stats; format in `advanced-templates.md`), shown at
`SessionStart`, with a one-paragraph Curator insight — what changed, what to
focus on — turning numbers into action.

---

## 7. External integrations

MCP servers or scheduled scripts bring outside material into `raw/`. Opt-in:

| MCP | What it does | Lands in |
|---|---|---|
| **Web search** | Fallback for the Researcher when its primary docs source doesn't have the answer | `raw/research/` |
| **GitHub** | Pulls PRs, issues, and discussions from a configured repo | `raw/github/` |
| **Linear / Jira** | Pulls tickets and project state | `raw/tickets/` |
| **Meeting notes** (e.g. Granola, Otter, Fireflies) | Pulls transcripts from recent meetings | `raw/meetings/` |
| **Filesystem (scoped)** / **Git** | Already covered in `claude-code-integration.md` | — |

**Ingest pipeline** (same pattern for every integration):

1. **Pull** — write to a `raw/` subdirectory; filenames carry timestamp + source ID.
2. **Detect** — `FileChanged` on `raw/**` fires whoever wrote it.
3. **Compile** — Curator: new entry, update, or leave as `raw/` reference.
4. **Cite** — anything carried into `plan/` cites the raw source.

**What not to integrate:** destructive/action-capable tools (deploy, send,
charge) — blueprinting is read-heavy; those belong to Phase 7 execution. Nor
sources the user can't legally/contractually feed an LLM: ask before
configuring private-company-data sources; remind them ingested content lands
in the repo via git auto-commits.

---

## How to offer all of this

When asked (or the blueprint is big enough to need them), surface the
seven-item menu (wording in `advanced-templates.md`), let the user pick any
subset, and show files before writing them.

Dependencies are minimal:

- Reflection loop benefits from schema-as-code (rules to enforce) but works without it.
- Schema-as-code benefits from the Linter agent but works as a hand-checked checklist without it.
- Agent team benefits from the hooks in `claude-code-integration.md` but works on demand without them.
- Knowledge graph benefits from the ontology in schema-as-code but works without it.
- Observability is independent — works alone.
- External integrations are independent — pick the ones the project actually needs.

Recommended order for most blueprints: base workflow, then reflection loop and
schema-as-code together, then observability, then the agent team, then graph +
episodic/semantic, then multimodal, then external integrations as the project
demands them.

## Cross-references

- Hooks, base subagent (KB Curator), git auto-commits, base MCP setup → `claude-code-integration.md`
- Wiki layout and the markdown-KB pattern → `knowledge-base-pattern.md`
- Action point file format → `action-point-template.md`
- Research and citation rules → `research-and-citations.md`
- Handoff to GSD / Superpowers / Claude Code / AP list → `handoff-formats.md`

## Detail Files

Open each with `muse.read` when its trigger applies.

- `advanced-templates.md` — exact formats: reflection proposal, auditor hook JSON, `graph.json` example, starter schema rules R-01–R-05, ontology, telemetry lines, health report, offering-menu wording. Open when installing any capability.
- `advanced-reflection-evidence.md` — why proposer and validator are separate (Anthropic/Galileo/Reflexion/PubNub evidence), reflection vs Reflexion, Reflexion-memory risks, three-layer verification, sleep-time computation, agent-hook event support. Open when justifying or tuning the reflection loop.
- `advanced-memory-and-agents.md` — episodic/semantic theory (CoALA, semantization, strategic forgetting), Anthropic Planner/Generator/Evaluator mapping, subagent frontmatter features. Open when setting up memory layers or the agent team.
