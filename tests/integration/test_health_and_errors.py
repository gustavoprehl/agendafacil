from fastapi import FastAPI
from fastapi.testclient import TestClient

from agendafacil.api.dependencies import get_database
from agendafacil.domain.exceptions import PersistenceError


class UnavailableDatabase:
    def is_available(self) -> bool:
        return False


def test_health_ok(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "0.1.0", "database": "ok"}


def test_health_reports_database_down(app: FastAPI, client: TestClient) -> None:
    app.dependency_overrides[get_database] = UnavailableDatabase
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json()["database"] == "unavailable"


def test_request_id_is_generated_and_echoed(client: TestClient) -> None:
    assert client.get("/health").headers["X-Request-ID"]
    echoed = client.get("/health", headers={"X-Request-ID": "req-42"})
    assert echoed.headers["X-Request-ID"] == "req-42"


def test_unknown_route_uses_standard_error_format(client: TestClient) -> None:
    response = client.get("/does-not-exist")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_validation_error_format(client: TestClient) -> None:
    response = client.get("/appointments/availability", params={"service_id": 0, "date": "x"})
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert {d["field"] for d in error["details"]} == {"query.service_id", "query.date"}


def test_infrastructure_error_returns_503_without_traceback(app: FastAPI) -> None:
    @app.get("/_boom-db")
    def boom_db() -> None:
        raise PersistenceError()

    with TestClient(app) as client:
        response = client.get("/_boom-db")
    assert response.status_code == 503
    assert response.json() == {
        "error": {"code": "PERSISTENCE_ERROR", "message": PersistenceError.default_message}
    }


def test_unexpected_error_returns_500_without_traceback(app: FastAPI) -> None:
    @app.get("/_boom")
    def boom() -> None:
        raise RuntimeError("secret internal detail")

    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/_boom")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_ERROR"
    assert "secret" not in response.text
    assert "Traceback" not in response.text
