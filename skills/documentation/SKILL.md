---
name: documentation
description: Create or improve documentation by routing to the right approach. Handles code comments (inline audit/cleanup), system docs (READMEs, API docs, architecture), and templates. Use when writing, auditing, or improving any form of documentation.
---

# Documentation

Route documentation tasks to the right reference and execution path.

## Routing

Determine the task type from arguments and context, then load the matching reference:

| Signal | Task type | Load | Execute with |
|--------|-----------|------|--------------|
| "Clean up comments" in any file, folder or diff | Comment cleanup | The `/no-comments` command: `../../anvil/commands/no-comments/COMMAND.md` | Follow that command |
| Source file path (`.ts`, `.js`, `.py`, `.go`, `.rs`, etc.) | Code comments | [references/code-comments.md](references/code-comments.md) | Direct |
| Mentions "comments", "inline docs", "code comments" | Code comments | [references/code-comments.md](references/code-comments.md) | Direct |
| Markdown file path (`.md`) | System docs | [references/systems.md](references/systems.md) | **fixer** agent |
| Mentions README, API docs, architecture, `/docs/` | System docs | [references/systems.md](references/systems.md) | **fixer** agent |
| Multi-file scope or new documentation | System docs | [references/systems.md](references/systems.md) | **fixer** agent |
| Ambiguous | - | Ask user to clarify scope | - |

## Execution

### Code comments (handle directly)

Code-comment work is small, so follow these steps yourself:

1. Read target file(s) completely, identify language and patterns
2. Audit comments using the code-comments reference checklist
3. Apply fixes: remove comments outside the reference's keep list, and reshape the code a comment was excusing
4. Report changes: summarize removals and refactors
5. For multi-file requests, find changed files via `git status -s` or scope to the folder specified

Scope: only inline code comments. If asked about markdown/README/docs content, switch to system docs path.

### System docs (delegate to the **fixer** agent)

Pass these instructions when delegating:

**API Documentation:**
1. Read source files, types, route definitions, error handling paths
2. Plan structure using progressive disclosure layers from the systems reference
3. Write `{resource-name}.md` in `/docs/api/`
4. Cross-reference related endpoints and guides

**README Updates:**
1. Audit existing README.md, package.json, configs, entry points
2. Update: quick start within first 30 lines, installation, config, links to `/docs`
3. Verify all code examples are runnable

**Architecture Documentation:**
1. Read core modules, trace dependencies, identify design decisions
2. Document decisions focusing on WHY, not just WHAT
3. Draw flows as a Mermaid code block
4. Write docs in `/docs/architecture/`

For writing style and tone, use the **writer** skill with **The Engineer** persona.

### Location standards

| Doc Type | Location | Filename Pattern |
|----------|----------|------------------|
| Project overview | Root | `README.md` |
| API reference | `/docs/api/` | `{resource-name}.md` |
| Architecture | `/docs/architecture/` | `{topic}.md` |
| Guides/How-to | `/docs/guides/` | `{topic}.md` |

## Examples

| Input | Routes to |
|-------|-----------|
| `/documentation src/utils/auth.ts` | Code comments |
| `/documentation clean up comments in unstaged changes` | Comment cleanup |
| `/documentation README` | System docs |
| `/documentation API docs for /users endpoint` | System docs |
| `/documentation architecture overview` | System docs |
