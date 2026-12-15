# Landscape Evidence — Harnesses, Spec-Driven Development, Teams, Decomposition

Detail behind `landscape-research.md`: Anthropic's harness and multi-agent research, spec-driven workflows, real multi-agent pipelines, the pattern decision tree, and task-granularity numbers. Open this when justifying Phase 0–7, proposer–validator separation, action-point sizing, or agent-team choices, or when re-fetching these citations.

## Anthropic's harness design for long-running agents

Two Anthropic engineering posts from late 2025 / early 2026.

### "Effective harnesses for long-running agents"

https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents

Core problem: agents work in discrete sessions and each new session begins with no memory — "a software project staffed by engineers working in shifts, where each new engineer arrives with no memory of what happened on the previous shift." The two-fold harness:

1. **Initializer agent** — first session only, different prompt. Sets up the structured environment: comprehensive feature list, git repo, progress tracking (`claude-progress.txt`).
2. **Coding agent** — every later session. Reads progress and feature list at start, makes incremental progress on one feature at a time, updates the progress file before stopping, leaves a clean state (mergeable, documented, no major bugs).

The initializer and coding agents are the same underlying agent with different initial prompts, not separate processes.

Two failure modes addressed:

- **Premature completion** — agents declare "complete" at maybe 60% done; the comprehensive feature list forces walking through all of it first.
- **Context anxiety** — wrapping up early near the believed context limit. Sonnet 4.5 exhibited it strongly; Opus 4.6 mostly fixed it. Mitigated by context resets plus structured handoff artifacts.

**Reset vs compaction:** a reset is a clean slate with only the handoff artifact — solves anxiety, adds orchestration complexity, token overhead, latency. Compaction summarizes in place — preserves continuity, does not fix anxiety. Newer models with larger windows (Opus 4.6+) favor compaction; older or anxiety-prone models need resets.

### "Harness design for long-running application development"

https://www.anthropic.com/engineering/harness-design-long-running-apps — Prithvi Rajasekaran's GAN-inspired planner / generator / evaluator architecture. The evaluator is the key insight:

> "When asked to evaluate work they've produced, agents tend to respond by confidently praising the work — even when, to a human observer, the quality is obviously mediocre."

So the agent doing the work must not be the agent judging it. The frontend evaluator had four explicit criteria (design quality, originality, craft, functionality) and Playwright MCP to test running applications. Runs took 5–15 iterations, up to four hours. For bleu: the auditor must be neither the linter nor the curator; proposer–validator separation is enforced in production for this reason.

> "Audit your own harness. Are you running complex context management because the model actually needs it, or because you designed the system six months ago when the model did need it? Over-engineering the orchestration layer wastes tokens, adds latency, and introduces failure points that the current model could simply handle on its own."

Rajasekaran dropped context resets and the sprint construct moving from Sonnet 4.5 to Opus 4.6, because Opus 4.6 did not need them.

### Application to bleu

Phase 0–1 is the initializer, Phases 2–6 the coding-agent equivalent. `index.md` plus `.telemetry/health.md` are the `claude-progress.txt` analog, surfaced first every session by the SessionStart hook. The action-points directory plus `action-points/README.md` dependency graph is the feature-list analog. "Clean state" means every Curator cycle ends with `index.md` updated, all referenced files existing, and lint clean or new violations surfaced in `.reflection/proposals/`.

## Spec-driven development

Three frontrunners — GitHub Spec Kit, AWS Kiro IDE, BMAD-METHOD — converge on similar shapes with different emphases.

### GitHub Spec Kit

Open-source CLI distributing templates and slash commands for Claude Code, Cursor, Copilot, Gemini CLI; donated to AAIF under the Linux Foundation. Workflow: **Constitution → Specify → Clarify → Plan → Tasks → Implement**.

- **Constitution** (`constitution.md`): non-negotiable principles — stack versions, naming, layering, allowed/forbidden libraries, auth/logging/accessibility. "Project DNA."
- **Specify**: structured requirements, user stories with acceptance criteria.
- **Clarify**: explicit clarification before planning; homemade workflows skip it and pay later.
- **Plan**: technical plan — stack, architecture, constraints; can produce variants for comparison.
- **Tasks**: reviewable chunks, each solving a specific piece.
- **Implement**: code generation within constitution + spec + plan constraints.

Each phase requires explicit human approval before proceeding. Sources: https://github.blog/ai-and-ml/generative-ai/spec-driven-development-with-ai-get-started-with-a-new-open-source-toolkit/ · https://github.com/github/spec-kit

### Kiro IDE and BMAD-METHOD

Kiro (VS Code fork): `requirements.md` → `design.md` → `tasks.md`, a steering memory bank (`product.md`, `structure.md`, `tech.md`), agent hooks (e.g. auto-generate a GitHub PR from spec). One practitioner reported 86.5% test coverage on a real project: "the FIT conversion spec took 2 hours to write. It saved me 2 weeks of confusion."

BMAD-METHOD: six named personas (Analyst, Project Manager, Architect, Developer, QA Agent, Orchestrator), file-based "story file" handoffs, strict role boundaries. Steep learning curve (21+ agents, YAML workflows). Best for large greenfield projects; not for small teams or rapid iteration — coordination overhead exceeds the structure's value.

### The sledgehammer failure mode

Martin Fowler on all three tools:

> "When I asked Kiro to fix a small bug, it quickly became clear that the workflow was like using a sledgehammer to crack a nut. The requirements document turned this small bug into 4 'user stories' with a total of 16 acceptance criteria…"

Source: https://martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html

For bleu: the ~38 action-point target is a granularity guideline, not a quota. Phase 0 intake sizes the workflow to the project; a one-day refactor does not need a 38-AP blueprint.

### Living vs static specs, and the safe delegation window

Augment Code's evaluation of six SDD tools (Intent, Kiro, Spec Kit, OpenSpec, BMAD, Cursor): living-spec platforms (Intent) keep docs synchronized with code as agents work; static-spec tools (Spec Kit, BMAD, Kiro) structure requirements upfront but need manual reconciliation, and specs drift from implementation within hours. Source: https://www.augmentcode.com/tools/best-spec-driven-development-tools

The bleu wiki should be living: the Curator's compile mode is the synchronization mechanism and coverage tags make divergence visible.

EPAM: "the safe delegation window expand[s] from 10–20 minute tasks to multi-hour feature delivery with consistent quality" under spec-driven workflows — planning before code expands the unit of work that can be safely delegated. Source: https://www.epam.com/insights/ai/blogs/inside-spec-driven-development-what-githubspec-kit-makes-possible-for-ai-engineering

## Multi-agent team patterns from real teams

### PubNub's pipeline

Two-part series (Aug 2025 → Feb 2026): https://www.pubnub.com/blog/best-practices-for-claude-code-sub-agents/ · https://www.pubnub.com/blog/best-practices-claude-code-subagents-part-two-from-prompts-to-pipelines/

1. **pm-spec** — reads enhancement, writes spec, asks clarifying questions, sets `READY_FOR_ARCH`.
2. **architect-review** — validates against platform constraints, produces an ADR, sets `READY_FOR_BUILD`.
3. **implementer-tester** — implements, tests, summarizes, sets `DONE`.

"We kept humans in control: hooks suggested the next step, but a person explicitly ran it. That was the whole point. Repeatable progress, less chaos." File-based status slugs are the state machine — visible without a workflow engine.

Wins from the follow-up: **context forking** for messy work (implementer and QA run `npm test`, giant diffs, debugging in forked contexts and return a clean summary, so the main conversation does not "slowly turn into a landfill"); **PreToolUse hooks** blocking the most dangerous commands; "Don't boil the ocean" — one repo, one slug, end to end.

### Effloow, wshobson, VoltAgent

Effloow's 14-agent AI content company (Paperclip, every agent Claude Code): https://dev.to/jangwook_kim_e31e7291ad98/claude-code-advanced-workflow-subagents-commands-multi-session-50hl — a Content QA agent reviewing Markdown for broken links, missing frontmatter, SEO, factual consistency in isolation; a Dependency Auditor whose main-session summary is "3 packages updated safely, 1 requires manual migration"; the built-in Explore subagent instead of the main agent reading dozens of files.

Scale benchmarks: wshobson/agents (https://github.com/wshobson/agents) — 182 specialized agents, 16 multi-agent orchestrators, 147 skills, 95 commands, 75 plugins, including a conductor plugin running Context → Spec & Plan → Implement. VoltAgent (https://github.com/VoltAgent/awesome-claude-code-subagents) — 100+ community subagents by role with a shared frontmatter schema; a reference for naming conventions and tool whitelists.

Anti-patterns from all three: tool sprawl (omitting `tools` grants everything — whitelist intentionally); subagents in foreground when they should be background; no interactive thinking mode, so progress is hard to monitor; subagents do not support stepwise plans and execute immediately — use the main agent for observable incremental steps.

### Agent Teams

Anthropic's experimental Agent Teams (with Opus 4.6, `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`): shared task lists, mailbox communication, direct teammate-to-teammate messaging — what DIY orchestration scripts were trying to build.

> "Subagents are contractors you send on separate errands. Agent Teams is a project team sitting in the same room, each working on their piece while staying in sync through conversation."

Source: https://claudefa.st/blog/guide/agents/agent-teams

For bleu, the four-agent team (Researcher, Curator, Linter, Auditor) can run as subagents with file handoffs or as Agent Teams members with mailbox communication, depending on the experimental flag.

## Anthropic's 7-pattern decision tree

From "Building Effective Agents" and community catalogues (e.g. `parthalon025/anthropic-agent-patterns`): https://www.anthropic.com/research/building-effective-agents

```
START
├─ Single, well-defined task in one domain?   → Pattern 1: Single specialist (70% of tasks)
├─ Clear sequential steps?                    → Pattern 2: Prompt chaining
├─ Independent subtasks in parallel?
│  ├─ Same task needing consensus?            → Pattern 4b: Voting
│  └─ Otherwise                               → Pattern 4a: Sectioning
├─ Subtasks dynamic / unpredictable?          → Pattern 5: Orchestrator-workers
├─ Iterative refinement, clear criteria?      → Pattern 6: Evaluator-optimizer
└─ Open-ended exploration / debugging?        → Pattern 7: Autonomous agent
```

Default to Pattern 1; escalate only when the simpler pattern demonstrably fails. Most teams over-architect.

Two principles that bite:

1. Anthropic spent more time on tool interfaces than prompts for SWE-bench. Good tools (clear schemas, sensible defaults, useful errors) beat complex orchestration; invest there before adding agents.
2. "Ground truth > LLM opinion." Validate with test results, compiler output, linters, type checkers — not self-evaluation. The bleu auditor consults `.claude/rules/blueprint-schema.md` and actual filesystem state, not vibes.

**Evaluator-optimizer (Pattern 6)** fits the blueprint workspace: one call generates, another evaluates in a loop. Use it when (a) evaluation criteria are clear, (b) iterative refinement measurably helps, (c) the LLM demonstrably improves from articulated feedback, (d) the evaluator can provide that feedback. The Curator + Auditor loop is this pattern, and the schema rules are the clear criteria — without them the auditor degrades into LLM-vibes.

## Anthropic's multi-agent research system — production lessons

https://www.anthropic.com/engineering/multi-agent-research-system — running the Research feature in Claude:

- Agents are non-deterministic between runs even with identical prompts. Add full production tracing; without it, failures are undiagnosable. For bleu, `.telemetry/events.jsonl` is non-optional in any multi-agent setup.
- Monitor decision patterns and interaction structures, not contents: which tools fire, phase durations, handoffs — privacy-respecting observability.
- Best prompts are "frameworks for collaboration," not rigid rules: how to think about the problem, principles and decision heuristics, not step-by-step procedures. Applies to Curator/Linter/Auditor prompts.
- Encode strategies skilled humans use: decompose difficult questions, evaluate source quality, adjust search from new information, judge depth vs breadth. The Researcher prompt needs these heuristics, not just "use WebFetch to find sources."
- Explicit guardrails against spiraling: maximum-iteration limits and escalation paths to humans. Early research agents could tangent indefinitely.
- Source quality: early agents picked SEO-optimized content farms over authoritative sources like academic PDFs; adding source-quality heuristics fixed it. The Researcher prompt must include source-ranking guidance.
- Manual testing remains essential: "Small changes to the lead agent can unpredictably change how subagents behave." Automated evals alone are not enough.
- Deployment needs careful coordination: stateful webs make rollbacks and versioning harder.

> "Multi-agent systems have emergent behaviors that arise without specific programming. Success requires understanding interaction patterns, not just individual agent behavior."

Test the bleu cycle — lint → proposals → audit → verdicts → curator-applies → re-lint — not just Curator and Auditor in isolation; the cycle is where emergent failures hide.

## Task decomposition — the granularity numbers

- **Multi-file vs single-function accuracy** (Augment): multi-file tasks ~19%, single-function ~87%. Smaller scope fits the agent's effective working set. Source: https://www.augmentcode.com/guides/multi-agent-ai-system-code-development
- **35-minute degradation** (Zylos Research 2026): every agent degrades after ~35 minutes of human time; doubling task duration quadruples the failure rate. Decompose into chunks inside the effective window. Source: https://zylos.ai/research/2026-01-16-long-running-ai-agents
- **Planner–worker cost split:** 90% cost reduction is achievable with capable models planning and cheaper models executing. For bleu, the architect (Phases 1–3) needs the strong model; the curator (compile/lint/index) can run a cheap one.
- **METR:** agent task-completion duration doubles every 7 months; Devin has merged hundreds of thousands of PRs at Goldman Sachs with 20% efficiency gains. But length growth is bottlenecked by failure-rate growth — decomposition makes longer tasks tractable.
- **Granularity rules** from the `tasks` skill in `snarktank/compound-product` (https://deepwiki.com/snarktank/compound-product/4.4-task-generation-skill): each task exactly one concern; never combine "find the problem" with "fix the problem"; completable in one iteration (roughly one context window); every acceptance criterion a boolean check an AI can pass/fail without human interpretation; browser criteria via `agent-browser`. Bad examples to split: "Test the entire signup flow," "Fix the bug," "Add authentication." The action-point template should enforce: single concern, boolean verification, no find+fix, one context window per AP.
- **Coarse vs fine:** explicitly mentioning the decomposition strategy lets the system adapt to complexity, with significant accuracy gains (arXiv 2410.22457, "Advancing Agentic Systems"). Phase 0 intake includes a granularity decision: simple bug fix → coarse (3–5 APs); greenfield system → fine (~38 APs).
