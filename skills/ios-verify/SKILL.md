---
name: ios-verify
description: Choose and run Swift or iOS checks that establish changed behavior, and preserve host, Simulator or device evidence for review.
---

# Verify Swift and iOS behavior

Use the applicable project rules and follow `.ios-engineering-kit/ENTRY.md` to the pinned verification guidance. Diagnose a missing or invalid pin. Use standalone rules only with project authorization and report the actual mode. Use the project's commands, schemes and environment.

For each claim, select the narrowest matching check. Host tests establish logic the host supports. A consumer build checks compile-time compatibility. Simulator runs establish platform and UI behavior. Use a physical device and appropriate measurements for hardware, memory or performance claims where required. Use TSan when a concurrency risk warrants it. Record coverage by scope when requested.

For a bug, capture the applicable failure before changing the code, then rerun the same case after the change. Record a limitation if reproduction is unavailable. Match required cases to the exact revision and working diff. Save raw inputs and observed outcomes, including failures and skips. Keep verification artifacts separate from session resources. An unexecuted, skipped or failed required case leaves acceptance open.

Run only on authorized devices. Name each device you create for the task, record its UDID, and limit cleanup to resources owned by the task. Confirm removal by listing the devices afterward. Keep baseline, follow-up and retest artifacts in separate directories. Follow [evidence and result checking](references/evidence.md) for the offline validator and review handoff.
