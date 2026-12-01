import SwiftUI

@MainActor func makePreview() -> some View { TimerPreview() }

private struct TimerPreview: View {
    @State private var ticks = 0
    var body: some View {
        VStack(spacing: 18) {
            Image(systemName: "timer").font(.largeTitle)
            Text(ticks, format: .number).font(.system(size: 64, weight: .semibold, design: .rounded)).monospacedDigit()
            Text("Capture current to see the latest tick.").foregroundStyle(.secondary)
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(.background)
        .task {
            while !Task.isCancelled {
                do { try await Task.sleep(for: .seconds(1)) } catch { break }
                ticks += 1
            }
        }
    }
}

#Preview("Native timer") { makePreview() }
