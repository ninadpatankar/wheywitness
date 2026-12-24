# Independent release review handoff

**Historical handoff and reusable review procedure:** the original builder review was superseded by the verified release baseline in [validation and limitations](LOCAL-VALIDATION.md). Every new change still requires its own PM/QA review. No production safety or live MCP claim.

## Reviewer steps

From a clean checkout, Python 3.10+:

```sh
python -m unittest discover -s tests -v
python evals/run.py > /tmp/wheywitness-eval.json
python -m wheywitness examples/suite.json
python -m wheywitness examples/block.json
```

The final command intentionally returns 1. Check all AC IDs in `docs/PRD.md` and evaluator output. Verify wheel creation with `python -m pip wheel --no-deps --no-build-isolation .` in an environment with current setuptools, then install the wheel into a fresh venv and run `wheywitness examples/suite.json`.

## Challenge, do not merely repeat builder checks

- Try bool-versus-number comparisons, explicit null, JSON-pointer array and escape edges.
- Try duplicate object keys and numeric infinity; verify fail closed without quoting private data.
- Try absolute fixtures, directory traversal, symlink escapes, and invalid assertions after passing assertions.
- Try all-optional suites at 0%, rounding boundaries at 33%/34%, empty cases, duplicate IDs; verify documented behavior.
- Check metadata evidence output against captures containing synthetic credentials in both values and unusual keys.
- Inspect code and tracked files for actual secrets, provenance, employer-specific examples or claims and unintended network access.
- Confirm platform limits: offline fixture checks only and no substitute for actual integration testing.

## Independent decision template

Record reviewer identity, UTC test date, exact commit, platform/Python, commands and test counts, each AC pass/fail/not-run, defects with severity and reproduction, PM approval status and QA approval status. Any unverified or failed critical criterion blocks public release. Never self-approve on behalf of an independent reviewer.
