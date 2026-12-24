# EvidenceGate v0.1 — product requirements

**Problem:** API and tool-server release owners need a reproducible, reviewable release decision rather than a successful demo or opaque AI judgment. Test results should not leak captured credentials or personal data.

**Audience:** developer-platform owners, API maintainers, MCP tool developers and CI engineers.

**User journey:** author a versioned JSON case suite, capture or hand-author sanitized fixture responses, declare assertions and critical cases, run the CLI, inspect pass/fail evidence, stop CI on a block, and reproduce the decision offline.

## Scope & acceptance criteria

| ID | Requirement / release criterion | Measurable evidence |
|---|---|---|
| AC01 | Positive HTTP and MCP fixtures are evaluated successfully | Two cases, eight passing assertions, CLI exit 0 |
| AC02 | A required failure blocks release irrespective of pass threshold | Negative required fixture returns BLOCK / exit 1 even when threshold is 0 |
| AC03 | Threshold gates optional failures | 50% passes at 50; same data blocks at 51 |
| AC04 | Invalid inputs fail closed | Bad path, nonexistent input, malformed/duplicate JSON, invalid types or operator: exit 2 or InputError; no report claiming PASS |
| AC05 | Metadata-only evidence excludes raw response values and expected values | Synthetic token and expected tool name absent from result |
| AC06 | Fixture paths remain beneath suite directory | Traversal and symlink escape tests reject |
| AC07 | Deterministic evidence | Byte-equivalent CLI JSON across two identical executions |
| AC08 | Report creation is non-destructive | Existing artifact cannot be overwritten; content unchanged |
| AC09 | Unit and integration regression suite passes | Every test passes, at least 23 collected |
| AC10 | Dependency-free offline execution | Source entry point works offline; local wheel build/clean install is a separate release verification |

## Non-goals

No live network transport, no MCP protocol conformity claim, no secret-detection guarantee, no latency measurement, no model quality claims and no production safety certification. An example recorded latency check is not a timing benchmark.

## Success measures

* **Functional:** all 10 required criteria pass in the environment under review.
* **Security:** default report contains no raw response bodies, headers, expected values or paths; no fixture escape.
* **Usability:** a clean Python environment can run the source CLI with no external package or key; a package install is separately verifiable.
* **Adoption target:** gather real usage feedback after public release. No fabricated user counts, GitHub stars, or adoption claims.

## Release controls

1. Builder runs the program's evals and records the machine-readable artifact.
2. Product manager checks that the offline scope solves a coherent real workflow, differentiators are accurate, and acceptance criteria are coherent; challenge unnecessary complexity and unsupported claims.
3. An independent QA reviewer runs the same commands plus adversarial negative tests from a clean checkout, records results and remaining limitations, and rejects if critical cases fail.
4. Only after PM and independent QA pass, check authorization/ownership and publish. Repository creation, hosted CI execution and public package publication are distinct events.

A builder PASS is **not** a release approval.
