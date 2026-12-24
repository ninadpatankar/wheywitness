# Changelog

## Unreleased — v0.1.0 candidate

- Initial independently reviewed local prototype and reproducible synthetic examples.
- Original 24 unit tests, executable acceptance evaluator, clear limitations.
- Release staging adds contribution and security guidance. The public source baseline `8c37f27c` passed hosted CI (36 tests, 10 acceptance checks per matrix job); package-registry publication and a release tag remain unverified.

- Rename the private evidence-gate prototype to WheyWitness (distribution, module and CLI); original MIT copyright retained.
- Reject malformed and cyclic suite/fixture paths and excessive JSON comparison nesting with sanitized input errors (exit 2).
- Emit synthetic CI evidence in logs, with no artifact-upload action.
- Suppress the underlying JSON-read exception in ordinary Python traceback display, matching the CLI's data-minimizing behavior.
