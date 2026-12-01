import SwiftUI

@MainActor func makePreview() -> some View { TasksDemo() }
private struct TasksDemo: View {
    @State private var done: Set<String> = []
    @State private var filter = "Today"
    private let tasks = ["Sketch the next idea", "Test light and dark", "Ship something useful"]
    var body: some View {
        NavigationStack {
            List {
                Section {
                    VStack(alignment: .leading, spacing: 8) {
                        Text("Make room for focus").font(.title2.bold())
                        Text("\(done.count) of \(tasks.count) tasks complete").foregroundStyle(.secondary)
                        ProgressView(value: Double(done.count), total: Double(tasks.count))
                    }.padding(.vertical, 12)
                }
                Section("Your next steps") {
                    ForEach(tasks, id: \.self) { task in
                        Button {
                            if done.contains(task) { done.remove(task) } else { done.insert(task) }
                        } label: {
                            Label(task, systemImage: done.contains(task) ? "checkmark.circle.fill" : "circle")
                                .foregroundStyle(done.contains(task) ? .secondary : .primary)
                        }.accessibilityLabel("\(task), \(done.contains(task) ? "complete" : "incomplete")")
                    }
                }
                Section {
                    Picker("Schedule", selection: $filter) {
                        Text("Today").tag("Today")
                        Text("This week").tag("This week")
                    }.pickerStyle(.segmented)
                }
            }
            .navigationTitle("Focus")
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Button("Reset", systemImage: "arrow.counterclockwise") { done.removeAll() }
                }
            }
        }.tint(.indigo)
    }
}
#Preview("Focus · iOS") { makePreview() }
