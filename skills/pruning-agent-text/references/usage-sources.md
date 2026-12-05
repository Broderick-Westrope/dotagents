# Usage sources

Where to find how often each skill, command and agent is used. Use every source that applies and say which you used; each has blind spots, listed with it.

## Local session history: `scripts/usage.py`

```bash
python3 <skill-dir>/scripts/usage.py [--source anvil|claude-code|all] [--since 2026-09-01] [--names names.txt] [--wide|--long] [--paths] [--max-skills-per-session 15]
```

`--names` takes lines like `skill go-style` or `command review` and reports exactly those, including ones at zero, so build it from the items in scope; any other kind exits 2. With `--names` it prints one row per name (`--wide`: `anvil_top`, `anvil_subagent`, `anvil_commands`, `cc_skill`, `cc_commands` as calls/sessions, then `last_used` across sources); `--long` gives one row per kind, scope and source. Read-only.

- A skill that is also a slash command shows up as both kinds and across sources (skill loads in one harness, command invocations in another): sum them, which the wide row makes easy.
- Hook-injected skill loads make no tool call in some harnesses (undercounted) and look like the model's own loads in others, so `scope=top` is an upper bound on the model choosing a skill.
- Audit or authoring sessions that read many SKILL.md files at once inflate counts, so sessions loading more than 15 distinct skills are excluded; stderr gives how many per source, and each source's window (oldest and newest record).
- Names collide across plugins and symlinked copies. `--paths` adds where each count came from: the SKILL.md directory or `by name` for Anvil, the plugin-prefixed name for Claude Code.

### Anvil

Reads `~/.local/share/anvil/anvil.db` (or `$ANVIL_GLOBAL_DATA/anvil.db`). A skill load is a `view` call with `skill_name`, or with a `file_path` ending in `SKILL.md`. A command is a `<command_expansion command="/name">` block, or a top-level user message starting with `/name`.

- Skills preloaded through a command's or agent's `skills:` frontmatter aren't tool calls, so they don't count. Check the frontmatter that names them.
- `scope=subagent` rows are loads inside subagents, with sessions counted as distinct root sessions. An agent that loads a skill on every run inflates its total; `scope=top` is the better signal of the model choosing it.
- Sessions from before Anvil stored `<command_expansion>` blocks hold the expanded body instead, so old command use is undercounted. Grep `messages.parts` for a distinctive line of the command's body if it matters.

### Claude Code

Commands come from `~/.claude/history.jsonl` (every typed prompt). Skill loads come from `Skill` tool calls in `~/.claude/projects/*/*.jsonl`.

- Claude Code deletes transcripts after about 30 days by default, so skill counts cover only recent sessions while command counts go back further.
- Plugin-namespaced names (`plugin:skill`) are reported without the prefix; `--paths` keeps it.
- `history.jsonl` has no session id, so command sessions are distinct (project, day) pairs: approximate.

## Hosted agents

For an agent that runs on a server (a review bot, an on-call agent), use its own logs or traces: find the tool call that loads a skill or a prompt section and count it per name over time, for example as a Datadog span or log query grouped by the skill-name attribute. Find the attribute from the harness code first; don't guess it. If the harness doesn't record skill loads, say so and treat usage as unknown. Adding that logging is a separate change for the owners.

## Repo history and references

Weak signals that work anywhere:

- `git log --follow` on the item: last change and who made it, which also gives provenance.
- References: grep the repo, sibling repos and docs for the name. Nothing naming an unlisted skill means it's unreachable.
- For a shared repo, ask the team or check its usage channel; one person's history is not the team's.
