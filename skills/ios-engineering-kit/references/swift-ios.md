# Swift and iOS engineering rules

Before editing or reviewing, identify the user action or public call, the behavior it promises, and the direct and indirect consumers. Trace a change to a public Swift API through available adapters, test doubles, targets and sample or external clients. State when a consumer could not be verified. Preserve module boundaries and dependencies that already fit the task.

- Keep presentation, domain work, infrastructure and public interfaces in their owning layers. The view renders state and forwards actions. Keep business rules and I/O behind the appropriate boundaries. Add an abstraction when it expresses a concrete ownership or testing boundary.
- The caller or application composition root assembles dependencies and passes them explicitly. Use the same contract for real and test implementations where substitution is required. Avoid hidden global fallbacks.
- Use view models, typed events or separate state when they clarify interactions or enable verification. Keep local state in an otherwise simple screen when it is sufficient.
- Follow existing isolation and cancellation rules. Where multiple requests can update the same state, cancel obsolete work and verify that a late response cannot overwrite a result from the current request.
- Specify applicable success, empty, error and interrupted states, including recovery. Keep an expected empty result distinguishable from an unexpected failure. If the project permits an unexpected technical fallback, record the failure category and selected branch at error level. Keep user content and sensitive diagnostics out of those records. In the absence of an authorized fallback, use the documented failure or stop the dependent step. Ask before introducing an unapproved user-visible branch. A fallback cannot expand authority or satisfy a failed check.
- Follow [localization](localization.md) for every authored string presented to the user. Verify using the owning bundle and the UI or accessibility surface that actually consumes the resource.

Use the project's own toolchain, architecture and documentation. When changing platform guidance or relying on an unfamiliar platform API, confirm the current behavior in the relevant official Apple or Swift reference and an applicable check.
