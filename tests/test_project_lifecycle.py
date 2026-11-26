"""Offline checks for the independent, vendored iOS project pin."""

from contextlib import redirect_stderr
import importlib.util
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "skills/ios-engineering-kit/core/project.py"
PIN_NAME = ".ios-engineering-kit"
SKILL = "skills/ios-engineering-kit/SKILL.md"
RESOURCES = (
    "skills/ios-engineering-kit/references/swift-ios.md",
    "skills/ios-engineering-kit/references/localization.md",
    "skills/ios-engineering-kit/references/project-lifecycle.md",
    "skills/ios-verify/references/evidence.md",
    "skills/ios-verify/core/results.py",
)
AEK_BLOCK = b"\n<!-- AEK:BEGIN -->\nUse .aek/ENTRY.md.\n<!-- AEK:END -->\n"
USER_AGENTS = "# Existing\r\nPreserve café exactly.".encode()


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name).resolve()
        self.project = self.root / "project"
        self.project.mkdir()
        self.pin = self.project / PIN_NAME
        self.agents = self.project / "AGENTS.md"
        self.old = self.make_release("old", "0.1.0-rc.1")
        self.new = self.make_release("new", "0.1.0-rc.2")

    def make_release(self, directory, version):
        source = self.root / directory
        source.mkdir()
        (source / "VERSION").write_text(version + "\n")
        (source / "LICENSE").write_text("Synthetic license fixture\n")
        (source / "plugin.json").write_text(json.dumps({
            "name": "ios-engineering-kit", "version": version,
        }))
        for skill in ("ios-engineering-kit", "ios-code-review", "ios-verify"):
            path = source / "skills" / skill
            path.mkdir(parents=True)
            (path / "SKILL.md").write_text(f"{skill} {version}\n")
        for resource in RESOURCES:
            path = source / resource
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("Synthetic skill resource fixture\n")
        core = source / "skills/ios-engineering-kit/core"
        core.mkdir()
        if SCRIPT.exists():
            shutil.copyfile(SCRIPT, core / "project.py")
        return source

    def cli(self, op, source=None, *, success=True):
        args = [sys.executable, "-B", str(SCRIPT), op, str(self.project)]
        if source is not None:
            args.extend(["--source", str(source)])
        result = subprocess.run(args, capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def snapshot(self, path):
        return {p.relative_to(path).as_posix(): p.read_bytes()
                for p in path.rglob("*") if p.is_file()}

    def aek_install(self):
        aek = self.project / ".aek"
        aek.mkdir()
        (aek / "state.json").write_text('{"aek": "own pin"}\n')
        (aek / "ENTRY.md").write_text("Independent entry\n")
        self.agents.write_bytes(self.agents.read_bytes() + AEK_BLOCK)
        return self.snapshot(aek)

    def test_install_is_offline_idempotent_and_vendored(self):
        self.agents.write_bytes(USER_AGENTS)
        self.cli("install", self.old)
        state = json.loads((self.pin / "state.json").read_text())
        self.assertEqual(state["version"], "0.1.0-rc.1")
        self.assertEqual(state["strategy"], "vendored")
        self.assertNotIn(str(self.root), json.dumps(state))
        self.assertTrue(self.agents.read_bytes().startswith(USER_AGENTS))
        before = self.snapshot(self.project)
        files = {p: p.stat().st_mtime_ns for p in self.project.rglob("*") if p.is_file()}
        self.cli("install", self.old)
        self.assertEqual(self.snapshot(self.project), before)
        self.assertEqual({p: p.stat().st_mtime_ns for p in files}, files)
        shutil.rmtree(self.old)
        self.cli("audit")
        self.assertTrue((self.pin / "runtime" / SKILL).is_file())
        self.cli("uninstall")
        self.assertEqual(self.agents.read_bytes(), USER_AGENTS)
        self.assertFalse(self.pin.exists())
        self.cli("uninstall")

    def test_both_orders_leave_aek_bytes_and_other_project_text_intact(self):
        self.agents.write_bytes(USER_AGENTS)
        for first in ("iOS", "AEK"):
            with self.subTest(first=first):
                if first == "iOS":
                    self.cli("install", self.old)
                    aek = self.aek_install()
                else:
                    aek = self.aek_install()
                    self.cli("install", self.old)
                self.cli("upgrade", self.new)
                self.assertEqual((self.pin / "runtime" / SKILL).read_text(),
                                 "ios-engineering-kit 0.1.0-rc.2\n")
                self.assertEqual(self.snapshot(self.project / ".aek"), aek)
                self.cli("uninstall")
                self.assertEqual(self.agents.read_bytes(), USER_AGENTS + AEK_BLOCK)
                self.assertEqual(self.snapshot(self.project / ".aek"), aek)
                shutil.rmtree(self.project / ".aek")
                self.agents.write_bytes(USER_AGENTS)

    def test_loss_of_runtime_recovers_only_from_exact_source(self):
        self.cli("install", self.old)
        original = self.snapshot(self.pin)
        shutil.rmtree(self.pin / "runtime")
        self.cli("audit", success=False)
        self.cli("recover", self.new, success=False)
        replacement = self.old / SKILL
        replacement.write_text("Untrusted bytes")
        before = self.snapshot(self.project)
        self.cli("recover", self.old, success=False)
        self.assertEqual(self.snapshot(self.project), before)
        replacement.write_bytes(original[f"runtime/{SKILL}"])
        self.cli("recover", self.old)
        self.assertEqual(self.snapshot(self.pin), original)
        self.cli("uninstall")
        self.assertFalse(self.agents.exists())

    def test_changed_pin_and_ambiguous_block_conflict_before_mutation(self):
        self.cli("install", self.old)
        published = self.agents.read_bytes()
        for conflict in ("block", "runtime", "unknown file"):
            with self.subTest(conflict=conflict):
                if conflict == "block":
                    path = self.agents
                    path.write_bytes(published + published)
                    undo = lambda: path.write_bytes(published)
                elif conflict == "runtime":
                    path = self.pin / "runtime" / SKILL
                    original = path.read_bytes()
                    path.write_bytes(b"changed")
                    undo = lambda: path.write_bytes(original)
                else:
                    path = self.pin / "local-notes"
                    path.write_bytes(b"user-owned")
                    undo = path.unlink
                before = self.snapshot(self.project)
                self.cli("upgrade", self.new, success=False)
                self.cli("uninstall", success=False)
                self.assertEqual(self.snapshot(self.project), before)
                undo()

    def test_symlink_preflight_leaves_target_and_outside_untouched(self):
        outside = self.root / "outside"
        outside.mkdir()
        guard = outside / "guard"
        guard.write_text("untouched")
        for target in (self.agents, self.pin, self.old / SKILL):
            with self.subTest(target=target):
                original = target.read_bytes() if target.is_file() else None
                if original is not None:
                    target.unlink()
                target.symlink_to(guard)
                self.cli("install", self.old, success=False)
                self.assertTrue(target.is_symlink())
                self.assertEqual(guard.read_text(), "untouched")
                target.unlink()
                if original is not None:
                    target.write_bytes(original)
        self.cli("install", self.old)
        runtime_file = self.pin / "runtime" / SKILL
        runtime_file.unlink()
        runtime_file.symlink_to(guard)
        self.cli("recover", self.old, success=False)
        self.cli("uninstall", success=False)
        self.assertEqual(guard.read_text(), "untouched")

    def load_installer(self):
        spec = importlib.util.spec_from_file_location("ios_project", SCRIPT)
        installer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(installer)
        return installer

    def test_interruption_resumes_same_operation_without_stale_agents_overwrite(self):
        self.agents.write_bytes(USER_AGENTS)
        installer = self.load_installer()
        replace = installer.os.replace

        def fail_replacing_agents(source, destination):
            if Path(destination) == self.agents:
                raise InterruptedError("simulated interruption before AGENTS replacement")
            return replace(source, destination)

        with redirect_stderr(io.StringIO()), patch.object(installer.os, "replace", side_effect=fail_replacing_agents):
            self.assertNotEqual(installer.main(["install", str(self.project), "--source", str(self.old)]), 0)
        self.assertEqual(self.agents.read_bytes(), USER_AGENTS)
        self.cli("audit", success=False)
        self.cli("upgrade", self.new, success=False)

        self.agents.write_bytes(USER_AGENTS + b"\nConcurrent edit")
        self.cli("install", self.old, success=False)
        self.assertTrue(self.agents.read_bytes().endswith(b"Concurrent edit"))
        self.agents.write_bytes(USER_AGENTS)
        self.cli("install", self.old)
        self.cli("audit")
        self.cli("uninstall")
        self.assertEqual(self.agents.read_bytes(), USER_AGENTS)


    def test_aek_removal_leaves_ios_working_and_agents_mode_preserved(self):
        self.agents.write_bytes(USER_AGENTS)
        self.agents.chmod(0o640)
        self.aek_install()
        self.cli("install", self.old)
        self.agents.write_bytes(self.agents.read_bytes().replace(AEK_BLOCK, b"", 1))
        shutil.rmtree(self.project / ".aek")
        self.cli("audit")
        self.cli("upgrade", self.new)
        self.cli("uninstall")
        self.assertEqual(self.agents.read_bytes(), USER_AGENTS)
        self.assertEqual(self.agents.stat().st_mode & 0o777, 0o640)

    def test_interrupted_upgrade_after_runtime_replace_and_uninstall_after_agents(self):
        self.agents.write_bytes(USER_AGENTS)
        self.cli("install", self.old)
        aek = self.aek_install()
        installer = self.load_installer()
        replace = installer.os.replace
        unlink = installer.Path.unlink

        def fail_replacing_state(source, destination):
            if Path(destination) == self.pin / "state.json":
                raise InterruptedError("simulated interruption before receipt replacement")
            return replace(source, destination)

        def fail_removing_entry(path, *args, **kwargs):
            if path == self.pin / "ENTRY.md":
                raise InterruptedError("simulated interruption after removing iOS block")
            return unlink(path, *args, **kwargs)

        with redirect_stderr(io.StringIO()), patch.object(installer.os, "replace", side_effect=fail_replacing_state):
            self.assertNotEqual(installer.main(["upgrade", str(self.project), "--source", str(self.new)]), 0)
        self.cli("audit", success=False)
        self.cli("upgrade", self.old, success=False)
        self.cli("upgrade", self.new)
        self.cli("audit")

        with redirect_stderr(io.StringIO()), patch.object(installer.Path, "unlink", new=fail_removing_entry):
            self.assertNotEqual(installer.main(["uninstall", str(self.project)]), 0)
        self.assertEqual(self.agents.read_bytes(), USER_AGENTS + AEK_BLOCK)
        self.cli("audit", success=False)
        self.cli("uninstall")
        self.assertFalse(self.pin.exists())
        self.assertEqual(self.snapshot(self.project / ".aek"), aek)

    def test_rejected_release_never_creates_pin(self):
        self.agents.write_bytes(USER_AGENTS)
        (self.old / "plugin.json").write_text('{"name":"ios-engineering-kit","version":"9.0.0"}')
        self.cli("install", self.old, success=False)
        self.assertFalse(self.pin.exists())
        self.assertEqual(self.agents.read_bytes(), USER_AGENTS)


    def test_missing_skill_resource_refuses_install_and_upgrade(self):
        self.agents.write_bytes(USER_AGENTS)
        for resource in RESOURCES:
            with self.subTest(resource=resource):
                path = self.old / resource
                data = path.read_bytes()
                path.unlink()
                (path.parent / "keep.md").write_text("Synthetic sibling resource\n")
                self.cli("install", self.old, success=False)
                self.assertFalse(self.pin.exists())
                self.assertEqual(self.agents.read_bytes(), USER_AGENTS)
                path.write_bytes(data)
        self.cli("install", self.old)
        results = self.new / RESOURCES[-1]
        results.unlink()
        (results.parent / "keep.md").write_text("Synthetic sibling resource\n")
        before = self.snapshot(self.project)
        self.cli("upgrade", self.new, success=False)
        self.assertEqual(self.snapshot(self.project), before)

    def test_upgrade_requires_strict_semver_increase(self):
        self.cli("install", self.new)
        self.cli("upgrade", self.new)
        before = self.snapshot(self.project)
        self.cli("upgrade", self.old, success=False)
        self.assertEqual(self.snapshot(self.project), before)

        rc10 = self.make_release("rc10", "0.1.0-rc.10")
        stable = self.make_release("stable", "0.1.0")
        self.cli("upgrade", rc10)
        self.cli("upgrade", self.new, success=False)
        self.cli("upgrade", stable)
        for lower in (self.new, rc10):
            self.cli("upgrade", lower, success=False)

    def test_invalid_semver_prefix_and_prerelease_are_rejected(self):
        for i, version in enumerate(("00.1.0", "0.1.0-rc.01", "0.1.0-rc.", "0.1.0-rc..1")):
            parent = self.make_release(f"bad-{i}", version)
            with self.subTest(version=version):
                self.cli("install", parent, success=False)
                self.assertFalse(self.pin.exists())

    def test_transaction_directories_preserve_unfamiliar_material(self):
        self.cli("install", self.old)
        for phase in (".preparing", ".finished"):
            with self.subTest(phase=phase):
                path = self.pin / phase
                path.mkdir()
                owner = path / "owner.txt"
                owner.write_text("Keep this")
                before = self.snapshot(self.project)
                self.cli("install", self.old, success=False)
                self.assertEqual(self.snapshot(self.project), before)
                owner.unlink()
                path.rmdir()

        installer = self.load_installer()
        replace = installer.os.replace

        def fail_replacing_state(source, destination):
            if Path(destination) == self.pin / "state.json":
                raise InterruptedError("simulated interruption before receipt replacement")
            return replace(source, destination)

        with redirect_stderr(io.StringIO()), patch.object(installer.os, "replace", side_effect=fail_replacing_state):
            self.assertNotEqual(installer.main(["upgrade", str(self.project), "--source", str(self.new)]), 0)
        (self.pin / ".transaction/owner.txt").write_text("Keep this, too")
        before = self.snapshot(self.project)
        self.cli("upgrade", self.new, success=False)
        self.assertEqual(self.snapshot(self.project), before)

    def test_audit_checks_receipt_version_against_snapshot_metadata(self):
        self.cli("install", self.old)
        pin = self.pin / "state.json"
        data = json.loads(pin.read_text())
        data["version"] = data["source"]["version"] = "0.9.0"
        pin.write_text(json.dumps(data))
        before = self.snapshot(self.project)
        self.cli("audit", success=False)
        self.assertEqual(self.snapshot(self.project), before)

    def test_preparation_and_cleanup_resume_when_inventory_is_intact(self):
        installer = self.load_installer()
        replace = installer.os.replace
        unlink = installer.Path.unlink

        def fail_before_publishing_intent(source, destination):
            if Path(destination) == self.pin / ".transaction":
                raise InterruptedError("simulated interruption before publishing the intent")
            return replace(source, destination)

        def fail_during_cleanup(path, *args, **kwargs):
            if path == self.pin / ".finished/intent.json":
                raise InterruptedError("simulated interruption before removing cleanup inventory")
            return unlink(path, *args, **kwargs)

        with redirect_stderr(io.StringIO()), patch.object(installer.os, "replace", side_effect=fail_before_publishing_intent):
            self.assertNotEqual(installer.main(["install", str(self.project), "--source", str(self.old)]), 0)
        self.assertFalse(self.agents.exists())
        self.cli("audit", success=False)
        self.cli("install", self.old)

        with redirect_stderr(io.StringIO()), patch.object(installer.Path, "unlink", new=fail_during_cleanup):
            self.assertNotEqual(installer.main(["upgrade", str(self.project), "--source", str(self.new)]), 0)
        self.cli("audit")
        self.cli("upgrade", self.new)
        self.assertEqual(set(p.name for p in self.pin.iterdir()), {"ENTRY.md", "runtime", "state.json"})


if __name__ == "__main__":
    unittest.main()
