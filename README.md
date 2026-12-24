# WheyWitness

> **Project status:** early, AI-assisted, human-directed open-source prototype. Independent QA and the [hosted Python 3.10/3.12 matrix](https://github.com/ninadpatankar/wheywitness/actions/runs/51668018185) passed the documented narrow, synthetic scope at source revision `8c37f27c` (36 tests; 10 executable acceptance checks). This is historical evidence, not a certificate for every subsequent change. Package-registry distribution, live integration and production deployment remain unverified. See [validation and limitations](docs/LOCAL-VALIDATION.md).

**A release gate you can reproduce, inspect, and run offline.**

A successful demo is not evidence of a safe API release. WheyWitness evaluates explicit tests against recorded, synthetic JSON HTTP and MCP response fixtures, reports each assertion and produces a pass/block outcome suitable for CI. No LLM judge, API key, live network call, or external dependency is required.

## Quick start

Python 3.10+; clone and run from the repository root:

```sh
python -m wheywitness examples/suite.json
python -m wheywitness examples/block.json
python -m unittest discover -s tests -v
```

The first command returns 0 and reports PASS (two required cases, eight assertions). The second returns 1 and reports BLOCK even though its minimum threshold is zero, because a required case failed. Invalid suite and report-file errors return 2. To store evidence, append `--report new-report.json`; an existing file is never overwritten.

## Example suite

```json
{
  "version": 1,
  "minimum_pass_percent": 80,
  "cases": [
    {
      "id": "healthy-contract",
      "kind": "http",
      "required": true,
      "fixture": "fixtures/http.json",
      "checks": [
        {"path": "/status", "op": "eq", "value": 200},
        {"path": "/body/latency_ms", "op": "lte", "value": 100},
        {"path": "/error", "op": "absent"}
      ]
    }
  ]
}
```

The `kind` is a classification, not an adapter: HTTP fixtures may use a status/body envelope and MCP fixtures may contain a captured JSON-RPC response. The tool does **not** establish that a real server, model, transport, or SDK behaves like a fixture.

Paths are RFC 6901 JSON pointers. Supported checks:

| Operator | Value | Behavior |
|---|---|---|
| exists / absent | none | Key present or absent; explicit null counts as present |
| eq | any JSON value | Type-aware recursive equality |
| type | null, boolean, number, string, array, object | JSON type |
| lte / gte | number | Numeric bound |
| contains | JSON value or string | Array membership or string substring |

A case passes only if every assertion passes. The suite passes if every required case passes AND the percentage of passing cases is at least the configured threshold (all cases weighted equally). Invalid inputs fail closed, with status 2.

## Evidence and privacy

```mermaid
flowchart LR
    S[Suite and synthetic fixtures] --> V[Strict validation]
    V --> A[Deterministic checks]
    A --> G{Required + threshold}
    G --> P[PASS 0]
    G --> B[BLOCK 1]
    A --> E[Metadata-only evidence]
```

Output records case IDs, kind, required flag, check index/operator/outcome and gate summary. **No raw values, pointers, expected values, fixture names, headers or response body are emitted.** This is data minimization, not a general-purpose secret scanner: use neutral case IDs and keep any production captures private. Do not commit real tokens, user data, or private fixtures. Fixture paths are confined to the suite directory, including symlink resolution. The CLI and ordinary Python exception display redact underlying JSON-read errors; exception internals and application logging are not a general-purpose privacy boundary.

The same inputs produce identical JSON output. Test both positive and negative fixtures to avoid a false sense of coverage. In CI, use the process exit code to stop your release and preserve the metadata-only report in your own private evidence store as appropriate; this repository logs synthetic evidence in CI.

## Scope and roadmap

- v0.1: offline fixture runner, metadata-only evidence, required-case policy, CI exit status, regression tests.
- Next: JSON schema and semantic diff, capture integration with explicit endpoint allowlists, evidence signing and baseline comparison, first-class transport adapters, and JUnit export.
- Not supported: live endpoint probing, MCP protocol conformance, latency benchmarking, model quality evaluation, or claims of production safety. Fixture latency assertions check recorded values, not measured time.

## Release assessment

Run `python evals/run.py` for machine-readable acceptance evidence. It checks ten criteria against the executable behavior and regression test suite. See [PRD](docs/PRD.md) and [independent QA handoff](docs/QA_HANDOFF.md). Builder self-evaluation does not approve release: independent PM and QA review are separate safeguards.

## Contributing

Open an issue with a synthetic reproducer. Run the test suite before submitting a change. Never include credentials or private customer data. Contributions generated with assistance should be reviewed for correctness and provenance before merging. Licensed under MIT.
