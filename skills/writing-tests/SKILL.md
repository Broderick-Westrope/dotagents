---
name: writing-tests
description: Writes behavior-focused tests using Testing Trophy model with real dependencies. Use when writing tests, choosing test types, or avoiding anti-patterns like testing mocks.
---

# Writing Tests

**Core principle:** Test user-observable behavior with real dependencies. Tests should survive refactoring.

> "The more your tests resemble the way your software is used, the more confidence they can give you." — Kent C. Dodds

**Why this matters:** Tests exist to give you confidence. The Testing Trophy prioritizes integration tests because they test real behavior across real modules — giving maximum confidence per test written. Unit tests in isolation often just test mocks, not your actual system.

## Testing Trophy Model

| Priority | Type        | When                                            |
| -------- | ----------- | ----------------------------------------------- |
| 1st      | Integration | Default - multiple units with real dependencies |
| 2nd      | E2E         | Complete user workflows                         |
| 3rd      | Unit        | Pure functions only (no dependencies)           |

## Mocking Guidelines

**Default: Don't mock. Use real dependencies.**

**Mock only things outside the repo:**

- Other services (gRPC, GraphQL, HTTP APIs you call)
- Vendor and third-party clients (payments, email, shipping)
- Infrastructure: pubsub, clock, randomness, feature flags

**Never mock:**

- The repo's own modules or packages
- The database (use a real test database)
- Business logic

**Before mocking, ask:** "What side effects does this have? Does my test need those?" If unsure, run with real implementation first, then add minimal mocking only where needed.

## Test Type Decision

```
Complete user workflow? → E2E test
Pure function (no side effects)? → Unit test
Everything else → Integration test
```

## Assertion Strategy

| Context | Assert On             | Avoid                       |
| ------- | --------------------- | --------------------------- |
| UI      | Visible text, roles   | CSS classes, internal state |
| API     | Response body, status | Internal DB state           |
| Library | Return values         | Private methods             |

Test through the module's public surface. In Go that means an external test package (`package foo_test`). Needing to reach a private function directly usually means it is a separate module hiding inside this one.

## Anti-Patterns

| Pattern                         | Fix                         |
| ------------------------------- | --------------------------- |
| Testing mock calls              | Test actual outcome         |
| Test-only methods in production | Move to test utilities      |
| `sleep(500)`                    | Poll for the condition      |
| Asserting on internal state     | Assert on observable output |
| Incomplete mocks                | Mirror real API completely  |

## Quality Checklist

- [ ] Happy path covered
- [ ] Error conditions handled
- [ ] Real dependencies used (minimal mocking)
- [ ] Tests survive refactoring
- [ ] Test names describe behavior

## Language-Specific Patterns

- **JavaScript/Typescript/React**: See [references/typescript-react.md](references/typescript-react.md)
- **Python**: See [references/python.md](references/python.md)
- **Go**: See [references/go.md](references/go.md)

## Flaky tests

Name the root cause before fixing. Run the test 10 times alone, then 10 times with the suite, and read the error:

- **Random timing failures** mean a race. Wait for the condition, never a duration: the framework's built-in first (Testing Library `findBy`/`waitFor`, Playwright auto-waiting, `asyncio.wait_for`), else a poll every ~50ms that re-reads state inside the loop and times out naming what it waited for. A fixed delay is right only when the test checks timed behaviour (debounce, ticks): wait for the trigger first, and derive the delay from the known interval in a name that says so (`const settleMs = debounceMs + 1`).
- **The same error every time with the suite** means shared state. Give each test its own: transaction or savepoint rollback for the database, fresh singletons, reset module state and mocks, save and restore env vars, temp directories for files.
- **Port, file-lock or connection errors** mean a resource conflict. Make resources unique per test or worker: listen on port 0 and read the assigned port, one database per parallel worker (pytest-xdist `worker_id`), temp paths.

The fix holds when the test passes 20 runs in a row and the suite passes serially and then in parallel.

---

**Remember:** Behavior over implementation. Real over mocked. Outputs over internals.
