# Local validation

Source revision independently reviewed: `d3cee7ca0d291e4c065e41609479ef7d8ec57dfc`. The earlier release staging tree preserved its implementation and test files; the current candidate adds a bounded input-path safety repair and removes the artifact-upload action. All examples are synthetic.

- Python 3.12.16: 24/24 unit tests passed in a clean archived checkout.
- Executable acceptance evaluator exited 0. 10/10 independently verified checks.
- Independent QA and product review accepted **only the documented local prototype scope**.
- Packaging smoke was independently exercised using locally available build dependencies. The pre-rename historical hosted CI passed the synthetic prototype checks on Python 3.10 and 3.12 at private commit `3c7c6c3b199fc270d7a450583fe85eb5544d068a` (run 51660512720; both matrix jobs succeeded). The historical provenance checks brought the suite to 28 tests, with 10 acceptance checks; package registries and production deployment remain unverified.

Reproduce:

```sh
python -m pip install .
python -m unittest discover -s tests -v
python evals/run.py
wheywitness --help
```

The original builder evidence and QA handoff in this repository are historical. A pre-review pending status there is not evidence of a current failure. No production or real-world service assurance is claimed.

This records historical scope only. Public naming and full license review are separate release gates.

The rename candidate needs its own independent review and private hosted CI. Historical evidence is not a current release certificate.

Current repair candidate adds eight CLI regressions, including embedded NUL, a cyclic fixture link, a cyclic suite link, relative and symlink escapes, absolute references, compatibility with a valid suite symlink, and excessive JSON comparison nesting. Each invalid-input check verifies status 2, no stdout, no traceback and no synthetic private-path marker. Current candidate hosted matrix and independent release approval remain pending.
