public protocol ShelfService: Sendable {
    func items(for name: String) async throws -> [String]
}

public struct SampleShelf: ShelfService {
    public init() {}

    public func items(for name: String) async throws -> [String] {
        name.isEmpty ? [] : [name]
    }
}

@MainActor
public final class ShelfModel {
    public enum State: Equatable {
        case idle, loading, empty, loaded([String]), failed
    }

    public private(set) var state = State.idle
    private let service: any ShelfService
    private var request: Task<Void, Never>?

    public init(service: any ShelfService) {
        self.service = service
    }

    @discardableResult
    public func reload(_ name: String) -> Task<Void, Never> {
        request?.cancel()
        state = .loading
        let next = Task { [weak self, service] in
            do {
                let items = try await service.items(for: name)
                guard !Task.isCancelled else { return }
                self?.state = items.isEmpty ? .empty : .loaded(items)
            } catch {
                guard !Task.isCancelled else { return }
                self?.state = .failed
            }
        }
        request = next
        return next
    }
}
