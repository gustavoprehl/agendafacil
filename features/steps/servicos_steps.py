"""Steps for features/consultar_servicos.feature (RF01)."""

from behave import given, then, when
from behave.runner import Context


@given("que o sistema possui os serviços padrão cadastrados")
def step_impl(context: Context) -> None:
    # The seed runs on app startup (environment.before_scenario); just confirm it did.
    assert context.app.state.settings.seed_on_startup


@when("eu consulto a lista de serviços")
def step_impl(context: Context) -> None:
    context.response = context.client.get("/services")


@then("devem ser retornados {quantidade:d} serviços")
def step_impl(context: Context, quantidade: int) -> None:
    assert len(context.response.json()) == quantidade, context.response.text


@then("a lista deve conter os serviços:")
def step_impl(context: Context) -> None:
    returned = {s["name"]: (s["duration_minutes"], s["price"]) for s in context.response.json()}
    for row in context.table:
        expected = (int(row["duração"]), float(row["preço"]))
        assert returned.get(row["nome"]) == expected, (
            f"{row['nome']}: esperado {expected}, recebido {returned.get(row['nome'])}"
        )
