// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "FixtureLibrary",
    defaultLocalization: "en",
    platforms: [.iOS(.v17), .macOS(.v14)],
    products: [
        .library(name: "FixtureResources", targets: ["FixtureResources"]),
        .library(name: "FixtureClient", targets: ["FixtureClient"])
    ],
    targets: [
        .target(name: "FixtureResources", resources: [.process("Resources")]),
        .target(name: "FixtureClient", dependencies: ["FixtureResources"]),
        .testTarget(name: "FixtureTests", dependencies: ["FixtureClient", "FixtureResources"])
    ]
)
