"""CLI: 0 PASS, 1 BLOCK, 2 invalid input or report output."""
import argparse
import json
import sys
from pathlib import Path
from evidencegate.engine import InputError, evaluate


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Offline API/MCP release gate")
    parser.add_argument("suite", type=Path, help="JSON suite file")
    parser.add_argument("--report", type=Path, help="Write metadata-only report (new file)")
    args = parser.parse_args(argv)
    try:
        report = evaluate(args.suite.resolve())
        output = json.dumps(report, indent=2, sort_keys=True) + "\n"
        if args.report:
            # Never overwrite inputs or artifacts accidentally.
            with args.report.open("x", encoding="utf-8") as stream:
                stream.write(output)
        else:
            sys.stdout.write(output)
        return 0 if report["decision"] == "PASS" else 1
    except InputError as exc:
        print(f"Input error: {exc}", file=sys.stderr)
    except OSError:
        print("Unable to write report: file may already exist.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
