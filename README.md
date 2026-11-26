# iOS Engineering Kit

Use iOS Engineering Kit when Codex writes, reviews or verifies changes to a Swift
app or library. Connect it once so the author and reviewer use the same version
of your engineering rules in later chats. A change to a shared API should reach
each affected consumer. A new error message should come from the right resource
bundle. A claim about a working screen should have a check that exercises it.

[Stable release 0.1.0](https://github.com/pocheshire/ios-engineering-kit/releases/tag/v0.1.0) · [MIT license](LICENSE)

## How a change moves through the kit

Suppose a reader asks for a Retry button when their reading list fails to load.

| Task | Skill | What you can ask and what you get |
| --- | --- | --- |
| Develop | `ios-engineering-kit` | “Add Retry to the failed state.” The agent follows the existing UI and service boundaries. The action retries the request. The error text and button title come from the owning module's resources, even when the app has one language. |
| Review | `ios-code-review` | “Review the retry change.” The reviewer traces the failure and recovery paths. If an older response can overwrite the retried result, the finding names the triggering sequence, file and line. |
| Verify | `ios-verify` | “Show that Retry works.” A host test can deliver responses out of order. A Simulator UI test can induce a failure, find the button by its accessible name, tap it and check the recovered list. The agent reports which cases ran and what they showed. |

Use the entry that fits the task. The skills guide the agent when invoked.
The included offline validator checks required test IDs and outcomes against
the recorded revision and result exports. It flags skipped or missing cases.
The [Reading Shelf example](examples/ios-fixture/README.md) uses Xcode on macOS
to run checks for localized resources, accessible labels and a late response.

The platform rules also cover explicit dependency assembly, cancellation and
unexpected failures. A new user-visible fallback requires agreement. An
authorized technical fallback records the failure at error level.
See the [Swift and iOS rules](skills/ios-engineering-kit/references/swift-ios.md),
[localization rules](skills/ios-engineering-kit/references/localization.md) and
[result checks](skills/ios-verify/references/evidence.md).

## Connect a repository

1. Install the tagged plugin in Codex.

   ```sh
   codex plugin marketplace add pocheshire/ios-engineering-kit --ref v0.1.0
   codex plugin add ios-engineering-kit@ios-engineering-kit
   ```

2. Open the target project in a new Codex chat and ask “Set up iOS Engineering
   Kit for this repository.” Setup adds an entry to `AGENTS.md` and stores the
   versioned rules under `.ios-engineering-kit/`. Review and commit both so
   collaborators use the same snapshot.
3. Ask for a change, a review or verification. The agent follows
   `.ios-engineering-kit/ENTRY.md`, the project's own instructions and its checks.

[Agent Engineering Kit (AEK)](https://github.com/pocheshire/agent-engineering-kit)
is optional. With both installed, AEK handles specifications, plans and
approvals. The iOS kit supplies the Swift and platform rules inside that
process. Connect them in either order. Each owns its own project snapshot and
entry in `AGENTS.md`.

## Update or audit a project

To switch an existing Codex installation from an older tag to 0.1.0, remove
the old marketplace registration, then repeat step 1 above.

```sh
codex plugin marketplace remove ios-engineering-kit
```

The host installation and the project's snapshot have independent versions.
After switching the host tag, open the project in a new chat and ask “Upgrade
this project's iOS Engineering Kit to 0.1.0 and audit it.”

For a scripted installation or update on macOS, use Python 3.9+ from a reviewed
release checkout. Replace `/path/to/project` with the project's path. Choose
`install` for a new connection or `upgrade` for an existing one, then run
`audit`. The following commands update an existing project.

```sh
git clone --branch v0.1.0 --depth 1 https://github.com/pocheshire/ios-engineering-kit.git
cd ios-engineering-kit
python3 -B skills/ios-engineering-kit/core/project.py upgrade /path/to/project
python3 -B skills/ios-engineering-kit/core/project.py audit /path/to/project
```

The audit reports the pinned version and checks the snapshot's integrity.
[Project lifecycle](skills/ios-engineering-kit/references/project-lifecycle.md)
covers recovery, interrupted operations and removal. Run
`python3 -B scripts/validate.py` in the kit checkout to check the distribution
and its offline tests. See [provenance and verification](docs/provenance.md).
