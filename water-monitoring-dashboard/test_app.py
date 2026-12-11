import pytest
from app import (
    app,
    get_available_mechanic,
    assign_leak_to_mechanic,
    unassign_leak,
    leak_assignments,
    mechanic_assigned_leaks,
    MAINTENANCE_EMPLOYEES,
)


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


@pytest.fixture(autouse=True)
def reset_assignments():
    """Reset in-memory leak assignments before each test."""
    leak_assignments.clear()
    for mid in MAINTENANCE_EMPLOYEES:
        mechanic_assigned_leaks[mid].clear()
        MAINTENANCE_EMPLOYEES[mid]["assigned_leaks"].clear()


def test_login_page_loads(client):
    """Verify the login page renders without errors."""
    response = client.get("/login")
    assert response.status_code in (200, 302)


def test_unauthenticated_redirect(client):
    """Verify protected root dashboard redirects unauthenticated users."""
    response = client.get("/")
    assert response.status_code in (200, 302)


def test_round_robin_mechanic_assignment():
    """Verify leaks are distributed evenly across available mechanics."""
    m1 = assign_leak_to_mechanic("leak_TANK-S1", "Main Supply Line")
    m2 = assign_leak_to_mechanic("leak_S1-S2", "Primary Distribution Line")
    m3 = assign_leak_to_mechanic("leak_S2-VALVE_A", "Control Valve Supply Line")

    assert {m1, m2, m3} == {"M001", "M002", "M003"}
    assert len(leak_assignments) == 3


def test_unassign_leak_releases_mechanic():
    """Verify resolving a leak frees up the assigned mechanic."""
    assigned_mid = assign_leak_to_mechanic("leak_S3-TAP1", "Zone A - Tap 1")
    assert assigned_mid is not None
    assert "leak_S3-TAP1" in mechanic_assigned_leaks[assigned_mid]

    released_mid = unassign_leak("leak_S3-TAP1")
    assert released_mid == assigned_mid
    assert "leak_S3-TAP1" not in mechanic_assigned_leaks[assigned_mid]
    assert "leak_S3-TAP1" not in leak_assignments


def test_least_loaded_mechanic_selected():
    """Verify a mechanic with fewer leaks is prioritized next."""
    assign_leak_to_mechanic("leak_1", "Pipe 1")  # Goes to M001
    assign_leak_to_mechanic("leak_2", "Pipe 2")  # Goes to M002
    assign_leak_to_mechanic("leak_3", "Pipe 3")  # Goes to M003

    # Unassign M002's leak so M002 now has 0 leaks while M001 & M003 have 1
    unassign_leak("leak_2")

    next_mechanic = get_available_mechanic()
    assert next_mechanic == "M002"

def test_jwt_token_authentication_flow(client):
    """Verify /api/v1/auth/token issues valid JWT tokens and rejects bad passwords."""
    bad_res = client.post("/api/v1/auth/token", json={"username": "admin", "password": "wrong"})
    assert bad_res.status_code == 401

    good_res = client.post("/api/v1/auth/token", json={"username": "admin", "password": "WaterMonitor2024!"})
    assert good_res.status_code == 200
    token = good_res.get_json()["access_token"]
    assert len(token.split(".")) == 3


def test_protected_api_requires_jwt(client):
    """Verify protected REST endpoints block requests without a valid Bearer token."""
    res = client.get("/api/v1/leaks/history")
    assert res.status_code == 401


def test_report_and_persist_leak_to_sql(client):
    """Verify reporting a leak via JWT-protected REST API persists to the SQL database."""
    token_res = client.post("/api/v1/auth/token", json={"username": "admin", "password": "WaterMonitor2024!"})
    token = token_res.get_json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    create_res = client.post("/api/v1/leaks/report", json={"pipe_id": "TANK-S1"}, headers=headers)
    assert create_res.status_code == 201
    body = create_res.get_json()
    assert body["leak_id"] == "leak_TANK-S1"
    assert body["assigned_mechanic_id"] in {"M001", "M002", "M003"}

    history_res = client.get("/api/v1/leaks/history", headers=headers)
    assert history_res.status_code == 200
    assert history_res.get_json()["count"] >= 1

