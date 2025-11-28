from datetime import datetime


def calculate_score(task, dependency_map):
    """
    Calculate priority score for a single task.
    dependency_map: dict[id] -> list of dependency ids
    """
    # 1) URGENCY (based on due_date)
    try:
        due = datetime.strptime(task.get("due_date"), "%Y-%m-%d")
        days_left = (due - datetime.now()).days

        if days_left < 0:
            urgency = 10          # past due
        elif days_left == 0:
            urgency = 9           # due today
        else:
            urgency = max(10 - days_left, 1)
    except Exception:
        # invalid or missing date → treat as low urgency
        urgency = 1

    # 2) IMPORTANCE (1–10)
    importance = task.get("importance", 1)
    try:
        importance = int(importance)
    except Exception:
        importance = 1

    # 3) EFFORT (lower hours = better score)
    hours = task.get("estimated_hours", 1)
    try:
        hours = max(int(hours), 0)
    except Exception:
        hours = 1

    effort_score = max(10 - hours, 1)

    # 4) DEPENDENCY WEIGHT (how many tasks depend on this one)
    this_id = task.get("id")
    blocking_count = 0
    for tid, deps in dependency_map.items():
        if this_id in deps:
            blocking_count += 1

    dependency_score = blocking_count * 2

    # Weighted total
    score = (
        urgency * 0.4
        + importance * 0.3
        + effort_score * 0.2
        + dependency_score * 0.1
    )

    return round(score, 2)


def detect_circular_dependencies(dependency_map):
    """
    Detect cycles in the dependency graph.

    dependency_map: dict[id] -> list of dependency ids
    Returns: list of cycles, each cycle is a list of task IDs.
    """
    WHITE, GRAY, BLACK = 0, 1, 2  # DFS colors
    color = {node: WHITE for node in dependency_map}
    stack = []
    cycles = []

    def dfs(node):
        color[node] = GRAY
        stack.append(node)

        for dep in dependency_map.get(node, []):
            # Ignore dependencies that don't exist as tasks
            if dep not in dependency_map:
                continue

            if color.get(dep, WHITE) == WHITE:
                dfs(dep)
            elif color.get(dep) == GRAY:
                # Found a cycle: slice stack from first occurrence of dep
                if dep in stack:
                    idx = stack.index(dep)
                    cycle = stack[idx:] + [dep]
                    if cycle not in cycles:
                        cycles.append(cycle)

        stack.pop()
        color[node] = BLACK

    for node in dependency_map:
        if color[node] == WHITE:
            dfs(node)

    return cycles