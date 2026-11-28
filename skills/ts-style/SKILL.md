---
name: ts-style
description: "Plain TypeScript a Go developer can review in one read: loops over long chains and reduce, flat control flow, concrete types, shallow updates. Use when writing, editing, or reviewing TypeScript or TSX."
---

# TS Style

Brodie reviews TypeScript as a Go developer. Write **plain** TypeScript: code a Go developer reads top to bottom once and understands, with no construct that needs a second pass to work out what it does. When two idiomatic ways exist, pick the one that reads more like Go.

## Precedence

1. The repo's own docs (`AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`) and its consistent existing patterns.
2. **euc-ts** in Eucalyptus repos. Its abstraction rules (rule of three, no one-off types or wrappers, no rename-only variables) are the helper rules; this skill doesn't restate them.
3. This skill.

When this skill conflicts with a higher rule, follow the higher rule and tell Brodie, since the conflict may be worth raising with the team.

## Rules

### Iteration

A single `.map` or `.filter`, or `.filter(...).map(...)`, is plain. Past that, write one `for...of` loop that does the work in a single pass:

- a chain of three or more steps
- any `reduce`, other than summing numbers
- `flatMap`, or `Object.entries` / `Object.fromEntries` round trips

```ts
// before
const totals = Object.fromEntries(
  orders
    .filter((order) => order.status === 'paid')
    .map((order) => [order.customerId, order.items.reduce((sum, item) => sum + item.price, 0)]),
);

// after
const totals: Record<string, number> = {};
for (const order of orders) {
  if (order.status !== 'paid') {
    continue;
  }
  let total = 0;
  for (const item of order.items) {
    total += item.price;
  }
  totals[order.customerId] = total;
}
```

Use `for...of` for loops; keep `.forEach` for passing an existing function reference.

### Control flow

- Branch with `if` and early returns. A ternary picks between two plain values on one line, one level deep.
- Guard once at the top (`if (!patient) { return null; }`), then use plain property access. Repeating `a?.b?.c` through a function hides which values can actually be missing.
- Await in sequence so the function reads top to bottom. Use `Promise.all` for independent work, with the array of calls written inline. Write `async`/`await`, not `.then` chains.
- Wrap only the call that can throw in `try`, and handle the error right there.

### Types

- Write concrete types. Add a generic parameter when two callers pass different types.
- Annotate the return type of exported functions, so a reader sees the contract without inferring it.
- Keep mapped, conditional and template literal types out of business logic. Deriving a type from a runtime value, as **euc-ts** shows, is the exception.
- Narrow with `if`, `in` and discriminant checks the reader can see. Type predicates (`x is Foo`) and assertion functions are for shared libraries.

### Data

- Mutating a local object or array you just created is fine, as in Go. Build it, fill it, return it.
- Spread one level (`{ ...order, status: 'paid' }`). For a nested update, copy the inner object into a named `const`, change it, then assign it.
- Destructure one level, without renaming (`{ id: patientId }`) or defaults. Write those as ordinary statements.
- Name an intermediate result with a `const` when a call is nested more than two deep.

## Writing

Done when you have reread every function you changed and it passes the plain test: one read, top to bottom, no second pass. Rewrite any that fail before finishing.

## Reviewing

Apply every rule above to the changed lines. Report each break as a readability finding with the plain rewrite inline. Mark it a nit unless the construct hides a bug or an unhandled case, which is usually why it deserves more.
