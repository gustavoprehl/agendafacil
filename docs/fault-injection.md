# Desafio 2 – Fault Injection

## Estratégia

As falhas são injetadas nas **fronteiras de infraestrutura**, sem alterar o código de produção:

- `app.dependency_overrides[get_appointment_repository]` troca o repositório real por um que falha;
- `unittest.mock.patch.object(SqlAlchemyAppointmentRepository, "<método>", side_effect=...)` faz um
  método específico falhar;
- um `Clock` ou repositório com latência artificial simula lentidão.

O que se espera da aplicação em qualquer falha:

1. resposta no formato padronizado, **sem stack trace**, com o `code` adequado;
2. **rollback**, sem nenhum dado gravado pela metade (RN07);
3. log de erro com `request_id`.

Testes em [`tests/fault_injection/`](../tests/fault_injection/). Para rodar: `make fault`.

## Cenários

<!-- Preencher uma seção por cenário (issues #17 e #18; FI-03 é opcional). -->

### FI-01 – Exceção na persistência ao criar agendamento (issue #17)

| Item | Descrição |
|---|---|
| Funcionalidade | RF02 – `POST /appointments` |
| Ponto de injeção | |
| Falha injetada | |
| Comportamento esperado | 503 `PERSISTENCE_ERROR`; nenhum registro gravado; horário continua livre |
| Comportamento observado | |
| Evidência | |
| Melhorias propostas | |

### FI-02 – Falha ao atualizar status no cancelamento (issue #18)

| Item | Descrição |
|---|---|
| Funcionalidade | RF04 – `PATCH /appointments/{id}/cancel` |
| Ponto de injeção | |
| Falha injetada | |
| Comportamento esperado | 503 `PERSISTENCE_ERROR`; agendamento continua `CONFIRMED` |
| Comportamento observado | |
| Evidência | |
| Melhorias propostas | |

### FI-03 – Timeout/latência na consulta de disponibilidade (opcional, ver #18)

| Item | Descrição |
|---|---|
| Funcionalidade | RF05 – `GET /appointments/availability` |
| Ponto de injeção | |
| Falha injetada | |
| Comportamento esperado | resposta controlada dentro do limite configurado |
| Comportamento observado | |
| Evidência | |
| Melhorias propostas | |

## Conclusões

<!-- O que os experimentos revelaram sobre a resiliência do sistema. -->
