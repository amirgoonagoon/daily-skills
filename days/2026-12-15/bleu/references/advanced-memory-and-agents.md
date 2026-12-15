# Memory layers and agent team — background

Detail for `advanced-architecture.md` §2–3. Open this when setting up the
episodic/semantic split or the four-agent team and you need the theory, the
role mapping, or the subagent frontmatter features. Operating rules stay in
the main file.

## Episodic vs semantic memory ("semantization")

The episodic→semantic split is the canonical CoALA taxonomy (Cognitive
Architectures for Language Agents, Princeton 2023), used by every major memory
framework — Letta/MemGPT, LangChain LangMem, MIRIX, A-MEM. It maps cleanly to
the bleu workspace:

- **Episodic memory** → `blueprint/raw/` — time-stamped, situational. The user transcript, the meeting notes, the codebase snapshot, the research dumps. "Yesterday the user said X."
- **Semantic memory** → `blueprint/plan/` and `blueprint/research/` — general knowledge detached from context. "The architecture uses pattern Y because Z."

The Curator's compile mode is what MemGPT's literature calls
**"semantization"**: the process of decoupling core information from its
specific contextual details. From the MemGPT writeup:

> "When MemGPT encounters information across multiple contexts, it gradually decouples the core information from its specific contextual details. For example, if a user repeatedly mentions preferring morning meetings, this preference might transition from being stored as a specific instance ('yesterday the user said they like mornings') to a general semantic fact ('this user prefers morning meetings')."

For bleu this becomes the compile rule in main file §2B (extract principle,
name source, link back — never verbatim).

The 2025 position paper "Episodic Memory is the Missing Piece for Long-Term
LLM Agents" argues that explicit episodic memory unlocks long-term continuity
that other memory approaches can't provide. The blueprint's `raw/` directory
is exactly this — episodic memory the agent can re-read on any future session.

### Strategic forgetting

MemGPT's other contribution is **cognitive triage**: the LLM evaluates the
future value of stored information and aggressively prunes low-value content
via summarization or targeted deletion — the basis for main file §2B's
strategic-forgetting rule.

## The GAN-inspired three-agent baseline (Anthropic, 2026)

Anthropic's harness research converged on a **three-agent architecture** as
the canonical pattern for long-running autonomous coding: **Planner /
Generator / Evaluator**, inspired by Generative Adversarial Networks. The
Generator does the work, the Evaluator grades it against explicit rubric
criteria, the Planner decomposes the task. Iteration cycles range from 5 to 15
per run, sometimes producing four hours of autonomous work.

Bleu's four-agent team is a **superset**:

| Anthropic's role | This skill's agent | Why we have four instead of three |
|---|---|---|
| Planner | (the user, in Phase 0-1) | Phase 0 intake is human-led — the user defines the problem, scope, and feature list. We don't automate this. |
| Generator (research) | **Researcher** | Web research is split out so it has its own tool whitelist (WebFetch, WebSearch, no edit) and so its outputs land in `raw/research/` for independent audit. |
| Generator (compile) | **Curator** | Compiles `raw/` into `plan/`, rebuilds index. Where the structured wiki actually gets written. |
| Evaluator | **Linter** + **Auditor** | Split into two for proposer–validator separation. The Linter proposes; the Auditor validates. Same Anthropic principle, made structural. |

## Subagent frontmatter — built-in features to use

For each agent file, lean on Claude Code's built-in subagent features instead
of hand-rolling:

- **`memory: project`** — built-in persistent directory at `.claude/agent-memory/<name>/`. The `MEMORY.md` file there is auto-injected into the agent's prompt at startup. Use this for institutional knowledge instead of `raw/curator-notes.md`.
- **`skills: [bleu]`** — preloads the entire skill content into the agent's context at startup. All four agents should have this.
- **`isolation: worktree`** — for the Linter especially, runs the agent in an isolated git worktree. If it makes no changes, the worktree auto-cleans. Useful for "dry-run" lint passes that explore without polluting the working tree.
- **`background: true`** — for the Linter, makes Claude always spawn it as a background task so the user keeps working. Only enable after testing interactively first; background subagents auto-deny any permission they didn't get up front.
- **`hooks` in frontmatter** — scoped to the agent's lifecycle, cleaned up when it finishes. Cleaner than putting everything in `.claude/settings.json`.
- **`mcpServers` inline** — give the Researcher web/docs MCPs without polluting the parent conversation's context.

See `claude-code-integration.md` for the full schema and verified examples.
