---
name: cct-catalog
description: "Index of the Claude Code Templates (davila7/claude-code-templates, aitmpl.com) library installed 2026-11-30: where its 2,116 catalogued components went in this workspace, what was installed as active skills, what was merged/replaced, and what is archived-only (hooks, MCPs, settings — never activated). Consult before looking for a CCT component or re-installing from that repo."
---

# Claude Code Templates — local catalog (installed 2026-11-30)

Source repo: `github.com/davila7/claude-code-templates` (aitmpl.com), cloned to quarantine at
`~/workspace/tweet-skills/cct/repo`. Full per-item install log: `~/workspace/tweet-skills/cct/install-manifest.json`.
Backups of every replaced/merged original: `~/workspace/tweet-skills/cct/replaced/<name>/`.

## Inventory (repo catalog `docs/components.json` — 2,116 components)

| Type | Count | Where it went |
|---|---|---|
| skills | 988 | Installed as skill folders in `~/workspace/custom-skills/` (see collision rules below). 75 of them are external-source pointers in the repo itself (folder holds only `source.json` naming an upstream repo + pinned commit; no SKILL.md ships in CCT) — copied as-is, not loadable until fetched from upstream. |
| agents | 424 | Each converted to a skill folder (SKILL.md = name/description frontmatter + the agent's full text). |
| commands | 288 | Each converted to a skill folder the same way. |
| hooks | 65 (95 files) | **ARCHIVED ONLY** — `~/workspace/tweet-skills/cct/library/hooks/`. Never activated. |
| mcps | 161 | **ARCHIVED ONLY** — `~/workspace/tweet-skills/cct/library/mcps/`. Configs only; nothing connected. |
| settings | 88 (91 files) | Archived — `~/workspace/tweet-skills/cct/library/settings/`. |
| mods | 51 (390 files) | Archived — `~/workspace/tweet-skills/cct/library/mods/`. |
| loops | 18 | Archived — `~/workspace/tweet-skills/cct/library/loops/`. |
| sandbox | 11 (25 files) | Archived — `~/workspace/tweet-skills/cct/library/sandbox/`. |
| plugins | 8 | Archived — `~/workspace/tweet-skills/cct/library/plugins/`. |
| templates | 14 (58 files, from `cli-tool/templates`) | Archived — `~/workspace/tweet-skills/cct/library/templates/`. |

## ⚠️ Archived means NOT active

Hooks define shell commands and MCP entries define external servers. Per Amir's standing safeguards they were
**filed, never wired up**: no hook will run, no MCP server is connected, no setting was applied. Activating any
of them needs a separate, explicit review and Amir's go-ahead for that specific item.

## Collision handling (Amir's policy, applied 2026-11-30)

Against the ~945 pre-existing skill folders: **1,474 installed new, 18 replaced** (CCT version clearly richer;
originals backed up), **66 merged** (union of files + folded-in content, merge note at the top of each SKILL.md;
both originals backed up), **85 installed with a `--cct` suffix** (existing local version richer), **57
intra-repo duplicate names** also installed with `--cct`. Nothing was dropped for being a duplicate.

## Danger scan (text-only, before install)

- `curl | sh` hits in 8 files — all documentation/defensive/test content (Factory AI install doc inside the
  `droid` agent text, the `skill-shell-guard` hook that *blocks* such pipes, security-judge prompts and test
  fixtures in mods, uv/Ollama one-liners inside fine-tuning reference docs). No install-time payloads.
- `rm -rf` hits — a Dockerfile `apt` cache cleanup and the `cleanup-cache` command (its documented job is
  deleting dev caches). Intentional, user-invoked content.
- Credential harvesting, base64-decode-and-exec, netcat exfiltration: **zero hits**.
- Hook command strings reviewed: local actions only (git, formatters, linters, notifications to the user's own
  configured Slack/Discord/Telegram webhooks, security guards). Archived regardless.
