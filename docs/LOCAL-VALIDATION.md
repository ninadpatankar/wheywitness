# Validation and limitations

## Verified release baseline

The source revision `8c37f27c3646b4aee4051eddfe2a0ce8a3e86ff3` passed independent local QA and [hosted main CI](https://github.com/ninadpatankar/wheywitness/actions/runs/51668018185) on Python 3.10.22 and 3.12.16. Each matrix job passed 36 unit tests and 10 executable acceptance checks. Both wheel builds in each environment produced the same SHA-256:

```
0d7e54cb8a556ff71da5b69eb915788241760fa2833c8a619bd8b2f493a6f6e5
```

The installed CLI passed synthetic PASS and BLOCK checks outside the checkout. Path and comparison-depth regressions exercised malformed and cyclic paths, directory and symlink escapes, and excessive nesting. This is verified evidence for that revision only.

## Reproduce on your checkout

```sh
python -m unittest discover -s tests -v
python evals/run.py
python -m wheywitness examples/suite.json
python -m wheywitness examples/block.json
```

The final command intentionally exits 1. See the current workflow for hash-pinned build-tool installation, repeat wheel builds and clean local installation checks. The release baseline's 36 tests are a historical count.

The original builder report and QA handoff are historical records, not current release certificates. All checked-in examples and observed CI reports are synthetic. Package-registry publication, live service integration, production deployment, and complete dependency/action licensing adjudication remain outside this evidence. Same-environment identical wheel hashes do not establish global reproducibility or signed provenance.
