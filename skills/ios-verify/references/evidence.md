# Evidence and result checking

Keep the exact revision and diff identity, environment, command and exit status, required assertions, raw output and case results. For Simulator use the original result bundle and, when supported by the selected Xcode, save the output of `xcrun xcresulttool get test-results tests --path Run.xcresult`. For host checks save the supported xUnit export and the original log. Record the Xcode, SDK, machine, destination and runtime pertinent to each claim. A substitute environment establishes only the assertions it actually tested.

Record the expected revision and diff before gathering results. A diff identity can be the SHA-256 of the captured diff. Include any untracked files affecting the result in the captured state. Keep each result export and its SHA-256 recorded in the manifest of the specific run that produced it. Example expectations and run manifest:

```json
{
  "revision": "revision-id",
  "diff": "diff-digest",
  "required": [
    {"format": "xunit", "id": "SampleTests.ModelTests/testLatestResult"},
    {"format": "xcresult-tests", "id": "SampleUITests/testOpening()"}
  ]
}
```

```json
{
  "revision": "revision-id",
  "diff": "diff-digest",
  "artifacts": [
    {"format": "xunit", "path": "host.xml", "sha256": "file-digest"},
    {"format": "xcresult-tests", "path": "simulator.json", "sha256": "file-digest"}
  ]
}
```

Run `python3 -B <pinned-ios-verify>/core/results.py expected.json run.json`. Artifact paths are relative to the run manifest. xUnit identifiers combine the testcase `classname` and `name` with `/`. Simulator identifiers use the `nodeIdentifier` on `Test Case` nodes. IDs are paired with the export format. Every mandatory pair must appear once and pass. Skips, expected failures, unknown statuses, ordinary failures, empty reports, mismatched state and modified exports leave the required result incomplete.

The validator checks consistency and outcomes. Review the original command, logs and observed artifacts to establish provenance, including that the recorded state produced those files. Save a new directory for each retry. Report failures and unavailable evidence even where unrelated required cases passed. Keep project artifacts in their authorized locations and avoid publishing private data in summaries.
