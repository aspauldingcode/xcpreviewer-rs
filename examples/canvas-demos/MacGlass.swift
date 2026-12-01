import SwiftUI

@MainActor func makePreview() -> some View { GlassWorkspace() }

private struct GlassWorkspace: View {
    @State private var playing = false
    @State private var favorite = false
    var body: some View {
        ZStack {
            LinearGradient(colors: [.indigo.opacity(0.7), .cyan.opacity(0.5), .pink.opacity(0.6)], startPoint: .topLeading, endPoint: .bottomTrailing)
            VStack(alignment: .leading, spacing: 24) {
                HStack {
                    Image(systemName: "waveform").font(.largeTitle)
                    VStack(alignment: .leading) {
                        Text("Glass Studio").font(.largeTitle.bold())
                        Text("A native macOS listening room").foregroundStyle(.secondary)
                    }
                    Spacer()
                }
                VStack(alignment: .leading, spacing: 12) {
                    Text("Evening currents").font(.title.bold())
                    Text("Ambient / 42 minutes").foregroundStyle(.secondary)
                    HStack(spacing: 8) {
                        ForEach(0..<28) { n in
                            Capsule().fill(.primary.opacity(0.45)).frame(height: CGFloat(12 + (n * 17 % 54)))
                        }
                    }.frame(height: 72)
                    Text(playing ? "Now playing" : "Paused").font(.callout)
                }.padding(24).glassEffect(.regular, in: .rect(cornerRadius: 24))
                HStack {
                    Button(playing ? "Pause" : "Play", systemImage: playing ? "pause.fill" : "play.fill") { playing.toggle() }
                        .buttonStyle(.glassProminent)
                    Button(favorite ? "Saved" : "Save", systemImage: favorite ? "heart.fill" : "heart") { favorite.toggle() }
                        .buttonStyle(.glass)
                    Spacer()
                    Text("SwiftUI · Liquid Glass").font(.caption).foregroundStyle(.secondary)
                }
            }.padding(32)
        }
    }
}
#Preview("Glass Studio") { makePreview() }
