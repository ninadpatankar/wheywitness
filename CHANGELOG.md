# Changelog

## Unreleased — v0.1.0 candidate

- Initial independently reviewed local prototype and reproducible synthetic examples.
- 24 unit tests, executable acceptance evaluator, clear limitations.
- Release staging adds contribution and security guidance. Private hosted CI verified the scoped synthetic build and tests; public distribution and a published release tag remain pending.

- Rename the private evidence-gate prototype to WheyWitness (distribution, module and CLI); original MIT copyright retained.
- Reject malformed and cyclic suite/fixture paths and excessive JSON comparison nesting with sanitized input errors (exit 2).
- Emit synthetic CI evidence in logs, with no artifact-upload action.
