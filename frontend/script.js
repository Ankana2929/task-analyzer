let localTasks = []; // tasks added via form

// Helper: show status messages
function setStatus(msg, isError = false) {
    const el = document.getElementById("status");
    el.textContent = msg;
    el.style.color = isError ? "red" : "#555";
}

// Helper: read payload (JSON textarea OR localTasks)
function getPayload() {
    const jsonText = document.getElementById("jsonInput").value.trim();

    if (jsonText) {
        try {
            const data = JSON.parse(jsonText);
            if (!Array.isArray(data)) {
                throw new Error("JSON must be an array of tasks.");
            }
            return data;
        } catch (e) {
            setStatus("Invalid JSON: " + e.message, true);
            throw e;
        }
    }

    if (localTasks.length === 0) {
        setStatus("No tasks found. Add a task or paste JSON.", true);
        throw new Error("No tasks");
    }

    return localTasks;
}

// Helper: choose CSS class for priority level
function getPriorityClass(score) {
    if (score >= 7) return { cardClass: "task high", badgeClass: "badge badge-high", label: "High" };
    if (score >= 4) return { cardClass: "task medium", badgeClass: "badge badge-medium", label: "Medium" };
    return { cardClass: "task low", badgeClass: "badge badge-low", label: "Low" };
}

// Render tasks
function renderResults(data) {
    const container = document.getElementById("results");
    container.innerHTML = "";

    if (!Array.isArray(data) || data.length === 0) {
        container.innerHTML = "<p>No tasks to display.</p>";
        return;
    }

    data.forEach(task => {
        const score = task.score ?? 0;
        const classes = getPriorityClass(score);

        const div = document.createElement("div");
        div.className = classes.cardClass;

        div.innerHTML = `
            <div class="task-header">
                <span class="task-title">${task.title}</span>
                <span class="${classes.badgeClass}">${classes.label}</span>
            </div>
            <div class="task-body">
                <div><strong>Score:</strong> ${score}</div>
                <div><strong>Due:</strong> ${task.due_date}</div>
                <div><strong>Importance:</strong> ${task.importance}</div>
                <div><strong>Estimated Hours:</strong> ${task.estimated_hours}</div>
                <div><strong>Reason:</strong> ${task.reason ?? "-"}</div>
            </div>
        `;

        container.appendChild(div);
    });
}

// Apply sorting strategy (client-side)
function applyStrategy(data) {
    const strategy = document.getElementById("strategy").value;
    const copy = [...data];

    if (strategy === "fastest") {
        copy.sort((a, b) => (a.estimated_hours ?? 0) - (b.estimated_hours ?? 0));
    } else if (strategy === "impact") {
        copy.sort((a, b) => (b.importance ?? 0) - (a.importance ?? 0));
    } else if (strategy === "deadline") {
        copy.sort((a, b) => new Date(a.due_date) - new Date(b.due_date));
    }
    // "smart" → keep backend order, which is already sorted by score.

    return copy;
}

// Event: Add Task button
document.getElementById("addTask").addEventListener("click", () => {
    const title = document.getElementById("title").value.trim();
    const due = document.getElementById("due_date").value;
    const hours = document.getElementById("hours").value;
    const importance = document.getElementById("importance").value;
    const depsText = document.getElementById("dependencies").value.trim();

    if (!title || !due || !hours || !importance) {
        setStatus("Please fill all required fields for the task.", true);
        return;
    }

    const task = {
        id: (localTasks.length + 1).toString(),
        title,
        due_date: due,
        estimated_hours: Number(hours),
        importance: Number(importance),
        dependencies: depsText ? depsText.split(",").map(x => x.trim()).filter(Boolean) : []
    };

    localTasks.push(task);
    setStatus(`Task "${title}" added locally.`, false);

    // Optionally clear inputs
    document.getElementById("title").value = "";
    document.getElementById("hours").value = "";
    document.getElementById("importance").value = "";
    document.getElementById("dependencies").value = "";
});

// Event: Analyze button
document.getElementById("analyze").addEventListener("click", async () => {
    let payload;
    try {
        payload = getPayload();
    } catch {
        return;
    }

    setStatus("Analyzing tasks...", false);

    try {
        const res = await fetch("http://127.0.0.1:8000/api/tasks/analyze/", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });

        const data = await res.json();

        if (!res.ok) {
            setStatus(data.error || "Error analyzing tasks.", true);
            return;
        }

        const finalData = applyStrategy(data);
        renderResults(finalData);
        setStatus("Analysis complete.", false);
    } catch (err) {
        setStatus("Failed to reach backend. Is the server running?", true);
    }
});

// Event: Suggest button
document.getElementById("suggest").addEventListener("click", async () => {
    let payload;
    try {
        payload = getPayload();
    } catch {
        return;
    }

    setStatus("Fetching suggestions...", false);

    try {
        const res = await fetch("http://127.0.0.1:8000/api/tasks/suggest/", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });

        const data = await res.json();

        if (!res.ok) {
            setStatus(data.error || "Error suggesting tasks.", true);
            return;
        }

        const finalData = applyStrategy(data);
        renderResults(finalData);
        setStatus("Suggestions ready.", false);
    } catch (err) {
        setStatus("Failed to reach backend. Is the server running?", true);
    }
});
// Clear all tasks, JSON, and results
document.getElementById("clearAll").addEventListener("click", () => {
    localTasks = [];
    document.getElementById("jsonInput").value = "";
    document.getElementById("results").innerHTML = "";
    setStatus("All tasks cleared.", false);
});