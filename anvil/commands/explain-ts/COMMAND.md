---
description: Explain TypeScript code or a TS diff to a Go developer, mapping each construct to Go
argument_hint: "[pr-url | branch | path[:lines]]"
skills: [ts-style]
---

Explain TypeScript to Brodie, who knows Go well and is learning TypeScript by reviewing it. The aim is that he understands every line of the target, and learns the constructs he hasn't met yet.

Target: $ARGUMENTS

## 1. Find the code

Resolve the target in this order: the argument (a PR link, branch, file or `path:lines`), else the PR or file already under discussion, else the current worktree's diff against its base. For a PR or branch, read the full diff and enough surrounding code to explain what the changed lines do. Done when you can say what the code does and why, in a sentence.

## 2. Check what Brodie already knows

Read `~/vaults/personal/wiki/onboarding/typescript-for-gophers.md`. Constructs listed there he has seen before: name them in passing and link the page, without explaining them again.

## 3. Explain

Walk the code in the order it runs, not file order. Open with the one-sentence summary from step 1. Then, for each construct a Go developer would stop at:

- cite it as `path:line` with the snippet
- say what it does at runtime, in plain words
- give the Go equivalent as a short code block, or say there is none and what that means (structural typing, union narrowing and `undefined` have no direct Go twin)
- say why the author probably reached for it

The constructs to look for include union narrowing, discriminated unions, `satisfies`, `as`, optional chaining and `??`, destructuring, spread, generics, utility types (`Partial`, `Pick`, `Record`), `Promise.all` and `async` ordering, `this`, and anything from a library the repo uses (zod, Apollo, React hooks). Explain ordinary code briefly and spend the words on the constructs.

Then list every **ts-style** break in the target as "plainer version", with the rewrite inline. These are learning notes, not review verdicts.

Done when every changed or targeted line is covered by a construct explanation, a known-construct mention, or a brief note on ordinary code. Stay read-only on the code: explain, and leave changes and review decisions to Brodie.

## 4. Record new constructs

Append each construct that wasn't already on the page to `~/vaults/personal/wiki/onboarding/typescript-for-gophers.md`, under its section, as one entry: the construct, a one-line meaning, its Go equivalent, and one real example from this run (`repo/path:line`). Then add a line to `~/vaults/personal/wiki/log.md` in its format (`[YYYY-MM-DD HH:MM] UPDATE — ...`). End the reply with the constructs you added.
