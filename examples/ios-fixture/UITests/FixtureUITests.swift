import XCTest

final class FixtureUITests: XCTestCase {
    func testResourceBackedShelf() {
        let app = XCUIApplication()
        app.launchArguments += ["-AppleLanguages", "(en)", "-AppleLocale", "en_US"]
        app.launch()

        let heading = app.staticTexts["shelf.title"]
        XCTAssertTrue(heading.waitForExistence(timeout: 5))
        XCTAssertEqual(heading.label, "Reading shelf")
        let reader = app.textFields["shelf.reader"]
        XCTAssertEqual(reader.label, "Reader name")
        XCTAssertEqual(reader.placeholderValue, "Enter a reader name")
        XCTAssertEqual(reader.value as? String, "No reader selected")
        XCTAssertEqual(app.staticTexts["shelf.error"].label, "The shelf is unavailable.")
    }
}
