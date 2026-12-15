# Reflection loop — evidence and rationale

Detail for `advanced-architecture.md` §1. Open this when the user asks why the
Reflector and Auditor are separate, why reflection runs in idle time, or what
Reflexion-style memory risks need mitigating. The operating rules stay in the
main file; this file holds the research behind them.

## Sleep-time computation

Sleep-time computation is the production-grade pattern for *when* the Reflector
should fire. From Oracle's writeup of OpenAI's internal data agent:

> "Agents that 'think' during idle time (reorganizing, consolidating, refining their memories) perform better and cost less at query time. OpenAI's internal data agent already runs this pattern in production."

For bleu this means the Reflector should ideally run during the user's idle
time, not in their session. The three wiring options, in preference order, are
in the main file.

## Why proposer–validator separation is the canonical pattern

Anthropic's January 2026 harness post documents the canonical reason for
keeping the proposer (Reflector) separate from the validator (Auditor):

> "When asked to evaluate work they've produced, agents tend to respond by confidently praising the work - even when, to a human observer, the quality is obviously mediocre. This problem is particularly pronounced for subjective tasks like design, where there is no binary check equivalent to a verifiable software test."

The same finding emerged independently in Galileo's production data: "AI
agents testing AI agents architectures with separate evaluator models
consistently outperform single-model self-correction approaches."
RAG-augmented verification achieves 0.76–0.92 AUROC for hallucination
detection; internal consistency checks fail against plausible-but-incorrect
content.

The architectural implication is direct: **the agent that wrote the proposal
must not be the agent that approves it** — enforced structurally by disjoint
write permissions (main file §1). This is the same principle as Self-RAG and
other agentic reflection patterns: the model critiques its own output, but a
separate evaluator gates the critique.

For frontend design tasks, Anthropic's evaluator agent uses Playwright MCP to
actually navigate live pages and interact with the running interface — not
just code review, but functional testing. The blueprint analog is the Auditor
reading the actual files referenced by a proposal, not just trusting the
proposal's summary.

The same pattern shows up in three independent strands of frontliner research:

- **Reflexion** (Shinn et al., 2023): Actor / Evaluator / Self-Reflection as three separate components, with memory bound to 1–3 stored experiences. The Evaluator is structurally distinct from the Actor.
- **Anthropic harness** (2026): Planner / Generator / Evaluator, GAN-inspired, three separate agents.
- **PubNub's pm-spec / architect-review / implementer-tester pipeline**: each role is a different subagent with its own tool whitelist and its own status slug it transitions to.

If the user pushes back and asks "why can't the Curator just lint its own
work?", the answer is this section. Self-evaluation is a documented
production failure mode, not an aesthetic preference.

## Reflection vs Reflexion

These get conflated in casual usage, but the difference is meaningful:

- **Reflection** (lowercase): a single meta-cognitive step where the agent critiques its own output, identifies errors, proposes corrections. Can be intra-episode (immediate) or post-episode (delayed). Can be ephemeral (used once) or persistent.
- **Reflexion** (capitalized): a class of agent frameworks (Shinn et al., 2023) that operationalize self-improvement by combining critique, **memory**, and **planning across episodes**. The persistence and the cross-episode learning are what make it Reflexion rather than reflection.

Bleu's reflection loop is **closer to Reflexion** because the Auditor's
verdicts and the schema rule evolutions persist across cycles. But it is not a
pure Reflexion implementation: the memory bound is the schema rules file
(effectively unlimited if the rules stay short), not the 1–3 experience cap of
the original paper.

### Risks of Reflexion-style memory

Mitigations are the guardrails in main file §1. The documented risks behind
them: **memory bloat** (rules file grows unboundedly), **enshrined mistakes**
(bad lessons promoted to permanent rules), **drift** (rules stop matching the
blueprint), and the **local-minima trap** — Reflexion struggles with tasks
requiring creative escape (original paper: WebShop benchmark, four trials, no
improvement, agent gives up), so creative escapes stay the human's job.

## Three-layer verification

Galileo's production wisdom for evaluator-based architectures is a
**three-layer verification stack**, in order of trust:

1. **Internal consistency checks** during generation (the agent's own immediate self-checks)
2. **RAG-based factual verification** against trusted knowledge sources (the Auditor reading the actual files)
3. **Separate evaluator models** for semantic coherence validation (LLM-as-judge with explicit rubric)

For bleu, this maps to:

1. The Curator's normal output discipline (the existing Phase 0–7 workflow)
2. The Linter reading actual `blueprint/` files to verify proposed rule violations
3. The Auditor as an `agent` hook running with explicit rubric criteria — not just "is this proposal good?" but "approve / escalate / reject with reasoning grounded in file evidence"

Model choice per layer (cheaper Linter, stronger Auditor, or inverted) is in
main file §1.

## Agent-hook support

Agent hooks are supported on `PermissionRequest`, `PostToolUse`,
`PostToolUseFailure`, `PreToolUse`, `Stop`, `SubagentStop`, `TaskCompleted`,
`TaskCreated`, and `UserPromptSubmit`; the auditor uses `SubagentStop`
matched on the linter's name. Hook configuration: `advanced-templates.md`.
