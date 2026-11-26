# iOS Engineering Kit

Give developers and reviewers the same project-pinned Swift and iOS rules. The
kit covers dependency ownership, observable state transitions, localization from
the first language, error handling and verification on the relevant platform.

## Connect a project

In Codex, add this reviewed local checkout as a marketplace and install the plugin.

```sh
codex plugin marketplace add /path/to/ios-engineering-kit
codex plugin add ios-engineering-kit@ios-engineering-kit
```

In the target project ask “Set up iOS Engineering Kit for this repository”.
For deterministic setup, run the following from the kit checkout, substituting
the path to your project. Use Python 3.9 or later.

```sh
python3 -B skills/ios-engineering-kit/core/project.py install /path/to/project
python3 -B skills/ios-engineering-kit/core/project.py audit /path/to/project
```

The project entry is `.ios-engineering-kit/ENTRY.md`. The kit pins a local
snapshot and adds its own pointer to the project's `AGENTS.md`. Existing
instructions still apply. AEK is optional. In a project with both packages, AEK
routes the task and this kit supplies the platform rules.

| Task | Skill | Example |
| --- | --- | --- |
| Write or change code | `ios-engineering-kit` | Add a user-facing retry action using the project's resource bundle. |
| Review a change | `ios-code-review` | Review this change for stale results, lost errors and hardcoded accessibility copy. |
| Check a claim | `ios-verify` | Verify that Retry is localized and reaches the failed operation on Simulator. |

## Maintain a project pin

Run `upgrade PROJECT` from a reviewed newer kit to update the project. Run
`recover PROJECT --source RELEASE_ROOT` with the exact pinned release to repair
a damaged snapshot. Run `uninstall PROJECT` to disconnect this kit from one
project. Review the operation result and any retained local changes.
Client registration is separate. `codex plugin remove ios-engineering-kit@ios-engineering-kit`
removes the client plugin. A project snapshot remains available to its contributors.

Run `python3 -B scripts/validate.py` from this checkout for package and offline
regression checks. See [provenance and verification](docs/provenance.md).

Distributed under the [MIT License](LICENSE).
