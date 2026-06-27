# Secondary Coding Quota Lane Pattern

This pattern is for teams with access to a second coding-capable model or quota pool. The second model can be useful, but it should not own side effects.

## Contract

Allowed:

- read-only code review
- bug hypotheses
- patch sketches
- test checklist drafts
- risk critique

Forbidden by default:

- direct workspace writes
- shell execution
- git commit/push/reset
- config/auth/credential mutation
- cron/hook/gateway/plugin mutation
- final quality claims

## Flow

```text
1. Owner agent identifies a coding subproblem.
2. Owner sends a read-only advisory request to the secondary coding model.
3. Secondary model returns analysis or a patch sketch.
4. Owner re-reads the target files.
5. Owner applies a minimal patch manually.
6. Owner runs tests and verifies.
7. Owner commits/reports only after real verification.
```

## Why separate quota matters

A secondary quota pool can reduce cost and latency for repeated review loops. The important part is not the provider; it is the ownership boundary. The cheaper/faster lane produces untrusted context. The owner agent executes and verifies.

## Example prompt shape

```text
You are a read-only coding reviewer. Inspect the following issue and code excerpt. Return:
1. likely root cause
2. minimal patch sketch in prose
3. tests to run
4. risks
Do not provide shell commands. Do not claim the patch was applied.
```
