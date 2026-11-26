import FixtureClient
import FixtureResources
import Foundation
import XCTest

final class FixtureTests: XCTestCase {
    func testBaseEntriesAndOwningBundle() {
        for key in Copy.allCases {
            XCTAssertNotEqual(key.text, key.rawValue)
            XCTAssertFalse(key.text.isEmpty)
        }
        XCTAssertEqual(Bundle.main.localizedString(forKey: Copy.title.rawValue, value: nil, table: nil), Copy.title.rawValue)
    }

    func testTypedTemplateAndPlural() {
        let locale = Locale(identifier: "en_US")
        XCTAssertEqual(Copy.summary(name: "Jo %", count: 1, locale: locale), "Jo % has 1 item.")
        XCTAssertEqual(Copy.summary(name: "Jo %", count: 2, locale: locale), "Jo % has 2 items.")
        XCTAssertEqual(Copy.summary(name: "Jo %", count: 0, locale: locale), "Jo % has 0 items.")
        XCTAssertEqual(ShelfSummary.heading(), Copy.title.text)
    }

    func testServiceErrorUsesResource() {
        XCTAssertEqual(ShelfFailure.serviceUnavailable.message, Copy.serviceError.text)
        XCTAssertFalse(ShelfFailure.serviceUnavailable.message.contains(ShelfFailure.serviceUnavailable.rawValue))
    }
}

extension FixtureTests {
    @MainActor
    func testAResponseFromCancelledWorkCannotReplaceCurrentState() async {
        let service = DeferredShelf()
        let model = ShelfModel(service: service)
        var requests = service.requests
        let earlier = model.reload("earlier")
        let initial = await requests.next()
        XCTAssertEqual(initial, "earlier")
        let later = model.reload("later")
        let second = await requests.next()
        XCTAssertEqual(second, "later")
        await service.finish("later", items: ["Current"])
        await later.value
        await service.finish("earlier", items: ["Stale"])
        await earlier.value
        XCTAssertEqual(model.state, .loaded(["Current"]))
    }

    @MainActor
    func testExpectedEmptyAndUnexpectedFailureAreDistinct() async {
        let model = ShelfModel(service: SampleShelf())
        await model.reload("").value
        XCTAssertEqual(model.state, .empty)
        await model.reload("Lee").value
        XCTAssertEqual(model.state, .loaded(["Lee"]))

        let unavailable = ShelfModel(service: UnavailableShelf())
        await unavailable.reload("Lee").value
        XCTAssertEqual(unavailable.state, .failed)
    }
}

private struct UnavailableShelf: ShelfService {
    struct Unavailable: Error {}

    func items(for name: String) async throws -> [String] {
        throw Unavailable()
    }
}

private actor DeferredShelf: ShelfService {
    private let stream = AsyncStream<String>.makeStream()
    private var continuations: [String: CheckedContinuation<[String], Never>] = [:]

    nonisolated var requests: AsyncStream<String>.Iterator {
        stream.stream.makeAsyncIterator()
    }

    func items(for name: String) async throws -> [String] {
        await withCheckedContinuation { continuation in
            continuations[name] = continuation
            stream.continuation.yield(name)
        }
    }

    func finish(_ name: String, items: [String]) {
        continuations.removeValue(forKey: name)?.resume(returning: items)
    }
}
