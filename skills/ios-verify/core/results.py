"""Verify mandatory cases in saved xUnit and xcresult test exports."""

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys
from xml.etree import ElementTree


def xunit_cases(data):
    if b"<!DOCTYPE" in data.upper():
        raise ValueError("DOCTYPE is unsupported in xUnit")
    root = ElementTree.fromstring(data)
    if root.tag not in {"testsuite", "testsuites"}:
        raise ValueError("expected an xUnit test suite")
    for case in root.iter("testcase"):
        unexpected = next((item.tag for item in case if item.tag not in {"system-out", "system-err", "properties"}), None)
        status = case.get("status", "run")
        outcome = "Passed" if status.lower() in {"run", "passed", "success"} else status
        if unexpected is not None:
            outcome = unexpected if unexpected in {"failure", "error", "skipped"} else "unsupported " + unexpected
        yield case.attrib["classname"] + "/" + case.attrib["name"], outcome


def simulator_cases(nodes):
    for node in nodes:
        if node.get("nodeType") == "Test Case":
            yield node["nodeIdentifier"], node["result"]
        elif "children" in node:
            yield from simulator_cases(node["children"])


FORMATS = {
    "xunit": xunit_cases,
    "xcresult-tests": lambda data: simulator_cases(json.loads(data)["testNodes"]),
}


def validate(expected, run, directory):
    for key in ("revision", "diff"):
        if not isinstance(expected[key], str) or not expected[key] or expected[key] != run[key]:
            raise ValueError(f"{key} does not match")

    required = set()
    for entry in expected["required"]:
        key = entry["format"], entry["id"]
        if key[0] not in FORMATS or not isinstance(key[1], str) or not key[1] or key in required:
            raise ValueError("invalid or duplicate mandatory case in expectations")
        required.add(key)
    if not required:
        raise ValueError("no mandatory cases")

    results = defaultdict(list)
    files = set()
    for source in run["artifacts"]:
        relative_path = Path(source["path"])
        path = (directory / relative_path).resolve()
        if relative_path.is_absolute() or not path.is_relative_to(directory) or path in files:
            raise ValueError("invalid or duplicate artifact path")
        files.add(path)
        content = path.read_bytes()
        if hashlib.sha256(content).hexdigest() != source["sha256"]:
            raise ValueError(f"{relative_path}: digest does not match")
        source_format = source["format"]
        cases = list(FORMATS[source_format](content))
        if not cases:
            raise ValueError(f"{relative_path} contains zero cases")
        for case_id, outcome in cases:
            results[source_format, case_id].append(outcome)

    for key in sorted(required):
        outcomes = results[key]
        label = f"{key[0]} {key[1]}"
        if not outcomes:
            raise ValueError(f"missing mandatory case: {label}")
        if len(outcomes) != 1:
            raise ValueError(f"duplicate mandatory case: {label}")
        if outcomes[0] != "Passed":
            raise ValueError(f"{label} did not pass ({outcomes[0]})")
    return len(required)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("expected", type=Path)
    cli.add_argument("run", type=Path)
    args = cli.parse_args()
    try:
        count = validate(
            json.loads(args.expected.read_bytes()),
            json.loads(args.run.read_bytes()),
            args.run.resolve().parent,
        )
    except (ValueError, TypeError, AttributeError, KeyError, OSError, ElementTree.ParseError) as error:
        print(f"Evidence incomplete: {error}", file=sys.stderr)
        return 1
    print(f"{count} mandatory cases passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
