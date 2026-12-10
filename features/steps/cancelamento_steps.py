"""Steps for features/cancelamento.feature (RF04 – RN05, RN06).

The appointment to cancel is created by the shared step in agendamento_steps.py, which stores its
id in ``context.appointment_id``.
"""

from behave import given, when
from behave.runner import Context


def _cancel(context: Context, appointment_id: int):
    return context.client.patch(f"/appointments/{appointment_id}/cancel")


@given("esse agendamento foi cancelado")
def step_impl(context: Context) -> None:
    response = _cancel(context, context.appointment_id)
    assert response.status_code == 200, f"Pré-condição falhou: {response.text}"
    assert response.json()["status"] == "CANCELLED", response.text


@when("eu cancelo esse agendamento")
def step_impl(context: Context) -> None:
    context.response = _cancel(context, context.appointment_id)


@when("eu cancelo o agendamento de id {appointment_id:d}")
def step_impl(context: Context, appointment_id: int) -> None:
    context.response = _cancel(context, appointment_id)
