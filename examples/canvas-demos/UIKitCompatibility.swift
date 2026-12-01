import SwiftUI

@MainActor func makePreview() -> some View { UIKitCompatibilityView() }

private struct UIKitCompatibilityView: View {
    @State private var count = 0
    var body: some View {
        NavigationStack {
            VStack(spacing: 24) {
                Text("Local UIKit").font(.title2.bold())
                Text("Mac Catalyst · iPad compatibility")
                    .font(.caption).foregroundStyle(.secondary)
                Text(count, format: .number).font(.largeTitle.bold()).monospacedDigit()
            }
            .navigationTitle("UIKit preview")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .bottomBar) {
                    Button("Add", systemImage: "plus") { count += 1 }
                }
            }
        }
    }
}

#Preview("UIKit compatibility") { makePreview() }
