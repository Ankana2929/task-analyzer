from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from .scoring import calculate_score


class TaskAnalyzerTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.analyze_url = "/api/tasks/analyze/"
        self.suggest_url = "/api/tasks/suggest/"

    def test_calculate_score(self):
        """Test scoring logic produces a numeric score."""
        task = {
            "id": "1",
            "title": "Test Task",
            "due_date": "2025-12-30",
            "estimated_hours": 3,
            "importance": 8,
            "dependencies": []
        }
        dependency_map = {"1": []}

        score = calculate_score(task, dependency_map)

        self.assertTrue(isinstance(score, float) or isinstance(score, int))
        self.assertGreater(score, 0)

    def test_analyze_sorting(self):
        """Analyze API should return tasks sorted by score (highest first)."""

        payload = [
            {
                "id": "1",
                "title": "Urgent Task",
                "due_date": "2025-11-30",
                "estimated_hours": 1,
                "importance": 9,
                "dependencies": []
            },
            {
                "id": "2",
                "title": "Less Important Task",
                "due_date": "2025-12-30",
                "estimated_hours": 5,
                "importance": 3,
                "dependencies": []
            }
        ]

        response = self.client.post(
            self.analyze_url,
            payload,
            format="json"
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()

        # Task 1 should come before Task 2
        self.assertEqual(data[0]["id"], "1")
        self.assertEqual(data[1]["id"], "2")

    def test_circular_dependency(self):
        """API should detect and reject circular dependencies."""

        payload = [
            {
                "id": "1",
                "title": "Task A",
                "due_date": "2025-12-01",
                "estimated_hours": 2,
                "importance": 5,
                "dependencies": ["2"]
            },
            {
                "id": "2",
                "title": "Task B",
                "due_date": "2025-12-05",
                "estimated_hours": 3,
                "importance": 6,
                "dependencies": ["1"]
            }
        ]

        response = self.client.post(
            self.analyze_url,
            payload,
            format="json"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.json())
        self.assertIn("Circular dependency detected", response.json()["error"])