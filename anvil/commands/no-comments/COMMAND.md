---
description: Delete comments that narrate or excuse code, then fix the workarounds they excused
argument_hint: "[files, diff or instructions]"
---

Scope: `$ARGUMENTS` when given (files, a diff, or instructions). Otherwise the current branch's diff against its base branch (default `main`), including uncommitted changes. For a diff, only comments on lines it adds or changes are in scope, so the change picks up no unrelated churn. Generated files (a `DO NOT EDIT` header) and vendored paths are out of scope.

If the tree has uncommitted changes, snapshot it first so you can revert the agent's edits without touching the user's work: `git stash create` for tracked files (it leaves the tree as it is), and a copy in a temp directory for untracked files in scope, which it skips.

1. Dispatch **comment-sicko** with the scope, including the added-or-changed-lines limit for a diff, and nothing else; its prompt holds the rules.
2. Read its keep list in `../../agents/comment-sicko.md` and load the style skills for the languages in scope, then check its report and `git diff` against them:
   - Revert any change to application code and any edit outside the scope, against the snapshot when there is one.
   - Restore a deleted comment only when it matches a keep-list exception exactly, is a directive a tool reads (`//go:build`, `//go:generate`, a shebang), is a TODO in the repo's format, guards a constraint (`do not remove`, `talk to X before changing`; step 4 decides its fate), or is required by the repo's memory files or style skills.
   - A comment it kept stays only under one of those same rules; delete the rest.
   - Reject a `MUST KILL` flag whose reason is wrong or that treats deliberate code as a workaround. Before accepting a kill or keep that rests on a thin `IMPORTANT` or `do not remove`, trace the symbol it names or follow the **why** skill on it.
   - Look for lint and type-checker suppressions in scope that it missed. One whose rule protects correctness or safety becomes a `MUST KILL` flag.
   - If the report fails these checks badly, revert its edits and rerun it once with the failure named. If the rerun fails too, revert, stop, and report it.
   - When the scope was committed work, commit the comment deletions now, so each later fix is its own commit and reverting one is a plain checkout.
3. For each accepted `MUST KILL` flag, make the smallest in-scope fix that leaves the code needing no comment: delete the dead path, drop the parameter, rename, use the real API, or remove the suppression and fix what the rule caught. When the fix needs a redesign or reaches outside the scope, leave the code as it is and report the flag as open.
4. For a comment that guards a constraint (`do not remove`, `talk to X before changing`), offer the cheapest type, test or lint rule that would enforce it, and wait for the user's answer: if they approve, encode it, then delete the comment; if they decline, keep it. When nobody is following along (inside another workflow such as `/build`), or there is no cheap encoding, keep the comment and report the constraint as open with that encoding, so the warning survives until someone decides.
5. Run the tests, lint and type checker for the touched files. Restore any deleted comment they then fail on, and revert any step 3 fix they fail on and report its flag as open. When the scope was committed work, commit each remaining fix separately.
6. Report the comments deleted and restored, the flags rejected and why, the fixes made, the encodings offered, and the flags and constraints left open.
