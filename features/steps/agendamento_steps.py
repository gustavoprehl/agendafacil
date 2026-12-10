"""Steps for features/agendamento.feature (RF02 – RN03, RN04, RN07).

Black-box: everything goes through the HTTP API; "nothing persisted" is checked with RF03
(GET /appointments) instead of reading the database.
"""

from datetime import datetime

from behave import given, then, when
from behave.runner import Context


def _service_id(context: Context, name: str) -> int:
    services = {s["name"]: s["id"] for s in context.client.get("/services").json()}
    assert name in services, f"Serviço '{name}' não cadastrado. Disponíveis: {sorted(services)}"
    return services[name]


def _book(context: Context, service: str, customer: str, day: str, hour: str):
    start_at = datetime.fromisoformat(f"{day}T{hour}").replace(tzinfo=context.tz)
    return context.client.post(
        "/appointments",
        json={
            "customer_name": customer,
            "customer_contact": f"{customer.split()[0].lower()}@example.com",
            "service_id": _service_id(context, service),
            "start_at": start_at.isoformat(),
        },
    )


@given('que existe um agendamento confirmado de "{servico}" em "{data}" às "{hora}"')
def step_impl(context: Context, servico: str, data: str, hora: str) -> None:
    response = _book(context, servico, "Cliente Existente", data, hora)
    assert response.status_code == 201, f"Pré-condição falhou: {response.text}"
    assert response.json()["status"] == "CONFIRMED", response.text
    context.appointment_id = response.json()["id"]  # used by cancelamento.feature


@when('eu agendo "{servico}" para "{cliente}" em "{data}" às "{hora}"')
def step_impl(context: Context, servico: str, cliente: str, data: str, hora: str) -> None:
    context.response = _book(context, servico, cliente, data, hora)


@then('o agendamento deve estar com o status "{status}"')
def step_impl(context: Context, status: str) -> None:
    assert context.response.json()["status"] == status, context.response.text


@then('o agendamento deve terminar às "{hora}"')
def step_impl(context: Context, hora: str) -> None:
    end_at = datetime.fromisoformat(context.response.json()["end_at"]).astimezone(context.tz)
    assert end_at.strftime("%H:%M") == hora, f"Esperado {hora}, recebido {end_at.isoformat()}"


@then("deve existir {quantidade:d} agendamento cadastrado")
@then("deve existir {quantidade:d} agendamentos cadastrados")
def step_impl(context: Context, quantidade: int) -> None:
    appointments = context.client.get("/appointments").json()
    assert len(appointments) == quantidade, f"Esperado {quantidade}, recebido {appointments}"


@then("não deve existir nenhum agendamento cadastrado")
def step_impl(context: Context) -> None:
    appointments = context.client.get("/appointments").json()
    assert appointments == [], f"Nada deveria ter sido persistido, mas há: {appointments}"
