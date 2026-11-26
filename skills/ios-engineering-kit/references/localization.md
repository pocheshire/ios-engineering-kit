# Localization

Resolve all authored user-facing text through the resource of the module that owns it, including on a single-language project. Cover titles, labels, buttons, placeholders, empty states, notifications, errors and the names, values, hints and announcements exposed to VoiceOver. For a framework or Swift package, select its resource bundle explicitly. Use a stable semantic key or a typed API that resolves the resource.

Base copy belongs in the resource. Treat a missing base entry as a verification failure. Inline default values, fallback literals and stored duplicate copies can mask missing resources. Handle missing supplemental translations according to platform and project fallback policy.

Store the complete sentence or plural variant as a resource. Pass names, numbers, dates and other values as typed arguments and format them for the selected locale. Allow translations to reorder arguments and use their own plural categories. Verify correct type and argument position, interpolation of special characters, and the absence of unresolved placeholders. Preserve user-provided and external content as data.

Map diagnostics and service error codes to resource-backed UI messages. Keep diagnostic identifiers, storage keys and accessibility identifiers stable according to their independent contracts. An accessibility identifier does not supply the spoken name. Where possible, assert the identifier and the displayed or spoken text independently. For announced text, run the announcement path and capture the supported VoiceOver or platform evidence.

Prove lookup in the consuming target. Useful negative probes include removing one base entry, selecting the wrong bundle, bypassing resource lookup with a literal, adding a code-level default, swapping argument positions, and displaying a raw service code or identifier as user-facing text. Keep mutations in disposable copies.
