from fastapi import FastAPI
from fastapi.testclient import TestClient

from agendafacil.api.dependencies import get_service_repository
from agendafacil.domain.exceptions import PersistenceError


def test_list_services_returns_seeded_catalog(client: TestClient) -> None:
    response = client.get("/services")

    assert response.status_code == 200
    assert response.json() == [
        {
            "id": 1,
            "name": "Corte de cabelo",
            "description": "Corte masculino ou feminino com finalização.",
            "price": 45.0,
            "duration_minutes": 30,
        },
        {
            "id": 2,
            "name": "Barba",
            "description": "Aparo e modelagem de barba com toalha quente.",
            "price": 30.0,
            "duration_minutes": 30,
        },
        {
            "id": 3,
            "name": "Manicure",
            "description": "Cutilagem, lixamento e esmaltação.",
            "price": 40.0,
            "duration_minutes": 60,
        },
        {
            "id": 4,
            "name": "Massagem",
            "description": "Massagem relaxante corporal.",
            "price": 120.0,
            "duration_minutes": 90,
        },
    ]


def test_restarting_the_app_does_not_duplicate_the_seed(app: FastAPI) -> None:
    with TestClient(app) as first:
        first.get("/services")
    with TestClient(app) as second:
        assert len(second.get("/services").json()) == 4


def test_list_services_returns_503_when_repository_fails(app: FastAPI, client: TestClient) -> None:
    class BrokenServiceRepository:
        def list_all(self) -> list[object]:
            raise PersistenceError()

    app.dependency_overrides[get_service_repository] = BrokenServiceRepository

    response = client.get("/services")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "PERSISTENCE_ERROR"
