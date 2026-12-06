"""Reusable HTTP steps shared by every feature."""

from behave import then
from behave.runner import Context


@then("a resposta deve ter o status {status:d}")
def step_impl(context: Context, status: int) -> None:
    assert context.response is not None, "Nenhuma requisição foi feita"
    assert context.response.status_code == status, (
        f"Esperado {status}, recebido {context.response.status_code}: {context.response.text}"
    )


@then('o código de erro deve ser "{code}"')
def step_impl(context: Context, code: str) -> None:
    assert context.response.json()["error"]["code"] == code, context.response.text
