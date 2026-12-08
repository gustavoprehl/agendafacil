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
| Ponto de injeção | Fronteira do repositório (`AppointmentRepository.add`) e da sessão SQLAlchemy (`Session.flush`) |
| Falha injetada | Três variantes: **(a)** `dependency_overrides` troca o repositório por um cujo `add` lança `PersistenceError`; **(b)** `mock.patch(Session.flush)` simula erro do driver (`OperationalError: disk I/O error`); **(c)** o `add` real grava a linha (flush) e **depois** a falha é lançada (escrita parcial) |
| Comportamento esperado | 503 `PERSISTENCE_ERROR`; nenhum registro gravado; horário continua livre |
| Comportamento observado | Nas três variantes: 503 com `{"error": {"code": "PERSISTENCE_ERROR", ...}}`, sem stack trace nem detalhes do banco no corpo; 0 registros na tabela; após remover a falha, o mesmo horário é agendado com 201. Na variante (b), o `translate_db_errors` converte o `OperationalError` em `PersistenceError`. Na (c), a linha já enviada ao banco é desfeita pelo rollback do `session_scope` (RN07). O erro aparece no log em nível `ERROR`, com `exc_info` e o `request_id` da requisição (também devolvido no header `X-Request-ID`) |
| Evidência | [`tests/fault_injection/test_fi01_create_persistence.py`](../tests/fault_injection/test_fi01_create_persistence.py) – 4 testes passando (`make fault`). Teste de mutação: trocar `session.rollback()` por `session.commit()` no `session_scope` faz 3 dos 4 testes falharem, o que mostra que eles de fato detectam a ausência de rollback |
| Melhorias propostas | 1) **Retry com backoff** para falhas transitórias (ex.: `database is locked` no SQLite), limitado a 2–3 tentativas; 2) header **`Retry-After`** na resposta 503 para orientar o cliente; 3) **idempotência** do `POST` (chave `Idempotency-Key`) para que um retry do cliente após falha não crie agendamento duplicado; 4) **métrica/alerta** de taxa de `PERSISTENCE_ERROR` para detectar degradação do banco |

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
