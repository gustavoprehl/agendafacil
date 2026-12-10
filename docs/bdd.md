# Desafio 1 – BDD

## Ferramenta e organização

- **behave**, com features em português (`# language: pt`: Funcionalidade, Cenário, Dado, Quando, Então, E).
- [`features/environment.py`](../features/environment.py) cria, **para cada cenário**:
  - uma app nova (`create_app`) com SQLite **em memória**, sem estado compartilhado entre cenários;
  - um `FixedClock` em 15/01/2026 09:00 (America/Sao_Paulo), para que RN03 seja determinística;
  - um `TestClient` que executa o lifespan (schema e seed dos serviços).
- Steps reutilizáveis (status HTTP, código de erro) em [`features/steps/common_steps.py`](../features/steps/common_steps.py).
- O step "Dado que existe um agendamento confirmado..." guarda o id criado em `context.appointment_id`,
  que os steps de [`cancelamento_steps.py`](../features/steps/cancelamento_steps.py) usam para cancelar
  "esse agendamento" sem expor ids nos cenários.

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
| `cancelamento.feature` | Cancelar agendamento libera o horário (novo agendamento no mesmo horário é aceito) | regra de negócio | RN05, RN06 | #15 | ✅ |
| `cancelamento.feature` | Impedir cancelamento de agendamento já cancelado | falha | RN05 | #15 | ✅ |
| `cancelamento.feature` | Impedir cancelamento de agendamento inexistente | falha | RN05 | #15 | ✅ |

## Resultado

Execução local de 10/12/2026 (Python 3.12.10, behave 1.3.3):

```
3 features passed, 0 failed, 0 skipped
10 scenarios passed, 0 failed, 0 skipped
59 steps passed, 0 failed, 0 skipped
```

## Evidências

| Arquivo | Conteúdo |
|---|---|
| [`evidencias/bdd.txt`](evidencias/bdd.txt) | Saída completa da execução (`behave --format plain`), passo a passo |
| [`evidencias/behave/`](evidencias/behave/) | Relatório JUnit por feature (`behave --junit`) |
| [`evidencias/bdd-cancelamento.png`](evidencias/bdd-cancelamento.png) | Print da execução de `cancelamento.feature` (issue #15) |

Para regenerar:

```bash
behave --format plain --no-timings --junit --junit-directory docs/evidencias/behave > docs/evidencias/bdd.txt
```

O CI também publica o relatório JUnit a cada execução, como artefato `test-reports`.
