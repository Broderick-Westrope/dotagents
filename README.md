# dotagents

Personal commands, skills, and specialist agents for AI coding harnesses, like dotfiles for agents. The prompts are meant to outlast any particular harness; harness-specific wiring lives in its own folder (currently `anvil/` for [Anvil](https://github.com/Broderick-Westrope/anvil)).

NOTE: This is a fork, to customise my workflow. All credit for the original files goes to https://github.com/rileyhilliard

<img src="/assets/hackerman.gif" width="100%" alt="hackerman">

## What's Included

### Commands

Quick workflows for everyday development tasks:

| Command                                                     | Description                                                        |
| ----------------------------------------------------------- | ------------------------------------------------------------------ |
| [/explain-ts](anvil/commands/explain-ts/COMMAND.md)         | Explain TypeScript code or a TS diff to a Go developer             |
| [/review](anvil/commands/review/COMMAND.md)                 | Multi-model code review with deduplicated findings                 |
| [/review-guide](anvil/commands/review-guide/COMMAND.md)     | Write a REVIEW_GUIDE.md that explains a change and orders its files |
| [/grill](anvil/commands/grill/COMMAND.md)                   | Think through a feature and write a design doc                     |
| [/build](anvil/commands/build/COMMAND.md)                   | Build an early version, then challenge and review the diff         |
| [/wtp-pruning](anvil/commands/wtp-pruning/COMMAND.md)       | Classify wtp worktrees and flag the stale ones                     |
| [/coordinate](anvil/commands/coordinate/COMMAND.md)         | Check a Linear story across PRs and preview guidance for its workers |
| [/pr-triage](anvil/commands/pr-triage/COMMAND.md)           | Sort your open PRs into merge, chase, refine, open, rework and close |
| [/survey-architecture](anvil/commands/survey-architecture/COMMAND.md) | Rank structural problems in existing code with evidence  |
| [/sitrep](anvil/commands/sitrep/COMMAND.md)                 | Get back up to speed on a long session: what's settled, what needs you, what's next |
| [/health-check](anvil/commands/health-check/COMMAND.md)     | Run a topic health check now, with you present                     |
| [/wrap](anvil/commands/wrap/COMMAND.md)                     | End a session: file what's worth keeping in your notes and close the tab |
| [/today](anvil/commands/today/COMMAND.md)                   | Start-of-day brief across your topics, GitHub, Linear and Slack; wraps leftover sessions |
| [/shutdown](anvil/commands/shutdown/COMMAND.md)             | End-of-day record of what moved and the first thing for next time |
| [/no-comments](anvil/commands/no-comments/COMMAND.md)       | Delete comments that narrate or excuse code, then fix what they excused |

### Skills

Reusable development patterns:

**Testing & Quality:**

| Skill                                                                                | Description                                              |
| ------------------------------------------------------------------------------------ | -------------------------------------------------------- |
| [writing-tests](skills/writing-tests/SKILL.md)                                       | Testing Trophy methodology, behavior-focused tests       |
| [verification-before-completion](skills/verification-before-completion/SKILL.md)     | Verify before claiming success                           |
| [euc-dev-testing](skills/euc-dev-testing/SKILL.md)                                   | What's possible, cheap and worth it in Eucalyptus dev    |

**Debugging & Problem Solving:**

| Skill                                                                  | Description                                          |
| ---------------------------------------------------------------------- | ---------------------------------------------------- |
| [systematic-debugging](skills/systematic-debugging/SKILL.md)           | Four-phase debugging framework                       |
| [reading-logs](skills/reading-logs/SKILL.md)                           | Efficient log analysis using targeted search         |

**Code Quality:**

| Skill                                                                | Description                                                 |
| -------------------------------------------------------------------- | ----------------------------------------------------------- |
| [refactoring-code](skills/refactoring-code/SKILL.md)                 | Behavior-preserving code improvements                       |
| [go-style](skills/go-style/SKILL.md)                                 | Go package depth, extraction, interface types, errors, tests |
| [ts-style](skills/ts-style/SKILL.md)                                 | Plain TypeScript a Go developer can review in one read      |
| [codebase-design](skills/codebase-design/SKILL.md)                   | Unlisted. Red flags, review severity and design comparison (Ousterhout, Fowler, Feathers) |
| [surveying-architecture](skills/surveying-architecture/SKILL.md)     | Unlisted. Procedure behind `/survey-architecture`            |
| [why](skills/why/SKILL.md)                                           | Unlisted, vendored from pstack. Cited history behind a piece of code; the one skill @comment-sicko may load |
| [handling-errors](skills/handling-errors/SKILL.md)                   | Error handling best practices                               |

**Design & Building:**

| Skill                                                                | Description                                                      |
| -------------------------------------------------------------------- | ---------------------------------------------------------------- |
| [grilling](skills/grilling/SKILL.md)                                 | Interview and design exploration, adapts to the user's clarity   |
| [writing-design-docs](skills/writing-design-docs/SKILL.md)           | Design doc template and review loop for `/build`                 |
| [planning-products](skills/planning-products/SKILL.md)               | Product feature definition from a PM perspective                 |
| [architecting-systems](skills/architecting-systems/SKILL.md)         | Clean, scalable system architecture for the build phase          |
| [domain-modeling](skills/domain-modeling/SKILL.md)                   | Keep a GLOSSARY.md and ADRs so names and decisions stay consistent |
| [statechart](skills/statechart/SKILL.md)                             | Model-check a state machine in TLA+, or map a Lean 4 proof, and draw it in Mermaid (vendored from pstack) |
| [gh-stack](skills/gh-stack/SKILL.md)                                 | Stacked PRs with gh-stack (vendored from github/gh-stack) |
| [agent-browser](skills/agent-browser/SKILL.md)                       | Browser automation through the agent-browser CLI (vendored from vercel-labs/agent-browser) |
| [hex-annotate](skills/hex-annotate/SKILL.md)                         | Reading Hex Annotate screen captures and the `hex annotate` CLI (vendored from anomalyco/hex) |
| [skill-creator](skills/skill-creator/SKILL.md)                       | Create, edit and evaluate skills (vendored from anthropics/skills) |
| [design](skills/design/SKILL.md)                                     | Frontend design skill                                            |
| [onboarding-systems](skills/onboarding-systems/SKILL.md)             | Guided onboarding into complex microservices                     |

**Documentation & Writing:**

| Skill                                                    | Description                                                                                               |
| -------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| [writer](skills/writer/SKILL.md)                         | Writing style guide with personas for engineering, architecture, PM, teaching, commits, outreach, posts and reviews |
| [documentation](skills/documentation/SKILL.md)           | Route to the right documentation approach (code comments, system docs, templates)                         |

**Data:**

| Skill                                                    | Description                                                         |
| -------------------------------------------------------- | ------------------------------------------------------------------- |
| [writing-sql](skills/writing-sql/SKILL.md)               | SQL best practices and query optimization                           |

**Git & Code Review Workflow:**

These are intended to be complementary to the Anvil builtin skills.

| Skill                                                                              | Description                                                  |
| ---------------------------------------------------------------------------------- | ------------------------------------------------------------ |
| [receiving-code-review](skills/receiving-code-review/SKILL.md)                     | Evaluate and respond to code review feedback                 |

**Meta Skills:**

| Skill                                                              | Description                                          |
| ------------------------------------------------------------------ | ---------------------------------------------------- |
| [visualizing-topics](skills/visualizing-topics/SKILL.md)           | Build interactive HTML visualizations with animation |
| [mining-corrections](skills/mining-corrections/SKILL.md)           | Mine past sessions for repeated corrections into a ledger |
| [pruning-agent-text](skills/pruning-agent-text/SKILL.md) | Audit agent text against code and usage, move rules into lints and tests, prune the rest |
| [writing-for-agents](skills/writing-for-agents/SKILL.md)           | Write skills, commands, agents and memory files (adapted from [mattpocock/skills](https://github.com/mattpocock/skills), MIT) |

### Agents

Specialists the Anvil orchestrator delegates to:

| Agent                                                        | Description                                              |
| ------------------------------------------------------------ | -------------------------------------------------------- |
| [@oracle](anvil/agents/oracle.md)                            | Strategic advisor for high-stakes decisions and hard bugs |
| [@explorer](anvil/agents/explorer.md)                        | Fast codebase search and pattern matching                |
| [@librarian](anvil/agents/librarian.md)                      | External documentation and library research              |
| [@designer](anvil/agents/designer.md)                        | UI/UX specialist for polished user experiences           |
| [@fixer](anvil/agents/fixer.md)                              | Fast, bounded implementation                             |
| [@planner](anvil/agents/planner.md)                          | Feature planning and spec writing                        |
| [@tester](anvil/agents/tester.md)                            | Test strategy, analysis, and planning                    |
| [@reviewer](anvil/agents/reviewer.md)                        | Comprehensive code and PR review                         |
| [@convention-reviewer](anvil/agents/convention-reviewer.md)  | Convention compliance review                             |
| [@devils-advocate](anvil/agents/devils-advocate.md)          | Rigorous critique of specs, plans, and designs           |
| [@comment-sicko](anvil/agents/comment-sicko.md)              | Deletes comments and flags the code they excuse (vendored from pstack) |

---

## Installation

Add the plugin to your `anvil.json`:

```jsonc
{
  "plugins": [
    {"path": "~/path/to/dotagents"}
  ]
}
```

The root `anvil-plugin.json` points Anvil at `skills/`, `anvil/commands/`, and `anvil/agents/`. Names are bare by default (e.g. `/review`, `@oracle`); the `ce:` prefix is only added if there's a naming collision with a higher-priority source.

### Verify Installation

```bash
/review
@reviewer
```

---

## Usage Examples

**Review before merge:**

```bash
/review
```

**Design and build a feature:**

```bash
/grill     # design doc; build now or park it
/build     # early version, build note, devils-advocate, cleanup, /no-comments, review
```

**Clean up legacy code:**

```bash
/survey-architecture internal/agent   # ranked candidates with evidence
```

### Commands vs Skills vs Agents

- **Commands** (`/review`, `/grill`) are quick shortcuts for routine tasks
- **Skills** (`writing-tests`) are reusable workflows that guide specific development patterns
- **Agents** (`@oracle`, `@fixer`) are specialists the orchestrator delegates to

## Project Structure

```
dotagents/
├── anvil-plugin.json   # Anvil plugin manifest
├── anvil/
│   ├── commands/       # Slash commands (<name>/COMMAND.md)
│   └── agents/         # Specialist agents
├── skills/             # Skills (<name>/SKILL.md)
├── plans/              # Design docs
├── scripts/            # lint.py, vendor.py and its vendor.json lock
├── licenses/           # Licenses of vendored sources
└── assets/
```

A command is a `COMMAND.md` prompt, with any references it reads alongside it.

## Linting

Run `python3 scripts/lint.py` before committing (CI runs it on every push and PR). It checks the files against what Anvil actually reads: skill names and description length, frontmatter keys Anvil ignores, `$UPPER` words that would become required command arguments, `references/` and `scripts/` paths that don't resolve, `skills:` and `delegates_to:` entries, unlisted skills nothing names, hard-wrapped paragraphs, and vendored files edited by hand.

## Vendored files

Some skills and agents are copied from other repos at a pinned commit, listed in `scripts/vendor.json`: currently `statechart`, `why` and `@comment-sicko` from [pstack](https://github.com/cursor/plugins/tree/main/pstack) (MIT), `gh-stack` from [github/gh-stack](https://github.com/github/gh-stack) (MIT), `skill-creator` from [anthropics/skills](https://github.com/anthropics/skills) (Apache-2.0, license inside the skill), `agent-browser` from [vercel-labs/agent-browser](https://github.com/vercel-labs/agent-browser) (Apache-2.0), and `hex-annotate` from [anomalyco/hex](https://github.com/anomalyco/hex) (MIT). Their licenses are in `licenses/`. They replace hand-installed copies, which no installer kept current. Upstream owns their contents; only the frontmatter of a vendored `SKILL.md` or agent file is ours, since Anvil reads different keys. Lint checks only their frontmatter, and fails when anything else in them changes by hand.

`/no-comments` is our own rewrite of pstack's `no-comments` skill, since that one depends on pstack's workflow skills and Cursor's tools. It's listed under `rewrites` in the lock, so sync says when upstream's version changes and you compare the two by hand. Where ours differs:

- A fix that needs a redesign is reported open rather than shaped with pstack's `/architect`.
- A diff scope covers only the lines the diff adds or changes, and leaves generated and vendored files alone.
- It keeps tool directives and comments the repo's own conventions require, and restores any deletion that breaks tests, lint or the type checker.
- Unattended, it keeps a constraint comment and reports it open, where upstream deletes it.

```bash
python3 scripts/vendor.py sync               # re-copy at the pinned commit and say whether upstream has moved
python3 scripts/vendor.py sync pstack HEAD   # move one source to upstream's latest (or a tag), keeping our frontmatter
git status; git diff                         # review what upstream changed, including new files
```

## Resources

- [Anvil](https://github.com/Broderick-Westrope/anvil)
- [Claude API Docs](https://docs.anthropic.com/)
- [Model Context Protocol](https://modelcontextprotocol.io/)

## License

MIT - Use it, share it, make it better.
