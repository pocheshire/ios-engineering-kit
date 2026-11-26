---
name: ios-code-review
description: Review Swift and iOS changes against pinned platform rules, project requirements, affected consumers and primary verification evidence.
---

# Review Swift and iOS changes

Read applicable project instructions and follow the project's `.ios-engineering-kit/ENTRY.md` to this skill and the canonical platform references. Diagnose a missing or invalid pin and use standalone rules only if permitted. Follow the project's review policy and carry over any AEK decisions and scope.

Read the exact diff and governing requirements. Read the pinned [Swift and iOS rules](../ios-engineering-kit/references/swift-ios.md) and [localization](../ios-engineering-kit/references/localization.md) when user-facing text is involved. Trace changed contracts through direct and indirect consumers, including adapters and test doubles. Check behavior, module ownership, dependency assembly, cancellation, error paths and resource lookup as applicable. Inspect the tests and raw outcomes. For important risks identify a plausible defect the current checks would miss.

Lead with concrete defects ordered by impact. For each, cite the changed path and line, show the triggering situation and expected versus actual result, and propose the smallest suitable correction. Report evidence gaps with their limits. Distinguish observations, suggestions and unresolved owner choices from confirmed defects. When independent review is required, record the actual reviewer, checked revision and findings. A material correction calls for repeating the relevant verification and review.
