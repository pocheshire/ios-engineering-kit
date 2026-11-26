import Foundation

public enum Copy: String, CaseIterable {
    case title = "shelf.title"
    case placeholder = "shelf.placeholder"
    case serviceError = "shelf.error.service"
    case fieldName = "shelf.accessibility.name"
    case fieldHint = "shelf.accessibility.hint"
    case fieldValue = "shelf.accessibility.value"
    case unloaded = "shelf.accessibility.unloaded"
    case summaryTemplate = "shelf.summary"

    public var text: String {
        Bundle.module.localizedString(forKey: rawValue, value: nil, table: nil)
    }

    public static func summary(name: String, count: Int, locale: Locale = .current) -> String {
        String(format: summaryTemplate.text, locale: locale, name, Int64(count))
    }
}

public enum ShelfFailure: String {
    case serviceUnavailable = "SHELF_SERVICE_UNAVAILABLE"

    public var message: String {
        switch self {
        case .serviceUnavailable: Copy.serviceError.text
        }
    }
}
