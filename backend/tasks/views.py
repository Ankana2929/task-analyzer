from datetime import datetime

from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .serializers import TaskSerializer
from .scoring import calculate_score, detect_circular_dependencies


def validate_common_rules(tasks):
    """
    Extra validations that are not covered by the serializer.
    Raises Response (400) if something is wrong.
    """
    # 1) Empty list
    if not tasks:
        return Response(
            {"error": "Task list cannot be empty."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # 2) Duplicate IDs
    ids = [t["id"] for t in tasks]
    if len(ids) != len(set(ids)):
        return Response(
            {"error": "Duplicate task IDs found."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # 3) Check date format for each task
    for t in tasks:
        try:
            datetime.strptime(t["due_date"], "%Y-%m-%d")
        except ValueError:
            return Response(
                {
                    "error": f"Invalid date format for task '{t['id']}'. "
                             "Use 'YYYY-MM-DD'."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

    return None  # means: all good


def build_dependency_map(tasks):
    """
    Build dependency map and validate dependency references.
    """
    dependency_map = {t["id"]: t.get("dependencies", []) for t in tasks}
    all_ids = set(dependency_map.keys())

    # Check: dependency points to unknown task
    for task_id, deps in dependency_map.items():
        for dep in deps:
            if dep not in all_ids:
                return None, Response(
                    {
                        "error": (
                            f"Task '{task_id}' depends on unknown task '{dep}'."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

    return dependency_map, None


@api_view(['POST'])
def analyze_tasks(request):
    """
    Accepts a list of tasks and returns them sorted by priority score.
    """
    serializer = TaskSerializer(data=request.data, many=True)
    serializer.is_valid(raise_exception=True)
    tasks = serializer.validated_data

    # extra validations
    error_response = validate_common_rules(tasks)
    if error_response is not None:
        return error_response

    dependency_map, error_response = build_dependency_map(tasks)
    if error_response is not None:
        return error_response

    # detect circular dependencies
    cycles = detect_circular_dependencies(dependency_map)
    if cycles:
        return Response(
            {"error": "Circular dependency detected", "cycles": cycles},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # calculate scores
    for task in tasks:
        task["score"] = calculate_score(task, dependency_map)

    # sort by score (highest first)
    tasks = sorted(tasks, key=lambda x: x["score"], reverse=True)
    return Response(tasks)


@api_view(['POST'])
def suggest_tasks(request):
    """
    Returns top 3 tasks with scores and explanations.
    """
    serializer = TaskSerializer(data=request.data, many=True)
    serializer.is_valid(raise_exception=True)
    tasks = serializer.validated_data

    # extra validations
    error_response = validate_common_rules(tasks)
    if error_response is not None:
        return error_response

    dependency_map, error_response = build_dependency_map(tasks)
    if error_response is not None:
        return error_response

    # detect circular dependencies
    cycles = detect_circular_dependencies(dependency_map)
    if cycles:
        return Response(
            {"error": "Circular dependency detected", "cycles": cycles},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # calculate scores
    for task in tasks:
        task["score"] = calculate_score(task, dependency_map)

    # sort and take top 3
    tasks = sorted(tasks, key=lambda x: x["score"], reverse=True)
    top_3 = tasks[:3]

    # add explanations
    for t in top_3:
        reasons = []
        if t["importance"] >= 8:
            reasons.append("High importance")
        if t["estimated_hours"] <= 3:
            reasons.append("Low effort (quick to finish)")
        if len(t.get("dependencies", [])) > 0:
            reasons.append("Has dependent tasks (blocks others)")
        if not reasons:
            reasons.append("Balanced priority")
        t["reason"] = ", ".join(reasons)

    return Response(top_3)