---
description: Delete comments that narrate or excuse code, then fix the workarounds they excused
argument_hint: "[files, diff or instructions]"
---

Scope: `$ARGUMENTS` when given (files, a diff, or instructions). Otherwise the current branch's diff against its base branch (default `main`), including uncommitted changes. For a diff, only comments on lines it adds or changes are in scope, so the change picks up no unrelated churn.

1. Dispatch **comment-sicko** with the scope, including the added-or-changed-lines limit for a diff, and nothing else; its prompt holds the rules.
2. Read its keep list in `../../agents/comment-sicko.md` and load the style skills for the languages in scope, then check its report and `git diff` against them:
   - Revert any change to application code and any edit outside the scope.
   - Restore a deleted comment only when it matches a keep-list exception exactly, or when the repo's memory files or style skills require it (for example a TODO that links a ticket).
   - A comment it kept stays only when it is about something we cannot change (a vendor, platform or protocol); delete the rest.
   - Reject a `MUST KILL` flag whose reason is wrong or that treats deliberate code as a workaround. Before accepting a kill or keep that rests on a thin `IMPORTANT` or `do not remove`, trace the symbol it names or follow the **why** skill on it.
   - Look for lint and type-checker suppressions in scope that it missed. One whose rule protects correctness or safety becomes a `MUST KILL` flag.
   - If the report fails these checks badly, revert its edits and rerun it once with the failure named. If the rerun fails too, revert, stop, and report it.
3. For each accepted `MUST KILL` flag, make the smallest in-scope fix that leaves the code needing no comment: delete the dead path, drop the parameter, rename, use the real API, or remove the suppression and fix what the rule caught. When the fix needs a redesign or reaches outside the scope, leave the code as it is and report the flag as open.
4. A comment that guarded a constraint (`do not remove`, `talk to X before changing`) is gone either way. When a type, test or lint rule could enforce the constraint cheaply, offer it to the user; otherwise report the constraint as open.
5. Run the tests, lint and type checker for the touched files, and restore any deleted comment they then fail on. When the scope was committed work, commit the comment deletions, then each fix, as separate commits.
6. Report the comments deleted and restored, the flags rejected and why, the fixes made, the encodings offered, and the flags and constraints left open.
