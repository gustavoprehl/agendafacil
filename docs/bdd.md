# Desafio 1 – BDD

## Ferramenta e organização

- **behave**, com features em português (`# language: pt`: Funcionalidade, Cenário, Dado, Quando, Então, E).
- [`features/environment.py`](../features/environment.py) cria, **para cada cenário**:
  - uma app nova (`create_app`) com SQLite **em memória**, sem estado compartilhado entre cenários;
  - um `FixedClock` em 15/01/2026 09:00 (America/Sao_Paulo), para que RN03 seja determinística;
  - um `TestClient` que executa o lifespan (schema e seed dos serviços).
- Steps reutilizáveis (status HTTP, código de erro) em [`features/steps/common_steps.py`](../features/steps/common_steps.py).

## Como executar

```bash
make bdd          # ou: behave
behave --junit --junit-directory reports/behave   # gera o relatório JUnit (como no CI)
```

## Cenários

| Feature | Cenário | Tipo | Regra | Issue | Status |
|---|---|---|---|---|---|
| `consultar_servicos.feature` | Listar os serviços cadastrados | sucesso (configuração do behave) | RF01 | #11 | ✅ |
| `agendamento.feature` | Agendamento realizado com sucesso | sucesso | RF02, RN07 | #12 | ✅ |
| `agendamento.feature` | Impedir agendamento em horário ocupado (Esquema: mesmo horário, sobreposição parcial, horário contido) | regra de negócio | RN04 | #12 | ✅ |
| `agendamento.feature` | Permitir agendamento logo após outro (intervalos encostados) | regra de negócio (limite) | RN04 | #12 | ✅ |
| `agendamento.feature` | Rejeitar agendamento em data passada | falha | RN03 | #12 | ✅ |
| `cancelamento.feature` | Cancelar agendamento libera o horário | regra de negócio | RN05, RN06 | #15 | ⏳ |

## Evidências

Relatórios e prints em [`docs/evidencias/`](evidencias/) (issue #15). O CI publica o relatório JUnit
como artefato `test-reports`.
