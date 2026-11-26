# Project lifecycle

The host plugin makes skills discoverable. A project installation pins a separate
vendored copy of the authoring, review and verification skills. Choose the
project and its trusted local release before making changes. Follow the current
request, host access limits and project instructions. A read-only audit can
proceed within existing access. Install, upgrade, recover and uninstall require
authority to change this project.

## Resolve the active instructions

1. Read the project's applicable instructions, including any scope-specific rules.
2. When the project has an iOS companion pin, read
   `.ios-engineering-kit/ENTRY.md` and `.ios-engineering-kit/state.json`. Audit the
   snapshot before relying on it. Read the relevant skill under
   `.ios-engineering-kit/runtime/skills/` and consult its references within that
   snapshot. The pinned version is in `.ios-engineering-kit/runtime/VERSION`.
3. If the project uses AEK, resolve its separately pinned entry at
   `.aek/ENTRY.md` under the project's authority. AEK owns general routing and
   approval. Apply iOS guidance inside that route and carry existing approvals
   forward. The companion adds its own platform rules without managing AEK files.
4. Report an unavailable, conflicted or out-of-scope pin from the evidence you
   have. Use the host skill without a project pin only in standalone operation
   permitted by the project's instructions. Report the actual mode. A broken
   required pin needs resolution before work that depends on it.

An audit can use the current trusted release's installer even when the pinned
version is different. If its source is unavailable but the snapshot is intact,
the vendored installer is at
`.ios-engineering-kit/runtime/skills/ios-engineering-kit/core/project.py`.

## Run the local installer

Run the commands from a reviewed release checkout. PROJECT is the read- or
write-authorized project directory. Provide real paths for PROJECT and
RELEASE_ROOT. For example, use the path reported by `pwd -P` when a shell alias
or system path traverses a symbolic link.

```sh
python3 -B skills/ios-engineering-kit/core/project.py audit PROJECT
python3 -B skills/ios-engineering-kit/core/project.py install PROJECT
python3 -B skills/ios-engineering-kit/core/project.py upgrade PROJECT --source RELEASE_ROOT
python3 -B skills/ios-engineering-kit/core/project.py recover PROJECT --source RELEASE_ROOT
python3 -B skills/ios-engineering-kit/core/project.py uninstall PROJECT
```

Install, upgrade and recover accept `--source RELEASE_ROOT`. They default to
the release that contains the invoked installer. The provided release must
already be trusted under the task's authority. The tool checks its name and
version against the canonical `plugin.json` and checks required skill resources.
The snapshot includes the three skills, `VERSION`, `LICENSE` and `plugin.json`.
This records
release identity and the hashes of the exact snapshot. It does not establish the
authenticity of a release obtained from elsewhere.

- **Audit** checks the entry, managed block and complete snapshot without writing
  files. It verifies the snapshot's version and name against the receipt. An
  absent or incomplete installation returns a nonzero result with the reason.
- **Install** adds the iOS block to `AGENTS.md` and creates the isolated pin.
  Installing the same release again leaves the existing files unchanged. Use
  upgrade to switch the existing pin.
- **Upgrade** replaces the iOS snapshot with a verified local release of
  higher semantic version precedence. An identical snapshot leaves the existing
  installation unchanged. Modified or untracked files, ambiguous markers and
  changed bytes under the same version require reconciliation.
- **Recover** restores missing snapshot files and a missing generated entry
  from the exact release recorded in an intact receipt. It preserves changed
  files for evaluation by the owner. A missing receipt cannot establish the
  original pin.
- **Uninstall** removes this snapshot and the exact managed block. Uninstall
  checks for local edits first. Existing user bytes and other managed blocks
  are preserved. If this installer originally created `AGENTS.md` and removal
  would leave it empty, uninstall removes the file.

An update or removal in the host does not update or remove a project's snapshot.
The project install, audit, update and removal operations work without AEK. When
AEK is present, each component operates on its own directory and instructions
block. Use the respective component's procedure for its changes.

## Retry an interrupted operation

Audit reports a pending installation transaction. Repeat the same command with
the same project and source when possible. A committed local preparation can
resume without reopening the original source. If the project changed meanwhile,
the installer refuses to overwrite the affected files. Cleanup checks the
transaction inventory and preserves unfamiliar or changed files. Compare the pending
operation, current `AGENTS.md` and the pin under the project's authority before
reconciling the changes. Coordinate with anyone changing those files. The
companion serializes its own operations, while another component or an editor
may access the same file independently.
