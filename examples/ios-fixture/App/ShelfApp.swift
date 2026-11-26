import FixtureClient
import FixtureResources
import SwiftUI
import UIKit

@main
struct ShelfApp: App {
    var body: some Scene {
        WindowGroup {
            ShelfView()
        }
    }
}

private struct ShelfView: View {
    @State private var reader = ""

    var body: some View {
        VStack {
            Text(verbatim: ShelfSummary.heading())
                .accessibilityIdentifier("shelf.title")
            TextField(text: $reader, prompt: Text(verbatim: Copy.placeholder.text)) {
                Text(verbatim: Copy.fieldName.text)
            }
            .accessibilityLabel(Text(verbatim: Copy.fieldName.text))
            .accessibilityHint(Text(verbatim: Copy.fieldHint.text))
            .accessibilityValue(Text(verbatim: reader.isEmpty ? Copy.fieldValue.text : reader))
            .accessibilityIdentifier("shelf.reader")
            Text(verbatim: ShelfFailure.serviceUnavailable.message)
                .accessibilityIdentifier("shelf.error")
                .onAppear {
                    UIAccessibility.post(notification: .announcement, argument: Copy.unloaded.text)
                }
        }
        .padding()
    }
}
