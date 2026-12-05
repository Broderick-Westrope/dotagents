---
name: pruning-agent-text
description: "Audits the text agents load (memory files, skills, commands, agents, system prompts) against code and usage, moves rules into lints and tests, and prunes the rest. Use when asked to prune, cull or audit agent instructions or skills."
---

# Pruning agent text

Agent-facing text drifts from the code it describes and piles up faster than anyone removes it. This procedure finds what the code already says, what a check could enforce, what is wrong, and what nothing uses, then replaces prose with enforcement and deletes the rest. It works on any repo or skill set: a personal plugin, a team's skills repo, a hosted agent's prompts.

## 0. Mode and safety

- **Apply mode** when the user owns the text: edit, delete and commit in a linked worktree.
- **Propose mode** when others own or rely on it (a shared skills repo, another team's agent): produce a report or a PR for review, and delete nothing on your own say-so. One person's sessions don't show a team's usage.
- In a shared repo, read the latest default branch (`git fetch` only moves remote-tracking refs, so read `origin/<default>`) or a code-search index, and state which revision you read.
- Either way: leave untracked files alone (deleting them can't be undone) and never push or merge unless asked.

## 1. Scope

List every piece of agent-facing text in scope with its byte size and **load mode**:

- **Always loaded**: memory files (`AGENTS.md`, `CLAUDE.md`, nested ones the harness auto-loads), skill descriptions, agent routing fields, system prompts and tool descriptions. Record **who pays**: every consumer, contributors to that repo only, or opt-in users.
- **Injected**: text a hook or plugin adds on an event (e.g. a skill body inlined when a matching file is read). Record its trigger and any size cap.
- **On demand**: skill bodies, references, commands, agent bodies, and skills hidden from model invocation (e.g. `unlisted: true`, `disable-model-invocation: true`). These cost nothing until opened.

Scope is text a harness loads plus files that loaded text tells the agent to read; fixtures, tests and lockfiles are out. Find out from the harness, not by assumption, what it loads: measure what it actually lists (name, description and any similar fields), not file size, and check for a listing budget or truncation. Rank the work by always-loaded bytes. Done when every file in scope has a size and a load mode.

## 2. Evidence

For each skill, command and agent, gather:

- **Usage**: loads or invocations and last use. First look for existing usage data on the target (a usage review in its docs, PRs or team channels) and cite its date and window. Then use every source that exists: [references/usage-sources.md](references/usage-sources.md) covers Anvil, Claude Code, hosted agents and repo history; `scripts/usage.py` reads the local ones. Count agents from subagent or task calls. Before recording zero, grep for programmatic callers (CI workflows, orchestrators or skills that load it, hosted agents). When callers exist or no source does, record "usage unknown"; unknown is never a reason to delete.
- **Provenance**: inherited (a fork, a vendored set, another team) or written by the owner, from `git log --follow`. In a shared repo, also the last author and owning team (e.g. `CODEOWNERS`).

Done when every item has a usage figure or "usage unknown", and a provenance.

## 3. Classify

Check each claim (a bullet, sentence or short paragraph telling the agent something; in a description, each trigger branch) against its source and give it one class, citing `file:line` or the command you ran. When the source lives in other repos, use a code-search tool if you have one.

| Class | Meaning | Action |
|---|---|---|
| Restates | Repeats what code, config, `--help` or the directory layout says, findable in one lookup | Delete |
| Enforced | A linter, test, type, schema or the harness already enforces it | Delete |
| Enforceable | A lint rule, test, type, schema or script could check it | Step 4, then delete |
| Stale | Wrong against the current code or tools | Fix or delete |
| Duplicated | Same meaning elsewhere in the same context (including co-injected skills), or a copy of a source of truth it could link to | Keep one source, or link |
| No-op | Something the model does by default | Delete |
| Judgement | A why, a gotcha, a convention nothing else states | Keep, shortened to one line |
| Unverified | The code it describes isn't reachable from here (another repo, no checkout or code search) | Keep, and list it |

Use explorer subagents for this step when you have them, one per area, so the classification is exhaustive without flooding your context. Done when every claim in the always-loaded files has a class with evidence, and each section of the on-demand files has one, verified against its largest claims.

## 4. Enforce

For each enforceable claim, in the target repo's own tooling:

1. Find what already exists before proposing anything new: a rule in a linter the repo or org already runs (including one that only reports and could be made blocking), a shared config package, a CI step, a schema, a hook, a script in the repo. Prefer enabling or tightening it over adding a tool. If it already enforces the claim, the claim is Enforced and the prose goes.
2. Add the check (enable a linter, add a test or a lint script) and fix every existing violation. If the violations are far more than expected or need behaviour changes, skip it and keep the prose.
3. Make sure CI runs it, not just a local task.
4. Run the full test suite: rewriting code to satisfy a new lint can break behaviour or coverage gates.
5. Delete the prose the check replaced.

When the code the text describes lives in another repo, list the check with that repo, the proposed rule and an estimate of its violations instead of adding it; add checks to the text's own repo only for rules about that repo.

Done when each check passes locally and is wired into CI with its prose gone, or is listed for its repo.

## 5. Prune

- Delete or fix every restated, enforced, stale, duplicated and no-op claim.
- Unused items (no use over the full history, or none in months): delete inherited ones; propose deleting ones the owner wrote. Before hiding or deleting, grep for everything that names the item (preloads, other skills, docs, orchestrators that load it by name, which break when it's hidden) and update those pointers.
- In a shared repo, propose a staged retirement: hide, then move (naming the destination, e.g. the owning repo's `AGENTS.md`), then delete.
- Shorten always-loaded pointers (descriptions, routing fields) to the distinct triggers they need, by the target repo's own writing guide if it has one, else the **writing-for-agents** skill.
- Changes that alter behaviour, such as merging prompt sections that overlap or contradict, go on the decisions list instead. They need an ablation eval (run the same tasks with and without the text and compare), or the owner's call.

Done when the repo's tests and lints pass and a grep for each deleted name finds nothing stale.

## 6. Report

Lead with what changed and what needs the user. In propose mode, every change below is a proposal and every figure a projection. For large targets, use a table per area with `file:line` evidence. Include:

- Always-loaded bytes before and after, per area.
- Checks added or proposed, with the violations each found or is estimated to find.
- Deletions, with sizes and the evidence for each.
- **Decisions**: everything you held back and why (owner-written, behaviour-changing, usage unknown, unverified).
- **Worth using**: items with low use that look valuable, each with the moment to reach for it. Inherited sets often hold good tools nobody learned about.
