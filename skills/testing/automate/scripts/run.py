#!/usr/bin/env python3
"""Run Playwright (or read its JSON report) and print one verdict a reader can trust.

Usage:
    python3 run.py [--expect pass|fail] [--cmd "npx playwright test"] -- <playwright args>
    python3 run.py [--expect pass|fail] --report results.json

Prints the command, `ran N: passed P, failed F, flaky K, skipped S`, the failure
count out of N, and for the first failure its location, error and trace path.

--expect pass (default): exit 0 only when tests ran and none failed or went flaky.
--expect fail (the "break it" run): exit 0 only when at least one test failed.
A run where nothing failed but tests were skipped is NOT RED: a skip proves nothing.
Exit 1 when the verdict does not match, 2 when no report can be read.
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

ERROR_LINES = 20


def first_failure(suites: list[dict]) -> dict | None:
    for suite in suites:
        for spec in suite.get("specs", []):
            for test in spec.get("tests", []):
                for result in test.get("results", []):
                    if result.get("status") in ("failed", "timedOut", "interrupted"):
                        return {"spec": spec, "result": result}
        found = first_failure(suite.get("suites", []))
        if found:
            return found
    return None


def describe_failure(found: dict) -> list[str]:
    spec, result = found["spec"], found["result"]
    lines = [f"first failure: {spec.get('file', '?')}:{spec.get('line', '?')} {spec.get('title', '')}"]
    errors = result.get("errors") or [result.get("error") or {}]
    message = (errors[0].get("message") or "").strip()
    lines += ["  " + line for line in message.splitlines()[:ERROR_LINES]]
    for attachment in result.get("attachments", []):
        if attachment.get("name") == "trace" and attachment.get("path"):
            lines.append(f"trace: {attachment['path']}")
    return lines


def verdict(report: dict, expect: str) -> tuple[int, list[str]]:
    stats = report.get("stats", {})
    passed, failed = stats.get("expected", 0), stats.get("unexpected", 0)
    flaky, skipped = stats.get("flaky", 0), stats.get("skipped", 0)
    ran = passed + failed + flaky
    lines = [f"ran {ran}: passed {passed}, failed {failed}, flaky {flaky}, skipped {skipped}"]
    if ran:
        lines.append(f"failures {failed + flaky} of {ran}")
    for error in report.get("errors", []):
        lines.append(f"run error: {(error.get('message') or '').strip().splitlines()[0]}")
    found = first_failure(report.get("suites", []))
    if found:
        lines += describe_failure(found)

    if report.get("errors") and not failed:
        return 1, lines + ["FAIL: the run reported errors before or outside the tests"]
    if expect == "fail":
        if failed:
            return 0, lines + ["RED as expected"]
        if skipped:
            return 1, lines + [f"NOT RED: {skipped} skipped and 0 failed; a skip proves nothing"]
        return 1, lines + ["NOT RED: every test passed; the break did not reach an assertion"]
    if ran == 0:
        return 1, lines + ["FAIL: 0 tests ran"]
    if failed or flaky:
        return 1, lines + ["FAIL"]
    return 0, lines + ["PASS"]


def run_playwright(cmd: str, extra: list[str]) -> tuple[dict | None, str]:
    argv = shlex.split(cmd) + extra + ["--reporter=json"]
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "report.json"
        env = {**os.environ, "PLAYWRIGHT_JSON_OUTPUT_NAME": str(path),
               "PLAYWRIGHT_JSON_OUTPUT_FILE": str(path)}
        result = subprocess.run(argv, capture_output=True, text=True, env=env, check=False)
        text = path.read_text(encoding="utf-8") if path.is_file() else result.stdout
    printable = " ".join(argv)
    try:
        return json.loads(text), printable
    except json.JSONDecodeError:
        tail = (result.stderr or result.stdout).strip().splitlines()[-ERROR_LINES:]
        print(f"command: {printable}")
        print("no JSON report; last output:")
        print("\n".join("  " + line for line in tail))
        return None, printable


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--expect", choices=("pass", "fail"), default="pass")
    parser.add_argument("--report", help="read this Playwright JSON report instead of running")
    parser.add_argument("--cmd", default="npx playwright test",
                        help="the repo's test command (default: npx playwright test)")
    parser.add_argument("args", nargs="*", help="arguments for Playwright, after --")
    args = parser.parse_args(argv)

    if args.report:
        try:
            report = json.loads(Path(args.report).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"cannot read report: {exc}", file=sys.stderr)
            return 2
        print(f"report: {args.report}")
    else:
        report, printable = run_playwright(args.cmd, args.args)
        if report is None:
            return 2
        print(f"command: {printable}")
    code, lines = verdict(report, args.expect)
    print("\n".join(lines))
    return code


if __name__ == "__main__":
    sys.exit(main())
