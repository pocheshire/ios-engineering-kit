---
name: ios-engineering-kit
description: Apply project-pinned Swift and iOS engineering rules when changing iOS code, including localization, module boundaries, state, and failures. Set up or maintain a project's iOS companion pin when requested.
---

# iOS Engineering Kit

Read the applicable project instructions and their permitted local adaptations first. Follow the project's `.ios-engineering-kit/ENTRY.md` to the pinned rules. Report a missing or invalid pin. Use the standalone workflow only when the project permits it and state which rules were used. Follow the pinned AEK workflow if present and available. Carry over its approvals and scope. An unavailable AEK pin does not authorize switching workflows.

For authorized project setup or maintenance, read [project lifecycle](references/project-lifecycle.md) from the trusted entry. For product changes, use [Swift and iOS rules](references/swift-ios.md) and read [localization](references/localization.md) for authored user-facing text. Small changes use the project's direct workflow and a proportionate check. For a shared contract or behavior choice, trace the affected consumers and obtain the approvals required by the project before editing. Start from an existing pattern that supports the intended behavior.

Use the pinned `ios-code-review` and `ios-verify` entrypoints for review and verification. Do not copy rules into the project, upgrade its pin to match a host plugin, or install AEK as part of iOS companion setup.
