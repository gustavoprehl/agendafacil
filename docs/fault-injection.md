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
| Ponto de injeção | Fronteira do repositório (`AppointmentRepository.update_status`), sessão SQLAlchemy (`Session.flush`) e fim da transação (`Session.commit`) |
| Falha injetada | O agendamento é criado **antes** da falha; o cancelamento roda com ela ativa. Quatro variantes: **(a)** `dependency_overrides` troca o repositório por um cujo `update_status` lança `PersistenceError` (o `add` continua real); **(b)** `mock.patch(Session.flush)` simula erro do driver (`OperationalError: disk I/O error`); **(c)** o `update_status` real grava `CANCELLED` (flush) e **depois** a falha é lançada (escrita parcial); **(d)** o **commit** da transação falha uma vez (`OperationalError: database is locked`) |
| Comportamento esperado | 503 `PERSISTENCE_ERROR`; agendamento continua `CONFIRMED`; horário continua ocupado (novo agendamento no mesmo horário → 409 `SLOT_UNAVAILABLE`); sem a falha, o cancelamento funciona e libera o horário |
| Comportamento observado | **Antes da correção**, as variantes (a), (b) e (c) já se comportavam como esperado, mas a **(d) revelou dois defeitos**: 1) o commit da transação rodava **depois** de a resposta ser enviada (dependência com `yield` no escopo padrão `"request"` do FastAPI), então o cliente recebia **200 `CANCELLED`** mesmo com o commit falhando; 2) o `except SQLAlchemyError` do `session_scope` chamava `session.commit()` em vez de `session.rollback()`, então a segunda tentativa de commit **gravava o cancelamento** mesmo assim. O mesmo valia para a criação (201 com commit falho). **Depois da correção** (`Depends(get_session, scope="function")` e `rollback()`), as quatro variantes respondem 503 sem stack trace nem detalhes do banco, o agendamento segue `CONFIRMED`, o horário segue ocupado e, removida a falha, o cancelamento responde 200 e o horário volta a ficar livre (RN06). O erro é logado em `ERROR` com `exc_info` e o `request_id` (devolvido no header `X-Request-ID`) |
| Evidência | [`tests/fault_injection/test_fi02_cancel_persistence.py`](../tests/fault_injection/test_fi02_cancel_persistence.py) – 5 testes passando (`make fault`; saída em [`evidencias/fault-injection.txt`](evidencias/fault-injection.txt)). Teste de mutação: desfazer **qualquer uma** das duas correções faz `test_fi02_commit_failure_is_rolled_back` falhar |
| Melhorias propostas | 1) **Cancelamento idempotente**: como nada muda em caso de falha, o cliente pode repetir o `PATCH` com segurança; documentar isso e devolver `Retry-After` no 503; 2) **retry com backoff** no servidor para erros transitórios (`database is locked`); 3) teste de **falha no commit** também na criação (FI-01), já que o defeito do escopo afetava todas as rotas de escrita; 4) **métrica/alerta** da taxa de `PERSISTENCE_ERROR` |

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

- **Falhas não vazam detalhes internos.** Em todas as variantes da FI-01 e da FI-02 a resposta é 503
  `PERSISTENCE_ERROR` no formato padronizado, sem stack trace, nome de exceção ou detalhes do SQLite.
  O `translate_db_errors` converte erros do driver na exceção de domínio.
- **A atomicidade (RN07) se sustenta**, inclusive em escritas parciais: o que foi enviado ao banco
  (flush) antes da falha é desfeito pelo rollback da unidade de trabalho, tanto na criação quanto no
  cancelamento. O sistema se recupera sozinho quando a falha some.
- **Rastreabilidade:** cada falha é logada em `ERROR` com `exc_info` e o `request_id`, que também volta
  ao cliente no header `X-Request-ID`.
- **O Fault Injection encontrou defeitos reais que os testes de caminho feliz não pegavam.** Injetar a
  falha no **commit** (FI-02, variante d) mostrou que o commit acontecia depois de a resposta sair,
  o que fazia a API confirmar ao cliente uma operação que podia não ter sido gravada, e que o tratamento
  de `SQLAlchemyError` gravava em vez de desfazer. Os dois foram corrigidos e o teste agora protege
  contra regressão. A lição: injetar falhas só nos repositórios não basta; é preciso cobrir também
  as fronteiras da transação.
- **Limitação que continua:** a checagem de conflito (RN04) e a gravação não são protegidas contra
  requisições simultâneas no SQLite (ver [regras de negócio](regras-de-negocio.md#limitação-conhecida-concorrência)).
