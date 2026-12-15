# Landscape Evidence — Wiki Pattern, Context Files, Context Engineering

Detail behind `landscape-research.md`: the markdown-wiki-over-RAG pattern, what CLAUDE.md/AGENTS.md research actually shows, context engineering, and the three-directory layout. Open this when justifying coverage tags, the lean-context-file advice, contamination control, or `outputs/`, or when re-fetching these citations.

## Markdown wiki over RAG

The pattern treats an LLM as a "research librarian" that compiles raw materials into an interlinked markdown wiki rather than using RAG (chunking + vector search).

### Coverage tags (`ussumant/llm-wiki-compiler`)

Every section in a compiled wiki article carries a coverage tag so the model knows when to trust the wiki versus check raw files:

```markdown
## Authentication flow [coverage: high]
## Rate limiting [coverage: medium]
## Error handling [coverage: low]
```

- `coverage: high` — trust this section, skip the raw files.
- `coverage: medium` — good overview, check raw sources for granular questions.
- `coverage: low` — wiki is incomplete here, defer to raw.

The plugin reports going from "13+ raw files / ~3,200 lines per session" to "INDEX + 2 topic articles / ~330 lines per session" — roughly 10× context reduction for the same answer quality. Source: https://github.com/ussumant/llm-wiki-compiler

### Topic articles vs concept articles

- **Topic articles** are factual ("what happened?"), one per concept identified across raw materials.
- **Concept articles** are interpretive and span 3+ topics ("what does this pattern *mean*?"), generated automatically in `wiki/concepts/` by scanning topic articles for cross-topic patterns. Examples: "Speed vs Quality Tradeoff" (6 instances across retention, push notifications, experiment design), "Working with the Platform Team" (24 meetings), "Evolution of Retention Thinking" (six months).

### Three layers: raw / wiki / schema

Secondary sources converge on raw / wiki / schema. The schema layer is explicit — `CLAUDE.md`, `AGENTS.md`, or `schema.md` defining folder structure, citation rules, ingest workflow, Q&A behavior, and linting conventions. It is what turns an LLM from a generic chatbot into a disciplined wiki maintainer.

### Contamination control

Obsidian's founder advises a separate "agent playground" vault so LLM-generated content does not contaminate the high-signal personal vault; practitioners echo this. For bleu: keep human-authored project docs (READMEs, ADRs the team commits to) separate from `blueprint/`. The blueprint is the LLM's domain.

### The bookkeeping insight

> The tedious part of maintaining a knowledge base is not the reading or the thinking — it's the bookkeeping. Updating cross-references, keeping summaries current, noting when new data contradicts old claims, maintaining consistency across dozens of pages. Humans abandon wikis because the maintenance burden grows faster than the value. LLMs don't get bored, don't forget to update a cross-reference, and can touch 15 files in one pass.

This is the strongest single argument for the skill's existence; every other design choice serves it.

### Tooling tips

- Log prefix `## [2026-04-02] ingest | Article Title` is grep-parseable: `grep "^## \[" log.md | tail -5`.
- `qmd` is a CLI/MCP local search engine for markdown with hybrid BM25/vector + LLM re-ranking; better than building your own.
- Marp for slides from wiki content; Dataview for queries over YAML frontmatter.
- Multimodal: LLMs cannot read markdown with inline images in one pass; read the text first, then view referenced images separately.

### Trust, audit, and citation accuracy

> "Confluence pages don't silently rewrite themselves. An LLM wiki can. Human audit checkpoints are non-negotiable before this becomes a real Confluence replacement."

For bleu: every Curator cycle modifying plan files should produce a reviewable diff; git auto-commits are the recoverable trail, the index health score the rollup, reflection escalations the human checkpoint.

> "When an LLM compiles a PDF into a wiki article, it loses precise page numbers unless explicitly instructed to extract and preserve them. Paraphrases by default. Has no built-in mechanism to link a claim back to 'page 47, paragraph 3'."

So `research-and-citations.md` must mandate page-level provenance; the LLM will not do it on its own.

## CLAUDE.md / AGENTS.md — the empirical evidence

### ETH Zurich AGENTbench (Feb 2026)

Gloaguen, Mündler, Müller, Raychev, Vechev (ETH Zurich + LogicStar), "Evaluating AGENTS.md: Are Repository-Level Context Files Helpful for Coding Agents?" AGENTbench: 138 real-world Python tasks from 12 less-popular repositories (avoiding SWE-bench memorization bias) where maintainers had committed actual context files. Four agents (Claude Code with Sonnet 4.5, Codex with GPT-5.2 and GPT-5.1 Mini, Qwen Code) × three conditions (no file / LLM-generated / human-written).

1. LLM-generated context files reduce task success by ~3% on average vs no file.
2. Context files of any kind increase inference cost 14–22% (2–4 extra tool calls per task).
3. Human-written files give ~4% improvement over no file, still with the cost overhead.
4. Stronger models do not produce better context files: GPT-5.2-generated files improved SWE-Bench but degraded AGENTbench.
5. Context files do not help agents find files faster; steps to relevant files were roughly unchanged even with codebase overviews.
6. GPT-5.1 Mini re-read context files already in its window — pure waste.
7. Agents follow instructions faithfully (mention `uv` and agents use it 1.6× per instance vs <0.01× without), but the broader exploration the file triggers does not improve outcomes.

Sources: https://arxiv.org/abs/2602.11988 · https://www.infoq.com/news/2026/03/agents-context-file-value-review/ · https://academy.dair.ai/blog/agents-md-evaluation · https://www.augmentcode.com/guides/how-to-build-agents-md · https://devcenter.upsun.com/posts/agents-md-less-is-more/

### The skill's rule

`claude-code-integration.md` does not recommend a project `CLAUDE.md` announcing the blueprint upfront:

- Start with no `CLAUDE.md`; README and existing docs are enough for most tasks.
- Add rules iteratively, only for a recurring failure pattern, not a one-off.
- Write for the gap, not the overview: divergent tool choices (`use uv, not pip`), non-obvious test configuration, custom build commands. Skip anything inferable from `package.json`, `pyproject.toml`, `README.md`, `tsconfig`.
- Target under 150 lines: frontier thinking models follow ~150–200 instructions reliably and Claude Code's system prompt already spends ~50.
- Hooks over CLAUDE.md for anything that must happen every time: hooks are deterministic, instructions advisory. Anthropic: "Use hooks for actions that must happen every time with zero exceptions."
- Delete most of what `/init` generates; the starter's obvious filler competes for attention.

### The system-reminder injection

HumanLayer found Claude Code injects, with every CLAUDE.md load, a system-reminder saying the context "may or may not be relevant to your tasks" and not to respond to it unless highly relevant — Anthropic telling the model to ignore CLAUDE.md when it is not relevant. The more bloated the file, the more likely it is ignored. Source: https://www.humanlayer.dev/blog/writing-a-good-claude-md

### The hidden value: forcing articulation

> "I've maintained a CLAUDE.md file for about 3 months across two projects and the improvement is noticeable but not for the reasons you'd expect. The actual token-level context it provides matters less than the fact that writing it forces you to articulate things about your codebase that were previously just in your head… Once that's written down, the agent picks it up, but so does every new human on the team."

For bleu, writing the schema rules in `.claude/rules/blueprint-schema.md` forces implicit conventions explicit — for the agent, future humans, and future you.

### Standardization and layout

In December 2025 AGENTS.md was donated to the Agentic AI Foundation (AAIF) under the Linux Foundation, alongside Anthropic's MCP and Block's Goose. For multi-tool teams, `CLAUDE.md` as a symlink to `AGENTS.md` prevents drift. Context files can sit at any directory level; the agent reads the one closest to the file being edited, and more deeply nested files take precedence in conflicts (Codex spec).

## Context engineering

Anthropic, "Effective context engineering for AI agents" (Sept 2025, with Claude Sonnet 4.5): https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents

> "Building with language models is becoming less about finding the right words and phrases for your prompts, and more about answering the broader question of 'what configuration of context is most likely to generate our model's desired behavior?'"

Context engineering manages the full context state (system instructions, tools, MCP, external data, message history) over multiple turns; prompt engineering is a subset. System prompts follow a Goldilocks principle — not brittle-hardcoded, not vague. Core principle: "find the smallest possible set of high-signal tokens that maximize the likelihood of some desired outcome."

### Failure modes (Weaviate)

https://weaviate.io/blog/context-engineering — four modes as context grows; the Curator and Auditor exist to prevent them:

1. **Context Poisoning** — incorrect/hallucinated information enters and compounds as agents reuse it.
2. **Context Distraction** — too much past information; the agent repeats past behavior instead of reasoning fresh.
3. **Context Clash** — contradictory information misleads the agent.
4. **Context Anxiety** — the model wraps up early believing it is near its limit (Anthropic harness post).

Weaviate's six components: Agents / Query Augmentation / Retrieval / Prompting / Memory / Tools.

**Lost in the middle:** agents ignore CLAUDE.md instructions buried mid-file. Mitigation: keep files short, critical rules early, new sessions for new tasks; as context grows agents preserve architectural decisions while discarding redundant tool outputs.

**Agentic search over pre-computed embeddings:** exploring just-in-time with glob/grep avoids stale indexing and gives the agent autonomy. For bleu, the Curator discovers what is in `blueprint/` with Glob/Grep; `index.md` is a navigation aid, not a substitute for looking.

## Three directories and `outputs/`

The canonical markdown-wiki layout is three directories: `raw/` (immutable sources), `wiki/` (LLM-compiled, LLM-maintained), and `outputs/` (query responses, synthesized reports, analysis). Every query produces a persistent, auditable document in `outputs/` — the markdown equivalent of "save your work." For bleu: `blueprint/outputs/` holds what the human asked the wiki to produce; the compiler does not write there, the user's queries do.

Hard rule: "You rarely ever write or edit the wiki manually — it's the domain of the LLM." The Curator enforces this; if the human is hand-editing `blueprint/plan/`, the workflow has gone wrong. The human's role is sourcing, steering, and asking questions, not bookkeeping.

APQC (2024): knowledge workers lose 1.8 hours every day searching for information — the problem the pattern attacks with a structured, AI-maintained base with traceable claims.

## Skills portability and versioning

- Skills are portable across coding agents: a SKILL.md written for Claude Code loads in Cursor, Amp, Goose, etc., same frontmatter and activation logic.
- Skill versioning is unsolved: no built-in version field; the pattern is directory structure (`.claude/skills/v1/`, `v2/`) and pinning production deployments to a version.
- Anthropic released a Skill-Creator testing framework in March 2026: "Agent skills are notorious for fooling you into believing they work." Systematically test skills that ship to production, including this one. Source: https://thenewstack.io/agent-skills-anthropics-next-bid-to-define-ai-standards/
- For bleu: document the version obviously in SKILL.md, recommend pinning `.claude/skills/bleu/` to a known version, and treat the reference files as the unit of versioning.
