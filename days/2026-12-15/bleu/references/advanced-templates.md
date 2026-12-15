# Advanced architecture — templates and examples

Detail for `advanced-architecture.md`. Open this when actually installing a
capability and you need the exact file formats: reflection proposal, auditor
hook, knowledge graph, schema rules, ontology, telemetry, and health report.

## Reflection proposal

Nominations go to `blueprint/.reflection/proposals/<timestamp>-<slug>.md` —
one file per proposal:

```markdown
# Proposal: <short title>

**Type:** new-rule | new-connection | rule-violation | promote | demote
**Severity:** high | medium | low
**Confidence:** high | medium | low

## What I observed
<Concrete: file paths, line references, examples.>

## What I propose
<The change. Be specific. If it's a rule, write the rule text exactly as it
should appear in .claude/rules/blueprint-schema.md.>

## Why
<The reasoning. Cite the wiki files that support this.>

## Risk if approved
<What could go wrong if this gets adopted. Honest.>

## Risk if rejected
<What stays broken. Also honest.>
```

## Auditor agent hook

In `.claude/settings.json` (verdict rules in main file §1):

```json
{
  "hooks": {
    "SubagentStop": [
      {
        "matcher": "kb-linter",
        "hooks": [
          {
            "type": "agent",
            "prompt": "Read every file in blueprint/.reflection/proposals/ that doesn't yet have a matching verdict in blueprint/.reflection/verdicts/. For each proposal: APPROVE if evidence is solid and the change doesn't touch architecture/data-model/AP-dependency-graph. ESCALATE if it touches any of those (write to blueprint/.reflection/escalations/<id>.md with a yes/no question for the human). REJECT if the proposal lacks file-path evidence or contradicts an existing rule in .claude/rules/blueprint-schema.md without retiring that rule. Write one verdict file per proposal at blueprint/.reflection/verdicts/<id>.md. Your tools are read-only against the wiki and the proposals; Write is allowed only inside .reflection/. Never write outside .reflection/.",
            "timeout": 180
          }
        ]
      }
    ]
  }
}
```

## Knowledge graph

File: `blueprint/.graph/graph.json`:

```json
{
  "nodes": [
    { "id": "auth-service", "type": "component", "file": "plan/03-components/auth-service.md" },
    { "id": "token", "type": "entity", "file": "plan/04-data-model.md#tokens" },
    { "id": "AP-02", "type": "action-point", "file": "action-points/AP-02-auth-token-model.md" }
  ],
  "edges": [
    { "from": "auth-service", "to": "token", "type": "manages" },
    { "from": "AP-02", "to": "auth-service", "type": "implements" },
    { "from": "AP-02", "to": "token", "type": "creates" }
  ]
}
```

## Schema rules starter file

File: `.claude/rules/blueprint-schema.md`

```markdown
---
description: Schema rules for the bleu workspace. Loads whenever Claude accesses any file under blueprint/.
paths: ["blueprint/**"]
---

# Blueprint schema rules

This file is the authoritative ruleset the Linter enforces. Every rule has an
ID, a scope, an enforcement level, and a rationale. Rules are added via the
reflection loop (Linter proposes, Auditor approves, human steers).

## R-01: Every action point must have a Verification section
**Scope:** action-points/AP-*.md
**Level:** ERROR
**Check:** the file contains a heading "## Verification" with at least one
  checkbox or testable assertion underneath.
**Rationale:** an AP without verification is a wish, not a plan. See
  references/action-point-template.md.

## R-02: Every plan/03-components/*.md must have Failure Modes
**Scope:** plan/03-components/*.md
**Level:** ERROR
**Check:** the file contains a heading "## Failure modes" with non-empty content.
**Rationale:** silently failing components are the #1 cause of expected-vs-actual
  mismatches in production.

## R-03: Every research/*.md must cite at least one primary source
**Scope:** research/*.md
**Level:** ERROR
**Check:** the file contains a "## Sources" section with at least one entry that
  has both a title and a URL.
**Rationale:** uncited research is a hallucination risk. See
  references/research-and-citations.md.

## R-04: No file path may be referenced in an AP unless the file is named in
  plan/01-architecture.md or plan/03-components/
**Scope:** action-points/AP-*.md
**Level:** WARN
**Check:** every path in the AP's "Files involved" table resolves to either
  (a) an existing file, or (b) a file mentioned in the architecture/components
  files as planned.
**Rationale:** prevents APs from inventing paths that don't fit the architecture.

## R-05: Every component file must appear in index.md
**Scope:** plan/03-components/*.md
**Level:** ERROR
**Check:** index.md contains the file's relative path under the Components section.
**Rationale:** files not in the index are invisible to future sessions.
```

## Ontology (optional, substantial blueprints)

File: `.claude/rules/blueprint-ontology.md` — core concept types and allowed
relationships. This gives the graph a typed schema; edges that don't match an
allowed relationship become lint findings.

```markdown
# Ontology

## Types
- **Component** - a unit of system functionality with its own file in plan/03-components/
- **Entity** - a data object defined in plan/04-data-model.md
- **ActionPoint** - an executable unit of implementation work in action-points/
- **Service** - an external integration in plan/05-integrations.md
- **Research** - a cited research note in research/

## Allowed relationships
- Component MANAGES Entity
- Component CALLS Component
- Component CALLS Service
- ActionPoint IMPLEMENTS Component
- ActionPoint CREATES Entity
- ActionPoint DEPENDS_ON ActionPoint
- Research INFORMS Component
- Research INFORMS ActionPoint
```

## Telemetry log

`blueprint/.telemetry/events.jsonl`:

```json
{"ts":"2026-04-07T14:32:00Z","event":"compile","agent":"curator","input":"raw/auth-notes.md","outputs":["plan/03-components/auth-service.md"],"tokens_in":4200,"tokens_out":1800}
{"ts":"2026-04-07T14:34:12Z","event":"lint","agent":"linter","findings":3,"errors":1,"warns":2}
{"ts":"2026-04-07T14:35:01Z","event":"audit","agent":"auditor","approved":2,"rejected":1,"escalated":0}
{"ts":"2026-04-07T14:40:00Z","event":"reflection-cycle","proposals":4,"approved":2,"rejected":1,"escalated":1}
```

## Wiki health report

`blueprint/.telemetry/health.md`:

```markdown
# Wiki health: 78 / 100

**Last updated:** 2026-04-07 14:40

| Metric | Score | Trend |
|---|---|---|
| Coverage | 92 | ↑ |
| Linkage | 65 | → |
| Citation density | 88 | ↑ |
| Lint debt | 70 | ↓ |
| Reflection freshness | 75 | → |

## What to fix first
1. Linkage is the weakest. The Reflector spotted 14 entity pairs that should be cross-linked but aren't. See .reflection/proposals/.
2. Lint debt has 3 open ERROR violations: AP-12 (no Verification), AP-19 (invented file path), plan/03-components/cache-layer.md (no Failure modes).

## Stats since last week
- Articles added: 12
- Articles edited: 31
- Tokens compiled: 84,000
- Lint fixes applied: 18
- Reflection cycles: 4
- Escalations resolved: 2
```

## Offering menu (wording)

> "Beyond the base wiki, I can add:
>
> 1. **Reflection loop** - Linter proposes improvements, Auditor validates, schema co-evolves.
> 2. **Knowledge graph + episodic/semantic split** - derived graph layer, separate episodic memory from synthesized articles.
> 3. **Agent team** - Researcher / Curator / Linter / Auditor with locked tool whitelists.
> 4. **Schema-as-code** - explicit rules in `.claude/rules/blueprint-schema.md` enforced on every cycle.
> 5. **Multimodal ingest** - PDFs, images, screenshots get described and compiled.
> 6. **Observability** - wiki health score and telemetry log.
> 7. **External integrations** - MCPs for GitHub, Linear, meeting notes, web search.
>
> These layer on top of the base workspace. Pick any subset. I'll show you the files I'd add before writing them."
