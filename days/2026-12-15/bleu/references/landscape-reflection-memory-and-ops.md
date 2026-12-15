# Landscape Evidence — Reflection, Memory, Observability, Hooks, Graphs, Simplicity

Detail behind `landscape-research.md`: reflection/Reflexion, memory architectures, observability, Claude Code constraints, production hooks, knowledge-graph thresholds, and the simplicity bias. Open this when justifying the reflection cycle, memory layout, telemetry, hook placement, or skipping a graph, or when re-fetching these citations.

## Reflection and self-improvement

**Reflection vs Reflexion.** Reflection (lowercase) is any meta-cognitive step where the agent critiques its output, identifies errors, proposes corrections — intra-episode or post-episode, ephemeral or persistent. Reflexion (capitalized) is the framework class combining critique, memory, and planning across episodes (Shinn et al., https://arxiv.org/pdf/2303.11366): Actor / Evaluator / Self-Reflection, with memory bound to 1–3 stored experiences so the model does not drown in past trials. Source: https://sider.ai/blog/ai-tools/reflection-vs_reflexion-in-ai-agents-strategy-implementation-and-the-path-to-self-optimization

**Quantified gains** (as reported): self-reflection improves problem-solving by 9.0–18.5 percentage points depending on strategy; GPT-4 baseline accuracy 78.6% rose to 97.1% with unredacted reflection; validated across Claude 3 Opus (97.1%), Gemini 1.5 Pro (97.2%), Mistral Large (92.2%), all p < 0.001. Source: https://galileo.ai/blog/self-evaluation-ai-agents-performance-reasoning-reflection

**Production wisdom:**

- Separate evaluator beats single-model self-correction — the same finding as Anthropic's harness post: agents praise their own work.
- RAG-augmented verification reaches 0.76–0.92 AUROC for hallucination detection; internal consistency checks fail against plausible-but-incorrect content.
- Three-layer verification: internal consistency → RAG-based factual verification → separate evaluator for semantic coherence.
- Layered models: cheaper model for reflection/critique, stronger for final output (or vice versa, by failure pattern).
- Cache reflexion plans for common task signatures.

**Risks of Reflexion memory:** bloat, enshrined mistakes (bad lessons promoted to permanent memory), drift. Mitigations: versioned memories, decay policies, confidence thresholds, shadow-mode validation before promoting lessons to production.

**Known failure mode:** Reflexion struggles with creative escape from local minima — on WebShop tasks requiring creative behavior it gave up after four trials. Reflection serves incremental refinement, not paradigm shifts.

Reflection is Pattern 1 of Andrew Ng's four agent design patterns (Reflection / Tool Use / Planning / Multi-Agent), the metacognitive foundation the others depend on. OODA (Observe-Orient-Decide-Act) governs real-time decisions within one attempt; Reflexion enables learning across attempts — complementary, intra-task vs cross-task. Source: https://tao-hpu.medium.com/agent-feedback-loops-from-ooda-to-self-reflection-92eb9dd204f6

> "In a world where models converge, the compounding asset shifts to the loop and its data. Products that effectively implement self-optimizing AI agents will see quality rise with usage and cost decline per unit of success. That is the definition of a moat in software: learning that accrues to your product faster than it accrues to the market."

For bleu the wiki is the moat: the Curator's `MEMORY.md`, the schema rules, and the accumulated proposal/verdict history compound across sessions and projects in a way bare prompt engineering cannot.

## Memory architectures

**CoALA taxonomy** (Princeton 2023, https://arxiv.org/abs/2309.02427), the canonical base other frameworks build on: working memory (context window), procedural memory (system prompts and decision logic), semantic memory (accumulated facts and preferences), episodic memory (past interaction logs and experiences).

**Production frameworks:**

- **Letta (formerly MemGPT)** — OS-inspired hierarchy, context window as RAM and external storage as disk, self-edits memory via tool calls. https://docs.letta.com/concepts/memgpt/
- **LangChain LangMem SDK** — hot path (immediate, latency hit) vs background (delayed, no latency) updates.
- **Zep / Graphiti** — temporal knowledge graphs, sub-200ms retrieval.
- **Mem0** — self-improving memory with automatic conflict resolution.
- **A-MEM** — Zettelkasten-inspired dynamic indexing and linking; each memory is a structured note with contextual descriptions, keywords, tags. https://arxiv.org/abs/2502.12110
- **MIRIX** — six memory types (Core, Episodic, Semantic, Procedural, Resource, Knowledge Vault) coordinated by a multi-agent framework. https://arxiv.org/html/2507.07957v1

**Update approaches:** hot-path memory (agent decides to remember before responding; ChatGPT does this — latency, immediate availability) vs background memory (separate process extracts during/after — no latency hit, delayed availability). Programmatic memory (developer defines what is stored) vs agentic memory (agent decides via tool calls); the field is moving agentic, and Letta and LangMem support both.

**Sleep-time computation:** agents that think during idle time — reorganizing, consolidating, refining memories — perform better and cost less at query time. OpenAI's internal data agent runs a daily offline pipeline aggregating table usage, human annotations, and code-derived enrichment into a normalized representation, then embeddings for retrieval. For bleu, the reflection cycle should ideally run in idle time (a Stop hook with a counter, or a scheduled task), not in the user's session. Source: https://blogs.oracle.com/developers/agent-memory-why-your-ai-has-amnesia-and-how-to-fix-it

**Semantization** (episodic → semantic): information seen across contexts decouples from its specifics — "yesterday the user said they like mornings" becomes "this user prefers morning meetings." For bleu, raw transcripts in `blueprint/raw/transcripts/` are episodic, synthesized articles in `blueprint/plan/` and `blueprint/research/` are semantic, and the Curator's compile mode is the semantization function. Source: https://informationmatters.org/2025/10/memgpt-engineering-semantic-memory-through-adaptive-retention-and-context-summarization/

**Strategic forgetting:** summarization and targeted deletion as cognitive triage — the LLM evaluates future value; high-value items are retained, low-value summarized or deleted. For bleu, prune `raw/transcripts/` aggressively (summarize and archive older transcripts) while keeping semantic articles in `plan/` pristine; do not treat all memory as equally valuable.

A 2025 position paper argues the various memory approaches target properties unified in episodic memory, and explicit episodic memory unlocks long-term continuity: https://arxiv.org/pdf/2502.06975

## Observability for agentic systems

Five dimensions — traditional reliability and cost plus three LLM-specific ones (https://portkey.ai/blog/the-complete-guide-to-llm-observability/):

1. **Reliability** — latency, error rates, rate limits.
2. **Quality** — factual accuracy, groundedness, faithfulness, relevance, tool selection accuracy, planning quality, conversational coherence.
3. **Safety** — jailbreaks, toxicity, PII leaks.
4. **Cost** — token usage, retries, budget adherence.
5. **Governance** — audit trail, who accessed what data and why.

> "A 200 HTTP code or low CPU usage says nothing about semantic quality. Did the agent actually answer the user's question? Was it factually correct? Bias-free? Relying solely on infrastructure metrics hides these failure modes until an angry user, compliance team, or front-page headline uncovers them."

Source: https://www.getmaxim.ai/articles/agent-observability-the-definitive-guide-to-monitoring-evaluating-and-perfecting-production-grade-ai-agents/

**Evaluators:** code-based evaluators are faster, cheaper, more reliable for deterministic checks (exact data validation, format compliance, business rules, exact matching); LLM-as-judge is needed for semantic evaluation (factual correctness, relevance, coherence). Use both. Source: https://aws.amazon.com/blogs/machine-learning/build-reliable-ai-agents-with-amazon-bedrock-agentcore-evaluations/

**Online evaluation:** continuously sample a configurable percentage of production traces, score with the chosen evaluators, surface alongside operational metrics.

**Cost crisis:** "AI workloads generate 10–50x more telemetry data than traditional services," breaking volume-based pricing at Datadog, New Relic, Splunk. Source: https://oneuptime.com/blog/post/2026-04-01-ai-workload-observability-cost-crisis/view

**OpenTelemetry:** the 2024 OTel spec added semantic conventions for LLM workloads; adopting them for bleu telemetry keeps it interoperable with the user's existing observability backend.

## Claude Code constraints worth knowing

- Subagents cannot spawn other subagents (as documented); nested delegation needs Skills or chaining subagents from the main conversation. Hard architectural constraint, not a preference.
- Plugin subagents do not support `hooks`, `mcpServers`, or `permissionMode` frontmatter; agents needing those must live in `.claude/agents/` or `~/.claude/agents/`, not inside a plugin.
- The built-in `claude-code-guide` subagent (Haiku, read-only) is auto-spawned for documentation questions; trust it over memory for "how do I configure X" — it pulls current docs.

## Hooks at production scale

The hooks reference covered 17 lifecycle points at the 2026 research pass (including the Agent Teams events `TaskCreated`, `TaskCompleted`, `TeammateIdle`).

**Recursive enforcement:** hooks fire for subagent actions too — a `PreToolUse` hook blocking dangerous Bash also fires when a subagent runs Bash, so safety gates cannot be bypassed by delegation. Source: https://blakecrosley.com/blog/claude-code-hooks-tutorial

**Block at commit time, not write time:** "Don't block at write time — let the agent finish its plan, then check the final result." Put the linter in a `PreToolUse` hook on `Bash(git commit)` checking a `/tmp/agent-pre-commit-pass` marker written by a separate test-and-fix loop, rather than `PostToolUse` on `Write|Edit`. For bleu, lint enforcement belongs at the cycle boundary (Stop hook), not on every Edit; intermediate states are allowed.

**Sync vs async** (from a 95+-hook production setup, https://dev.to/edwardkubiak/how-i-built-production-quality-gates-into-a-multi-agent-claude-code-workflow-4i55):

- Telemetry hooks `async: true` (PostToolUse, SubagentStart/Stop, TaskCreated, Stop) — no decision needs their output; eliminates measurable observability latency.
- Security and commit gates synchronous — they must block.
- `if:` filters essential at scale, e.g. `if: "Bash(curl *)"`, or every hook fires on every tool call.
- `effort: low|high` per agent: low for commit/code-reviewer/push/test-runner, high for security/planner/researcher.
- `isolation: worktree` for parallel dispatches that could clobber each other's edits.
- 301 BATS tests for the hooks themselves; shell scripts break silently, so hook test infrastructure is non-negotiable in production.

**Durability ladder:** CLAUDE.md instructions are advisory ("use uv, not pip" — usually followed); hooks are enforced gates ("run tests before commit" — no exceptions); permission rules are hard architectural constraints ("block writes to .git").

**Auto-format token tax:** automatic formatting hooks can consume large context — one report cited 160k tokens in 3 rounds (format → re-read → reason over diff → format again). Keep auto-format hooks minimal or format between sessions.

`prek` is a Rust pre-commit replacement: single binary, parallel execution, git worktree support, no Python dependency, 10x+ faster than Python `pre-commit` in benchmarks. Source: https://deepwiki.com/trailofbits/claude-code-config/10.3-pre-commit-hooks

AI technical-debt stats hooks address (https://www.pixelmojo.io/blogs/claude-code-hooks-production-quality-ci-cd-patterns): 66% productivity tax from "almost right" code (PostToolUse format/lint), 41% code churn within 2 weeks of generation (PreToolUse architectural checks), 45% vulnerability rate in agent-generated code (PreToolUse security blocks on sensitive areas).

## Knowledge graphs — when to use, when to skip

- **Graphiti (Neo4j)** — real-time, temporally aware, hybrid semantic + keyword + traversal indexing, built for agentic memory, sub-200ms retrieval, incremental updates without full recomputation. https://neo4j.com/blog/developer/graphiti-knowledge-graph-memory/
- **Microsoft GraphRAG** — batch-oriented, precomputed community summaries via the Leiden algorithm; excellent for static large datasets, but $33,000 indexing cost reported on large datasets, expensive recomputation on updates, retrieval in tens of seconds.

Graphiti wins for agentic use; GraphRAG for static enterprise corpora. GraphRAG entity extraction is 3–5x more expensive than baseline RAG and entity-recognition accuracy runs 60–85% by domain. Graphs help when relationships matter (multi-hop reasoning); vector search is enough when chunks suffice. Source: https://nstarxinc.com/blog/the-next-frontier-of-rag-how-enterprise-knowledge-systems-will-evolve-2026-2030/

For bleu, the `.graph/graph.json` overlay in `advanced-architecture.md` is right only with substantial cross-references between APs, components, and decisions — queries like "if I change this component, which APs are affected?" Skip the graph for a small blueprint with linear dependencies; `index.md` suffices. It pays off with 30+ APs with overlapping dependencies, blast-radius queries, programmatic cycle detection, or the blueprint feeding a multi-agent implementation system.

Concrete production case (Decoding AI Magazine): FastAPI server + Neo4j graph + MCP servers (Confluence, GitHub, Slack, Prometheus); at a 02:13 alert the agent traverses the graph to reconstruct involved services, blast radius, ownership chains, and runbooks, with a custom explicit loop for predictable, debuggable behavior. When relationships are denser than vector similarity captures, a graph pays for itself. Source: https://understandingdata.com/posts/graphrag-for-production-agents/

## The simplicity bias

The loudest message across sources: start simpler than you think you need to.

> "Despite multi-agent systems being all the rage, Claude Code has just one main thread. I highly doubt your app needs a multi-agent system."
>
> "Debuggability >>> complicated hand-tuned multi-agent lang-chain-graph-node mishmash."
>
> "If you have a long list of complex custom slash commands, you've created an anti-pattern."

Source: https://rosmur.github.io/claudecode-best-practices/

Anthropic's "Building Effective Agents" agrees: "Optimizing single LLM calls with retrieval and in-context examples is usually enough," and frameworks tempt complexity where a simpler setup suffices — start with LLM APIs directly; many patterns take a few lines of code. Pattern 1 (single specialist) handles ~70% of tasks; add complexity only when it demonstrably improves results.

For bleu: the skill has accumulated optional capabilities (advanced architecture, agent teams, knowledge graphs, schema-as-code, multimodal ingest, observability), but most blueprints need only the base file-only workflow — Phases 0–7 with no automation. Reach for `claude-code-integration.md` when the workspace will be revisited frequently, and `advanced-architecture.md` only when the blueprint is substantial and the team will maintain the orchestration. The advanced material exists for cases where it pays off, not as a default.

The counterweight is the safe-delegation window: planning before code expands delegable work from 10–20 minute tasks to multi-hour features, which is the argument for investing in structure upfront. Reconciliation: upfront structure pays off when the problem is large enough — overhead for a small bug fix, the difference between control and an hour-long tangent for a greenfield or multi-month project. Phase 0 intake/sizing is where this is resolved; do not use a 38-AP blueprint for a one-day task.
