---
description: Delete comments that narrate or excuse code, then fix the workarounds they excused
argument_hint: "[files, diff or instructions]"
---

Scope: `$ARGUMENTS` when given (files, a diff, or instructions). Otherwise the current branch's diff against its base branch (default `main`), including uncommitted changes. Comments outside the scope stay as they are.

1. Dispatch **comment-sicko** with the scope alone; its prompt holds the rules and the keep list.
2. Check its edits with `git diff`. Revert any change to application code and any edit outside the scope. Restore a deleted comment only when it matches one of the agent's keep-list exceptions exactly. A comment it kept stays only when it is about something we cannot change (a vendor, platform or protocol); delete the rest.
3. For each `MUST KILL` flag, make the smallest in-scope fix that leaves the code needing no comment: delete the dead path, drop the parameter, rename, use the real API, or remove the suppression and fix what the lint rule caught. When the fix needs a redesign or reaches outside the scope, leave the code as it is and report the flag as open.
4. A comment that guarded a constraint (`do not remove`, `talk to X before changing`) is gone either way. When a type, test or lint rule could enforce the constraint cheaply, offer it to the user; otherwise report the constraint as open.
5. Run the tests and lint for the touched files. When the scope was committed work, commit the comment deletions, then each fix, as separate commits.
6. Report the comments deleted and restored, the fixes made, the encodings offered, and the flags and constraints left open.
