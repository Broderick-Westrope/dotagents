# Code Comments

**Core principle:** The best comment is the one you didn't need to write.

## Hierarchy

1. Make code self-documenting (naming, structure)
2. Use type systems for contracts
3. Add comments only for constraints the code cannot express and we cannot change

## When NOT to Comment

| Avoid | Why |
|-------|-----|
| `// Get the user's name` | Restates code |
| `@param {string} email` | Types already document |
| Stale comments | Misleading > missing |

## When TO Comment

Only for what the code cannot say and we cannot change. This is the keep list `/no-comments` enforces, so a comment written outside it gets deleted there.

### Constraints from outside our code

An external dependency, platform, vendor or protocol forces the behavior, ideally with a link:

```typescript
// The payments API rate-limits after 3 rapid failures, so back off exponentially
// Workaround for Safari collapsing flex children without min-width
// Per RFC 7231 §6.5.4, return 404 for missing resources
```

### Contracts and directives

Doc comments that define a public API, license headers, directives tools read (`//go:build`, `//go:generate`, `// prettier-ignore`, a shebang), lint suppressions whose rule is faulty, pedantic or style-only, and TODOs in the repo's format (below).

## Refactor Before Commenting

A surprise in our own code is a design problem. Reshape the code so it needs no comment:

| Instead of comment | Refactor to |
|-------------------|-------------|
| `// Get active users` | `const activeUsers = users.filter(u => u.isActive)` |
| `// 86400000 ms = 1 day` | `const ONE_DAY_MS = 24 * 60 * 60 * 1000` |
| `// Handle error case` | Extract to `handleAuthError(err)` |
| `// IMPORTANT: Assumes UTC - local timezone causes date drift` | `startOfUtcDay(date)`, or a type that only holds UTC dates |
| `// Map for O(1) lookup - benchmarked 3x faster` | `usersById`, with the benchmark in the commit message |
| `// eslint-disable-next-line no-floating-promises` | Await or handle the promise |

## TODO Format

Follow the repo's format. In Eucalyptus repos, put a Linear link after the marker:

```typescript
// TODO https://linear.app/eucalyptus/issue/OLL-567 replace with the batch API
// TODO: fix this later  <-- avoid: no ticket
```

Ticket references belong only in TODOs. Elsewhere they go in commit messages and PR descriptions.

## Audit Checklist

1. **Necessity** - Can code be refactored to eliminate comment?
2. **Accuracy** - Does comment match current behavior?
3. **Value** - Does it name a constraint from outside our code, a contract or a directive?
4. **Actionability** - TODOs have ticket references?
