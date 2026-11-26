#!/usr/bin/env python3
"""Manage a project-owned, vendored snapshot of the iOS companion."""

import argparse
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import sys


NAME = "ios-engineering-kit"
PIN = ".ios-engineering-kit"
SKILLS = (NAME, "ios-code-review", "ios-verify")
RELEASE_FILES = {"VERSION", "LICENSE", "plugin.json"}
BEGIN = b"<!-- IOS-ENGINEERING-KIT:BEGIN -->"
END = b"<!-- IOS-ENGINEERING-KIT:END -->"
BLOCK = (
    b"\n" + BEGIN + b"\n"
    b"For iOS work, read .ios-engineering-kit/ENTRY.md and verify the pinned snapshot.\n"
    + END + b"\n"
)
ENTRY = b"""# Pinned iOS Engineering Kit

Read state.json for the version, release identity and snapshot digests. Verify
the snapshot with the companion's project audit before using it. These paths
are relative to this entry.

- Author and setup: runtime/skills/ios-engineering-kit/SKILL.md
- Review: runtime/skills/ios-code-review/SKILL.md
- Verification: runtime/skills/ios-verify/SKILL.md

Apply the project's instructions and permissions. If it uses AEK, resolve AEK's
own pinned entry for general routing and approval. Report any unavailable
required pin. Updating the host plugin does not change this snapshot.
"""
INSTRUCTIONS = ("AGENTS.md", "ENTRY.md", "state.json")
PREPARING, PENDING, FINISHED = ".preparing", ".transaction", ".finished"
WRITES = ("install", "upgrade", "uninstall", "recover")
DIGEST = re.compile(r"[a-f0-9]{64}")
VERSION = re.compile(
    r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
    r"(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
)
MANDATORY = RELEASE_FILES | {f"skills/{skill}/SKILL.md" for skill in SKILLS}
MANDATORY.update({
    f"skills/{NAME}/core/project.py",
    f"skills/{NAME}/references/swift-ios.md",
    f"skills/{NAME}/references/localization.md",
    f"skills/{NAME}/references/project-lifecycle.md",
    "skills/ios-verify/references/evidence.md",
    "skills/ios-verify/core/results.py",
})


class Conflict(ValueError):
    """The requested operation would conflict with the current files."""


def require(condition, message):
    if not condition:
        raise Conflict(message)


def kind(path):
    """Reject links and special files without opening their targets."""
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return None
    if stat.S_ISREG(mode):
        return "file"
    if stat.S_ISDIR(mode):
        return "directory"
    raise Conflict(f"Refusing symlink or special file: {path}")


def checked_directory(path):
    path = Path(os.path.abspath(os.path.expanduser(path)))
    for part in (*reversed(path.parents), path):
        require(kind(part) == "directory", f"Expected a real directory: {part}")
    return path


def read(path):
    shape = kind(path)
    require(shape != "directory", f"Expected a regular file: {path}")
    return path.read_bytes() if shape else None


def digest(data):
    return sha256(data).hexdigest() if data is not None else None


def version_key(value):
    match = VERSION.fullmatch(value)
    require(match is not None, "Invalid semantic release version")
    prerelease = match[4].split(".") if match[4] else []
    identifiers = []
    for item in prerelease:
        if item.isdecimal():
            require(item == "0" or not item.startswith("0"), "Invalid numeric prerelease identifier")
            identifiers.append((0, int(item)))
        else:
            identifiers.append((1, item))
    return tuple(int(match[i]) for i in (1, 2, 3)), not prerelease, tuple(identifiers)


def serialized(data):
    return (json.dumps(data, indent=2, sort_keys=True) + "\n").encode()


def read_object(path):
    data = read(path)
    require(data is not None, f"Missing {path.name}")
    value = json.loads(data)
    require(isinstance(value, dict), f"Expected a JSON object in {path.name}")
    return value


def tree(root):
    """Return files and directories, including empty directories."""
    require(kind(root) == "directory", f"Expected a directory: {root}")
    files, directories = {}, set()
    for item in sorted(root.iterdir()):
        if kind(item) == "directory":
            subtree, children = tree(item)
            files.update({f"{item.name}/{name}": data for name, data in subtree.items()})
            directories.add(item.name)
            directories.update(f"{item.name}/{name}" for name in children)
        else:
            files[item.name] = item.read_bytes()
    return files, directories


def expected_dirs(names):
    return {parent.as_posix() for name in names for parent in PurePosixPath(name).parents
            if parent != PurePosixPath(".")}


def valid_path(value):
    path = PurePosixPath(value)
    return value in RELEASE_FILES or (
        path.as_posix() == value and len(path.parts) >= 3 and path.parts[0] == "skills"
        and path.parts[1] in SKILLS
        and all(not part.startswith(".") and part != "__pycache__" for part in path.parts)
    )


def check_release_identity(files, version):
    version_key(version)
    if "VERSION" in files:
        require(files["VERSION"].decode().strip() == version,
                "Snapshot VERSION does not match the receipt")
    if "plugin.json" in files:
        manifest = json.loads(files["plugin.json"])
        require(isinstance(manifest, dict) and manifest.get("name") == NAME and manifest.get("version") == version,
                "Release manifest name or version does not match")


def read_release(path):
    source = checked_directory(path)
    files = {name: read(source / name) for name in RELEASE_FILES}
    require(all(data is not None for data in files.values()), "Release requires VERSION, LICENSE and plugin.json")
    version = files["VERSION"].decode().strip()
    check_release_identity(files, version)
    require(kind(source / "skills") == "directory", "Missing release skills")
    for skill in SKILLS:
        subtree, directories = tree(source / "skills" / skill)
        require(directories == expected_dirs(subtree), f"Unexpected empty directories in {skill}")
        files.update({f"skills/{skill}/{name}": data for name, data in subtree.items()})
    missing = sorted(MANDATORY - files.keys())
    require(not missing, "Missing required release resources: " + ", ".join(missing))
    require(all(map(valid_path, files)), "Local or invalid files in the release skills")
    return version, files


def receipt(version, files, agents_created):
    return {
        "schema": 1,
        "version": version,
        "strategy": "vendored",
        "source": {"name": NAME, "version": version, "manifest_sha256": digest(files["plugin.json"])},
        "files": {name: digest(data) for name, data in files.items()},
        "agents_created": agents_created,
    }


def read_state(path):
    state = read_object(path)
    version, files = state.get("version"), state.get("files")
    require(
        type(state.get("schema")) is int and state["schema"] == 1 and state.get("strategy") == "vendored"
        and isinstance(version, str)
        and type(state.get("agents_created")) is bool and isinstance(files, dict),
        "Invalid iOS project pin",
    )
    version_key(version)
    require(MANDATORY <= files.keys() and all(
        valid_path(name) and isinstance(value, str) and DIGEST.fullmatch(value)
        for name, value in files.items()
    ), "Invalid snapshot file map")
    require(state.get("source") == {"name": NAME, "version": version, "manifest_sha256": files["plugin.json"]},
            "Invalid snapshot source identity")
    return state


def check_runtime(path, state, *, allow_missing=False):
    if kind(path) is None:
        require(allow_missing, "Pinned runtime is unavailable; recover from the exact release")
        return False
    files, directories = tree(path)
    expected = state["files"]
    require(directories <= expected_dirs(expected), "Pinned runtime contains untracked directories")
    require(all(expected.get(name) == digest(data) for name, data in files.items()),
            "Pinned runtime contains changed or untracked files")
    check_release_identity(files, state["version"])
    complete = files.keys() == expected.keys()
    require(allow_missing or complete, "Pinned runtime files are missing; recover from the exact release")
    return complete


def inspect_installation(pin, agents, *, allow_missing=False):
    names = {path.name for path in pin.iterdir()} if kind(pin) == "directory" else set()
    material = names - {FINISHED}
    require(material <= {"ENTRY.md", "state.json", "runtime"}, "Project pin contains untracked artifacts")
    data = agents or b""
    begins, ends = data.count(BEGIN), data.count(END)
    if not material:
        require(begins == ends == 0, "Found an iOS managed marker without a matching project pin")
        return None, False
    state = read_state(pin / "state.json")
    require(begins == ends == data.count(BLOCK) == 1,
            "iOS managed block in AGENTS.md was changed or is ambiguous")
    entry = read(pin / "ENTRY.md")
    require(entry == ENTRY or (allow_missing and entry is None), "Project pin entry changed or missing")
    return state, check_runtime(pin / "runtime", state, allow_missing=allow_missing) and entry is not None


def write(path, data):
    with path.open("wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def stage(pin, op, before, after, old_runtime, files):
    pin.mkdir(exist_ok=True)
    pending = pin / PREPARING
    pending.mkdir(mode=0o700)
    write(pending / "intent.json", serialized({
        "operation": op,
        "before": {name: digest(data) for name, data in before.items()},
        "after": {name: digest(data) for name, data in after.items()},
        "prior_runtime": old_runtime,
        "next_runtime": {name: digest(data) for name, data in files.items()},
    }))
    for name, data in after.items():
        if data is not None:
            write(pending / ("next-" + name), data)
    for name, data in files.items():
        path = pending / "next-runtime" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        write(path, data)
    os.replace(pending, pin / PENDING)


def read_transaction(path):
    files, directories = tree(path)
    if not files and not directories:
        require(path.name != PENDING, "Missing interrupted transaction intent")
        return None
    journal = read_object(path / "intent.json")
    require(journal.get("operation") in WRITES, "Invalid transaction operation")
    expected = {"intent.json": {digest(files["intent.json"])}}
    for side in ("before", "after"):
        checksums = journal.get(side)
        require(isinstance(checksums, dict) and checksums.keys() == set(INSTRUCTIONS) and all(
            value is None or isinstance(value, str) and DIGEST.fullmatch(value)
            for value in checksums.values()
        ), "Invalid transaction instructions")
    for name, checksum in journal["after"].items():
        if checksum is not None:
            expected["next-" + name] = {checksum}
    for key, folder in (("prior_runtime", "prior-runtime"), ("next_runtime", "next-runtime")):
        inventory = journal.get(key)
        require(isinstance(inventory, dict) and all(
            valid_path(name) and isinstance(checksum, str) and DIGEST.fullmatch(checksum)
            for name, checksum in inventory.items()
        ), "Invalid transaction runtime inventory")
        if key != "prior_runtime" or path.name != PREPARING:
            expected.update({f"{folder}/{name}": {checksum} for name, checksum in inventory.items()})
    if path.name != PREPARING:
        expected["replacing"] = set(journal["after"].values()) - {None}
    require(directories <= expected_dirs(expected) and all(
        digest(data) in expected.get(name, ()) for name, data in files.items()
    ), f"Unrecognized or changed material in {path.name}; reconcile it before retrying")
    return journal


def clear_transaction(path):
    # Retain the inventory until last so interrupted cleanup can be retried.
    read_transaction(path)
    intent = path / "intent.json"
    for item in path.iterdir():
        if item == intent:
            continue
        if kind(item) == "directory":
            shutil.rmtree(item)
        else:
            item.unlink()
    intent.unlink(missing_ok=True)
    path.rmdir()


def finish(project, pin, op, source):
    pending = pin / PENDING
    require(kind(pending) == "directory", "Invalid interrupted transaction directory")
    require({path.name for path in pin.iterdir()} <= {"ENTRY.md", "state.json", "runtime", PENDING},
            "Project pin contains untracked artifacts beside the interrupted operation")
    journal = read_transaction(pending)
    require(journal.get("operation") == op,
            f"Interrupted {journal.get('operation')}; repeat that operation before starting another")
    before, after = journal["before"], journal["after"]
    paths = {name: (project if name == "AGENTS.md" else pin) / name for name in INSTRUCTIONS}
    state = read_state(pending / "next-state.json") if op != "uninstall" else None
    if state is not None and source is not None:
        version, files = read_release(source)
        require(state == receipt(version, files, state["agents_created"]),
                "Interrupted operation was prepared with a different source")

    # Compare every target before attempting any remaining writes. A later edit
    # to AGENTS.md, including a different installer's work, requires reconciliation.
    targets = {}
    for name, path in paths.items():
        old = read(path)
        require(digest(old) in (before[name], after[name]),
                f"{name} changed after the interrupted operation; reconcile it before retrying")
        new = read(pending / ("next-" + name))
        require(digest(new) == after[name], f"Prepared payload changed for {name}")
        targets[name] = (old, new)

    current, next_runtime, backup = pin / "runtime", pending / "next-runtime", pending / "prior-runtime"
    if kind(next_runtime) is not None:
        require(state is not None, "Unexpected runtime in an interrupted uninstall")
        check_runtime(next_runtime, state)
    if kind(current) is not None and (op == "uninstall" or kind(next_runtime) is not None):
        require(kind(backup) is None, "Unexpected runtime beside the interrupted operation")
        check_runtime(current, read_state(pin / "state.json"), allow_missing=op == "recover")
        os.replace(current, backup)
    if state is not None:
        if kind(next_runtime) is not None:
            os.replace(next_runtime, current)
        check_runtime(current, state)

    for name, path in paths.items():
        old, new = targets[name]
        if old == new:
            continue
        require(read(path) == old, f"{name} changed while applying the project operation")
        if new is None:
            path.unlink()
            continue
        temporary = pending / "replacing"
        read(temporary)  # Reject links before writes, including after a retry.
        write(temporary, new)
        if old is not None:
            temporary.chmod(stat.S_IMODE(path.stat().st_mode))
        os.replace(temporary, path)

    os.replace(pending, pin / FINISHED)
    clear_transaction(pin / FINISHED)
    if op == "uninstall":
        pin.rmdir()
    return state


def operate(project, op, source):
    pin = project / PIN
    agents = read(project / "AGENTS.md")
    require(kind(pin) in (None, "directory"), "Expected a directory for the iOS project pin")
    if kind(pin / PENDING) is not None:
        require(op != "audit", "Interrupted project operation; repeat the original operation")
        return finish(project, pin, op, source)
    preparing = kind(pin / PREPARING)
    completed = kind(pin / FINISHED)
    require(not (preparing and completed), "Multiple transaction phases; reconcile them before retrying")
    if preparing is not None:
        require(op != "audit", "Interrupted project preparation; repeat the original operation")
        # Publication of the transaction did not occur. The live pin and
        # instructions are still untouched, so preparation can start again.
        clear_transaction(pin / PREPARING)

    state, complete = inspect_installation(pin, agents, allow_missing=op == "recover")
    if op == "audit":
        if completed is not None:
            read_transaction(pin / FINISHED)
        require(state is not None, "iOS companion is not installed in this project")
        return state
    if completed is not None:
        clear_transaction(pin / FINISHED)

    if op == "uninstall":
        if state is None:
            if kind(pin) == "directory":
                pin.rmdir()
            return None
        remaining = agents.replace(BLOCK, b"", 1)
        target_agents = None if state["agents_created"] and remaining == b"" else remaining
        target_state, files = None, {}
    else:
        release = source if source is not None else Path(__file__).resolve().parents[3]
        version, files = read_release(release)
        target_state = receipt(version, files, agents is None if state is None else state["agents_created"])
        if op == "install":
            require(state is None or state == target_state, "A different iOS release is pinned; use upgrade")
            if state is not None:
                return state
        else:
            require(state is not None, f"No existing iOS project pin to {op}")
            if op == "recover":
                require(state == target_state, "Recovery source does not match the exact project pin")
            else:
                require(state == target_state or state["version"] != version,
                        "Release bytes changed without a version change")
                require(state == target_state or version_key(version) > version_key(state["version"]),
                        "Upgrade requires a higher semantic release version")
            if complete and state == target_state:
                return state
        target_agents = ((agents or b"") + BLOCK) if state is None else agents

    before = {"AGENTS.md": agents, "ENTRY.md": read(pin / "ENTRY.md"), "state.json": read(pin / "state.json")}
    after = {"AGENTS.md": target_agents, "ENTRY.md": ENTRY if target_state else None,
             "state.json": serialized(target_state) if target_state else None}
    stage(pin, op, before, after, state["files"] if state else {}, files)
    return finish(project, pin, op, None)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("audit", *WRITES))
    parser.add_argument("project", metavar="PROJECT")
    parser.add_argument("--source", metavar="RELEASE_ROOT")
    args = parser.parse_args(argv)
    if args.source is not None and args.operation in ("audit", "uninstall"):
        parser.error("--source is used only with install, upgrade and recover")
    try:
        project = checked_directory(args.project)
        # A directory descriptor avoids writing a lock file during audit.
        descriptor = os.open(project, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            fcntl.flock(descriptor, fcntl.LOCK_SH if args.operation == "audit" else fcntl.LOCK_EX)
            state = operate(project, args.operation, args.source)
        finally:
            os.close(descriptor)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"iOS project pin: {error}", file=sys.stderr)
        return 1
    print(f"iOS project pin: {state['version']} ({state['strategy']})" if state else "iOS project pin: absent")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
