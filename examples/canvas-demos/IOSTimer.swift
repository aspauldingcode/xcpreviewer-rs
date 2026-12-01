import SwiftUI

@MainActor func makePreview() -> some View { TimerDemo() }
private struct TimerDemo: View {
    @State private var ticks = 0
    var body: some View {
        VStack(spacing: 24) {
            Image(systemName: "timer").font(.system(size: 64)).foregroundStyle(.indigo)
            Text("Native state").font(.largeTitle.bold())
            Text(ticks, format: .number).font(.system(size: 64, weight: .bold, design: .monospaced))
            Text("Ticks update on the iPhone. Capture current refreshes this image without rebuilding.")
                .multilineTextAlignment(.center).foregroundStyle(.secondary)
        }
        .padding(28).frame(maxWidth: .infinity, maxHeight: .infinity).background(.background)
        .task {
            while !Task.isCancelled {
                do { try await Task.sleep(for: .seconds(1)) } catch { break }
                ticks += 1
            }
        }
    }
}
#Preview("Native timer · iOS") { makePreview() }
