#!/usr/bin/env python3
"""Offline checks for the plugin, its project snapshot and synthetic examples."""
import argparse
import json
import re
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NAMES = {"ios-engineering-kit", "ios-code-review", "ios-verify"}
GENERATED = {".git", ".build", ".swiftpm", "__pycache__", "xcuserdata", "DerivedData"}
SOURCE_ROOTS = {"skills", "scripts", "tests", "examples", "docs", ".agents", ".codex-plugin"}
ROOT_FILES = {"VERSION", "plugin.json", "README.md", "LICENSE", ".gitignore"}
PRIVATE_PATH = re.compile(r"/(?:Users|home)/[^/\s]+/|-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----")
SECRET = re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|AKIA[A-Z0-9]{16})\b")


def scan(name, data, private_terms):
    if b"\x00" in data:
        raise ValueError(f"Unexpected binary; review provenance of {name}")
    content = data.decode("utf-8")
    if PRIVATE_PATH.search(content) or SECRET.search(content):
        raise ValueError(f"Potential private material in {name}")
    if any(term.casefold() in (name + "\n" + content).casefold() for term in private_terms):
        raise ValueError(f"Private name or reference in {name}")


def check_package(root, private_terms):
    version = (root / "VERSION").read_text().strip()
    for name in ROOT_FILES | {"docs/provenance.md", "skills/ios-engineering-kit/core/project.py",
                              "skills/ios-verify/core/results.py", "tests/test_project_lifecycle.py",
                              "tests/test_results.py", "tests/required-tests.json", "examples/ios-fixture/Package.swift",
                              "examples/ios-fixture/Fixture.xcodeproj/project.pbxproj",
                              "examples/ios-fixture/UITests/FixtureUITests.swift",
                              "examples/ios-fixture/checks/test_localization_contract.py",
                              "examples/ios-fixture/Sources/FixtureResources/Resources/en.lproj/Localizable.strings",
                              "examples/ios-fixture/Sources/FixtureResources/Resources/en.lproj/Localizable.stringsdict"}:
        if not (root / name).is_file():
            raise ValueError(f"Missing package file: {name}")
    for source in [root / "plugin.json", root / ".codex-plugin/plugin.json"]:
        manifest = json.loads(source.read_text())
        if manifest.get("name") != "ios-engineering-kit" or manifest.get("version") != version:
            raise ValueError(f"Package identity mismatch in {source.name}")
        if source == root / "plugin.json":
            if manifest.get("$schema") != "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json":
                raise ValueError("Missing portable plugin schema for Codex onboarding")
            settings = manifest.get("extensions", {}).get("com.openai", {})
        else:
            settings = manifest
        if settings.get("onboardingSkill") != "./skills/ios-engineering-kit/SKILL.md":
            raise ValueError("Incorrect setup skill in plugin metadata")
        if manifest.get("license") != "MIT" or not (root / "LICENSE").read_text().startswith("MIT License"):
            raise ValueError("Package license differs from the distribution notice")
    market = json.loads((root / ".agents/plugins/marketplace.json").read_text())
    plugins = market.get("plugins", [])
    if len(plugins) != 1 or plugins[0].get("name") != "ios-engineering-kit":
        raise ValueError("Marketplace must expose the standalone iOS package")
    entries = list((root / "skills").glob("*/SKILL.md"))
    if {p.parent.name for p in entries} != NAMES:
        raise ValueError("Incorrect packaged skills")
    for entry in entries:
        header = entry.read_text().split("---", 2)
        if (len(header) != 3 or header[0].strip()
                or re.findall(r"^name: (.+)$", header[1], re.M) != [entry.parent.name]
                or not re.search(r"^description: \S", header[1], re.M)):
            raise ValueError(f"Invalid skill metadata: {entry.parent.name}")
    for path in root.rglob("*"):
        rel = path.relative_to(root)
        if any(part in GENERATED or part.endswith(".xcresult") for part in rel.parts):
            continue
        if path.is_symlink():
            raise ValueError(f"Symlink in candidate: {rel}")
        if path.is_file():
            if rel.parts[0] not in SOURCE_ROOTS and str(rel) not in ROOT_FILES:
                raise ValueError(f"Review provenance of unclassified file: {rel}")
            scan(str(rel), path.read_bytes(), private_terms)
            if path.suffix == ".md":
                for link in re.findall(r"\]\(([^)\n]+)\)", path.read_text()):
                    target = link.split("#", 1)[0]
                    if target and "://" not in target and not (path.parent / target).is_file():
                        raise ValueError(f"Broken link in {rel}: {target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-terms-file", type=Path,
                        help="Owner-supplied external list of private names or URLs, one per line")
    args = parser.parse_args()
    try:
        terms = [] if args.private_terms_file is None else [
            line.strip() for line in args.private_terms_file.read_text().splitlines() if line.strip()]
        check_package(ROOT, terms)
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    suite = unittest.TestSuite()
    for directory in ("tests", "examples/ios-fixture/checks"):
        suite.addTests(unittest.TestLoader().discover(str(ROOT / directory)))
    expected = json.loads((ROOT / "tests/required-tests.json").read_text())

    class Results(unittest.TextTestResult):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.successes = []

        def addSuccess(self, test):
            self.successes.append(test.id())
            super().addSuccess(test)

    result = unittest.TextTestRunner(verbosity=2, resultclass=Results).run(suite)
    if (not expected or not result.wasSuccessful() or result.skipped or result.expectedFailures
            or len(expected) != len(set(expected)) or sorted(result.successes) != sorted(expected)):
        print("Mandatory test IDs differ or tests did not pass", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
