"""Strict fixture-based checks. Raw response values never enter evidence reports."""
from __future__ import annotations

import json
from decimal import Decimal, InvalidOperation
import re
from pathlib import Path
from typing import Any

ID = re.compile(r"^[a-zA-Z0-9_.-]{1,80}$")
MISSING = object()
OPS = {"exists", "absent", "eq", "type", "lte", "gte", "contains"}
KINDS = {"http", "mcp"}
TYPES = {"null", "boolean", "number", "string", "array", "object"}


class InputError(ValueError):
    """Invalid suite/fixture; distinct from release gate failure."""


def _reject_constant(_):
    raise ValueError("non-finite number")


def _finite_float(token):
    value = Decimal(token)
    if not value.is_finite() or abs(value.adjusted()) > 308:
        raise ValueError("non-finite number")
    return value


def _unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"),
                          parse_constant=_reject_constant, parse_float=_finite_float,
                          object_pairs_hook=_unique_keys)
    except (OSError, UnicodeError, ValueError, RecursionError, InvalidOperation):
        # Suppress display of the underlying exception in both CLI and API errors.
        raise InputError("Cannot read valid JSON input") from None


def _fail(message: str) -> None:
    raise InputError(message)


def pointer(value: Any, path: str) -> Any:
    """Resolve RFC 6901 JSON pointer, or return a distinct missing sentinel."""
    if not isinstance(path, str) or (path and not path.startswith("/")):
        _fail("Invalid JSON pointer")
    if re.search(r"~(?![01])", path):
        _fail("Invalid JSON pointer escape")
    if path == "":
        return value
    for token in path[1:].split("/"):
        key = token.replace("~1", "/").replace("~0", "~")
        if isinstance(value, dict) and key in value:
            value = value[key]
        elif isinstance(value, list) and re.fullmatch(r"0|[1-9][0-9]*", key):
            # Limit integer conversion to avoid pathological user inputs.
            if len(key) > 20:
                return MISSING
            i = int(key)
            if i >= len(value):
                return MISSING
            value = value[i]
        else:
            return MISSING
    return value


def json_type(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float, Decimal)):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return "missing"


def equal(left: Any, right: Any) -> bool:
    # Python bool == 1; strict JSON types must not collapse together.
    if json_type(left) != json_type(right):
        return False
    if isinstance(left, dict):
        return set(left) == set(right) and all(equal(left[k], right[k]) for k in left)
    if isinstance(left, list):
        return len(left) == len(right) and all(equal(a, b) for a, b in zip(left, right))
    return left == right


def _check(spec: dict[str, Any], response: Any) -> bool:
    if not isinstance(spec, dict) or set(spec) - {"path", "op", "value"}:
        _fail("Invalid check structure")
    op = spec.get("op")
    if not isinstance(op, str) or op not in OPS or "path" not in spec:
        _fail("Unsupported or missing check operator")
    has_value = "value" in spec
    if (op in {"exists", "absent"}) == has_value:
        _fail("Check has wrong value arity")
    expected = spec.get("value")
    if op == "type" and (not isinstance(expected, str) or expected not in TYPES):
        _fail("Invalid expected JSON type")
    if op in {"gte", "lte"} and json_type(expected) != "number":
        _fail("Numeric comparison requires a number")
    actual = pointer(response, spec["path"])
    if op == "exists":
        return actual is not MISSING
    if op == "absent":
        return actual is MISSING
    if actual is MISSING:
        return False
    if op == "eq":
        return equal(actual, expected)
    if op == "type":
        return json_type(actual) == expected
    if op in {"lte", "gte"}:
        if json_type(actual) != "number":
            return False
        return actual <= expected if op == "lte" else actual >= expected
    if op == "contains":
        if isinstance(actual, list):
            return any(equal(i, expected) for i in actual)
        if isinstance(actual, str) and isinstance(expected, str):
            return expected in actual
        return False
    raise AssertionError("unreachable")


def _fixture_path(root: Path, path: Any) -> Path:
    if not isinstance(path, str) or not path:
        _fail("Invalid fixture reference")
    if Path(path).is_absolute():
        _fail("Fixture must remain inside suite directory")
    try:
        # Strict resolution also rejects cyclic links on Python versions where
        # non-strict resolution may suppress filesystem errors.
        resolved_root = root.resolve(strict=True)
        candidate = (resolved_root / path).resolve(strict=True)
    except (OSError, ValueError, RuntimeError):
        raise InputError("Cannot resolve fixture path") from None
    if not candidate.is_relative_to(resolved_root):
        _fail("Fixture must remain inside suite directory")
    if candidate.suffix != ".json":
        _fail("Fixture must be a JSON file")
    return candidate


def evaluate(suite_path: Path) -> dict[str, Any]:
    """Return deterministic evidence. Every case and check is evaluated."""
    try:
        return _evaluate(suite_path)
    except RecursionError:
        # Valid JSON can exceed the comparison recursion budget.
        raise InputError("Input nesting exceeds evaluation limit") from None


def _evaluate(suite_path: Path) -> dict[str, Any]:
    try:
        suite_path = suite_path.resolve(strict=True)
    except (OSError, ValueError, RuntimeError):
        raise InputError("Cannot resolve suite path") from None
    suite = read_json(suite_path)
    if not isinstance(suite, dict) or set(suite) != {"version", "minimum_pass_percent", "cases"}:
        _fail("Invalid suite structure")
    if not equal(suite["version"], 1):
        _fail("Unsupported suite version")
    threshold = suite["minimum_pass_percent"]
    if type(threshold) is not int or not 0 <= threshold <= 100:
        _fail("Minimum pass percent must be an integer 0-100")
    cases = suite["cases"]
    if not isinstance(cases, list) or not cases:
        _fail("Suite must have at least one case")
    seen: set[str] = set()
    results: list[dict[str, Any]] = []
    for case in cases:
        if not isinstance(case, dict) or set(case) != {"id", "kind", "required", "fixture", "checks"}:
            _fail("Invalid case structure")
        case_id = case["id"]
        if not isinstance(case_id, str) or not ID.fullmatch(case_id) or case_id in seen:
            _fail("Invalid or duplicate case ID")
        seen.add(case_id)
        kind = case["kind"]
        if not isinstance(kind, str) or kind not in KINDS or type(case["required"]) is not bool:
            _fail("Invalid case kind or required flag")
        checks = case["checks"]
        if not isinstance(checks, list) or not checks:
            _fail("Every case must contain a check")
        response = read_json(_fixture_path(suite_path.parent, case["fixture"]))
        if not isinstance(response, dict):
            _fail("Fixture response must be an object")
        findings = []
        for i, spec in enumerate(checks):
            verdict = _check(spec, response)
            findings.append({"index": i, "op": spec["op"], "passed": verdict})
        results.append({"id": case_id, "kind": kind, "required": case["required"],
                        "passed": all(f["passed"] for f in findings), "checks": findings})
    passed = sum(r["passed"] for r in results)
    required_fail = sum(r["required"] and not r["passed"] for r in results)
    meets_threshold = passed * 100 >= len(results) * threshold
    return {"report_version": 1, "decision": "PASS" if meets_threshold and not required_fail else "BLOCK",
            "summary": {"passed_cases": passed, "total_cases": len(results),
                        "required_failures": required_fail, "minimum_pass_percent": threshold},
            "cases": results, "evidence_mode": "metadata_only"}
