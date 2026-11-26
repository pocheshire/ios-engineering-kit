# Reading Shelf verification example

This synthetic app has one authored locale, English. The library owns the base
resources. The app and the Swift package client consume its public interface.
The app deliberately displays a service failure. The sample model's host tests
exercise an empty result, a failed request, and an obsolete response.

From this directory, use a fresh, authorized artifact directory and simulator:

```sh
swift test --parallel --disable-swift-testing --scratch-path "$artifacts/swift" \
  --xunit-output "$artifacts/host.xml"
python3 -B -m unittest discover -s checks
xcodebuild -project Fixture.xcodeproj -scheme Fixture \
  -destination "platform=iOS Simulator,id=$simulator_udid" \
  -derivedDataPath "$artifacts/DerivedData" \
  -resultBundlePath "$artifacts/Fixture.xcresult" -parallel-testing-enabled NO test
xcrun xcresulttool get test-results tests --path "$artifacts/Fixture.xcresult" \
  > "$artifacts/simulator.json"
```

The Xcode project is included. If you change its target layout, regenerate it
from `project.yml` with XcodeGen. There are no external package dependencies.

The XCTest verifies the UI through stable identifiers and the actual accessible
labels and field value. The separate negative probes check this fixture's known
source and resource variants, including missing base entries, a wrong bundle,
inline copy, raw diagnostic values and malformed templates. They are targeted
regressions for this example rather than a general Swift localization linter.
Hearing the VoiceOver announcement or hint requires separate assistive-technology
verification.
