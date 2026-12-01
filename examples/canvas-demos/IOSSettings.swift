import SwiftUI

@MainActor func makePreview() -> some View { SettingsDemo() }
private struct SettingsDemo: View {
    @State private var notifications = true
    @State private var offline = false
    @State private var quality = 0.65
    var body: some View {
        NavigationStack {
            Form {
                Section {
                    HStack(spacing: 16) {
                        Image(systemName: "person.crop.circle.fill").font(.system(size: 52)).foregroundStyle(.indigo)
                        VStack(alignment: .leading) {
                            Text("Alex").font(.title2.bold())
                            Text("Personal workspace").foregroundStyle(.secondary)
                        }
                    }.padding(.vertical, 12)
                }
                Section("Preferences") {
                    Toggle("Notifications", systemImage: "bell", isOn: $notifications)
                    Toggle("Download for offline", systemImage: "arrow.down.circle", isOn: $offline)
                    VStack(alignment: .leading) {
                        Text("Audio quality")
                        Slider(value: $quality)
                        Text("\(Int(quality * 100))%").font(.caption).foregroundStyle(.secondary)
                    }
                }
                Section("Appearance") {
                    Label("Follows the canvas environment", systemImage: "circle.lefthalf.filled")
                    Text("System surfaces and semantic text adapt to Light and Dark.").font(.caption).foregroundStyle(.secondary)
                }
            }.navigationTitle("Settings")
        }.tint(.indigo)
    }
}
#Preview("Settings · iOS") { makePreview() }
