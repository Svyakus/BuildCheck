import shutil
import pytest

from app import storage

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["name"] == "BuildCheck"


def test_get_components():
    response = client.get("/components")
    assert response.status_code == 200
    assert len(response.json()) == 18


def test_get_component():
    response = client.get("/components/1")
    assert response.status_code == 200
    assert response.json()["id"] == 1


def test_component_not_found():
    response = client.get("/components/99999")
    assert response.status_code == 404


def test_filter_components():
    response = client.get(
        "/components",
        params={"category": "cpu"}
    )
    assert response.status_code == 200
    assert len(response.json()) == 3

    for component in response.json():
        assert component["category"] == "cpu"


def test_get_builds():
    response = client.get("/builds")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_compatible_build():
    response = client.post(
        "/builds/check",
        json={
            "component_ids": [1, 4, 7, 11, 12, 15, 17]
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["compatible"] is True
    assert data["errors"] == []
    assert data["total_price"] == 59500
    assert data["total_power"] == 247
    assert data["recommended_psu"] == 350


def test_incompatible_socket():
    response = client.post(
        "/builds/check",
        json={
            "component_ids": [2, 4, 7, 11, 12, 15, 17]
        }
    )

    assert response.status_code == 200
    assert response.json()["compatible"] is False
    assert len(response.json()["errors"]) > 0


def test_incompatible_ram():
    response = client.post(
        "/builds/check",
        json={
            "component_ids": [1, 4, 8, 11, 12, 15, 17]
        }
    )

    assert response.status_code == 200
    assert response.json()["compatible"] is False


def test_incomplete_build():
    response = client.post(
        "/builds/check",
        json={"component_ids": [1, 4]}
    )

    assert response.status_code == 200
    assert response.json()["compatible"] is False


def test_recommendation():
    response = client.post(
        "/builds/recommend",
        json={"budget": 60000}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_price"] <= 60000
    assert len(data["components"]) == 7
    assert data["remaining_budget"] >= 0


def test_small_budget():
    response = client.post(
        "/builds/recommend",
        json={"budget": 10000}
    )

    assert response.status_code == 404


def test_invalid_budget():
    response = client.post(
        "/builds/recommend",
        json={"budget": -5000}
    )

    assert response.status_code == 422


def test_statistics():
    response = client.get("/analytics/stats")

    assert response.status_code == 200

    data = response.json()

    assert data["total_components"] == 18
    assert len(data["categories"]) == 7
    assert data["min_price"] == 3000
    assert data["max_price"] == 60000
    assert data["average_price"] == 13388.89

@pytest.fixture
def isolated_storage(tmp_path, monkeypatch):
    components_file = tmp_path / "components.csv"
    builds_file = tmp_path / "builds.csv"

    shutil.copyfile(
        storage.COMPONENTS_FILE,
        components_file
    )

    shutil.copyfile(
        storage.BUILDS_FILE,
        builds_file
    )

    monkeypatch.setattr(
        storage, "COMPONENTS_FILE", components_file
    )

    monkeypatch.setattr(
        storage, "BUILDS_FILE", builds_file
    )


def test_component_crud(isolated_storage):
    component = {
        "name": "Test CPU",
        "category": "cpu",
        "price": 10000,
        "power": 65,
        "socket": "AM4"
    }

    response = client.post(
        "/components", json=component
    )
    assert response.status_code == 201

    component_id = response.json()["id"]

    response = client.get(
        f"/components/{component_id}"
    )
    assert response.status_code == 200

    component["price"] = 12000

    response = client.put(
        f"/components/{component_id}",
        json=component
    )
    assert response.status_code == 200
    assert response.json()["price"] == 12000

    response = client.delete(
        f"/components/{component_id}"
    )
    assert response.status_code == 200

    response = client.get(
        f"/components/{component_id}"
    )
    assert response.status_code == 404


def test_build_crud(isolated_storage):
    build = {
        "name": "Test Build",
        "component_ids": [1, 4, 7, 11, 12, 15, 17]
    }

    response = client.post("/builds", json=build)
    assert response.status_code == 201

    build_id = response.json()["id"]

    response = client.get(f"/builds/{build_id}")
    assert response.status_code == 200

    build["name"] = "Updated Build"
    build["component_ids"] = [1, 4, 7, 9, 12, 15, 17]

    response = client.put(
        f"/builds/{build_id}",
        json=build
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Updated Build"

    response = client.delete(f"/builds/{build_id}")
    assert response.status_code == 200

    response = client.get(f"/builds/{build_id}")
    assert response.status_code == 404


def test_component_delete_protection(isolated_storage):
    response = client.post(
        "/builds",
        json={
            "name": "Protected Build",
            "component_ids": [1, 4, 7, 11, 12, 15, 17]
        }
    )

    assert response.status_code == 201

    response = client.delete("/components/1")
    assert response.status_code == 409
