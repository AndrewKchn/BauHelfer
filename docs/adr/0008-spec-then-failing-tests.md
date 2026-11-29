# ADR-0008: Spec → failing tests → code

**Status:** Accepted (trial in #10, 2026-10-06; kept since)

## Context
Claude writes most of the code; I review it and must be able to defend it. When code comes
first, decisions hide inside it and are hard to find, to question or to explain later.

## Decision
A complex ticket starts with a spec in `docs/specs/`: requirements, acceptance criteria and
numbered decisions, each with who decided and "Revisit when …". Then the failing tests are
committed on their own ("Add failing tests for …"), then the code that makes them pass. Every
new test is mutation-checked: break the code it guards, see it fail. A decision is never
rewritten; a later one points back ("Changed by #N").

## Consequences
- Every decision can be traced: spec → test → commit → AI_LOG entry.
- More time per ticket; small tickets skip the spec.
- The specs grew to about 400 decisions, so these ADRs summarise the big ones.

## Applied in
- [onboarding.md](../specs/onboarding.md): the first spec (#10)
- [CLAUDE.md](../../CLAUDE.md) → "Testing levels" and "Ticket workflow"
- [TESTING.md](../TESTING.md) → "Techniques we use": breaking the code on purpose
