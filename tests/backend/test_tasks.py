"""
Tests for tasks API endpoints.
"""
import pytest

import main


@pytest.fixture(autouse=True)
def clean_tasks():
    """Tasks live in a module-level list, so clear it around every test to keep tests independent."""
    main.tasks.clear()
    yield
    main.tasks.clear()


def make_task(client, **overrides):
    """Create a task with valid defaults and return the response."""
    payload = {"title": "Order sensors", "priority": "high", "dueDate": "2026-12-20"}
    payload.update(overrides)
    return client.post("/api/tasks", json=payload)


class TestTasksEndpoints:
    """Test suite for task-related endpoints."""

    def test_get_tasks_empty(self, client):
        """Test that the list starts empty."""
        response = client.get("/api/tasks")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_task(self, client):
        """Test creating a task returns 201 and the full task."""
        response = make_task(client)
        assert response.status_code == 201

        task = response.json()
        assert task["id"]
        assert task["title"] == "Order sensors"
        assert task["priority"] == "high"
        assert task["dueDate"] == "2026-12-20"
        assert task["status"] == "pending"

    def test_create_task_trims_title(self, client):
        """Test that surrounding whitespace is stripped from the title."""
        response = make_task(client, title="  Call supplier  ")
        assert response.status_code == 201
        assert response.json()["title"] == "Call supplier"

    def test_create_task_default_priority(self, client):
        """Test that priority defaults to medium when omitted."""
        response = client.post("/api/tasks", json={"title": "x", "dueDate": "2026-12-20"})
        assert response.status_code == 201
        assert response.json()["priority"] == "medium"

    def test_create_task_empty_title(self, client):
        """Test that a blank title is rejected."""
        response = make_task(client, title="   ")
        assert response.status_code == 400
        assert "title" in response.json()["detail"].lower()

    def test_create_task_invalid_priority(self, client):
        """Test that an unknown priority is rejected."""
        response = make_task(client, priority="urgent")
        assert response.status_code == 400
        assert "priority" in response.json()["detail"].lower()

    @pytest.mark.parametrize("bad_date", ["bad", "2026-13-01", "12/20/2026", ""])
    def test_create_task_invalid_due_date(self, client, bad_date):
        """Test that non-ISO or impossible dates are rejected."""
        response = make_task(client, dueDate=bad_date)
        assert response.status_code == 400
        assert "duedate" in response.json()["detail"].lower()

    def test_create_task_missing_fields(self, client):
        """Test that a missing required field fails Pydantic validation."""
        response = client.post("/api/tasks", json={"title": "No date"})
        assert response.status_code == 422

    def test_get_tasks_newest_first(self, client):
        """Test that the list is ordered newest first."""
        make_task(client, title="first")
        make_task(client, title="second")

        titles = [t["title"] for t in client.get("/api/tasks").json()]
        assert titles == ["second", "first"]

    def test_task_ids_are_unique(self, client):
        """Test that each created task gets a distinct id."""
        id_a = make_task(client).json()["id"]
        id_b = make_task(client).json()["id"]
        assert id_a != id_b

    def test_task_id_not_reused_after_delete(self, client):
        """Test that deleting the newest task does not free its id for reuse."""
        deleted_id = make_task(client).json()["id"]
        client.delete(f"/api/tasks/{deleted_id}")

        new_id = make_task(client).json()["id"]
        assert new_id != deleted_id

    def test_delete_task(self, client):
        """Test deleting a task removes only that task."""
        keep_id = make_task(client, title="keep").json()["id"]
        drop_id = make_task(client, title="drop").json()["id"]

        response = client.delete(f"/api/tasks/{drop_id}")
        assert response.status_code == 200

        remaining = [t["id"] for t in client.get("/api/tasks").json()]
        assert remaining == [keep_id]

    def test_delete_nonexistent_task(self, client):
        """Test deleting a task that doesn't exist."""
        response = client.delete("/api/tasks/nonexistent-task-999")
        assert response.status_code == 404

        data = response.json()
        assert "detail" in data
        assert "not found" in data["detail"].lower()

    def test_delete_task_twice(self, client):
        """Test that a second delete of the same id returns 404."""
        task_id = make_task(client).json()["id"]
        assert client.delete(f"/api/tasks/{task_id}").status_code == 200
        assert client.delete(f"/api/tasks/{task_id}").status_code == 404
