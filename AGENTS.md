# dotagents

Install: Anvil loads this plugin from the root checkout (`~/dev/helse/claude-essentials`), so fast-forwarding that checkout to `main` installs a merged change; there is nothing to build.

Vendored paths (`scripts/vendor.json`) belong to upstream: edit only the frontmatter of their `SKILL.md` or agent file, and take upstream changes with `python3 scripts/vendor.py sync pstack HEAD`.
