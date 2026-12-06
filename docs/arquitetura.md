# Arquitetura

## Visão geral

Arquitetura em camadas. As dependências apontam sempre para dentro, em direção ao domínio.

```mermaid
flowchart LR
    client([Cliente HTTP / Swagger / Locust / behave])

    subgraph api["api (FastAPI)"]
        routes["routes/<br/>health · services · appointments"]
        deps["dependencies.py<br/>(Depends)"]
    end

    subgraph services["services (regras de negócio)"]
        catalog[CatalogService]
        appt[AppointmentService]
        avail[AvailabilityService]
    end

    subgraph repos["repositories"]
        ifaces["interfaces.py<br/>ServiceRepository · AppointmentRepository<br/>(Protocol)"]
        subgraph sqla["repositories.sqlalchemy"]
            impl["SqlAlchemy*Repository"]
            models["models.py (ORM)"]
        end
    end

    subgraph domain["domain"]
        entities["entities · enums"]
        exc["exceptions"]
    end

    subgraph core["core"]
        cfg[config]
        db["database<br/>(unit of work)"]
        clock[Clock]
        errors["errors<br/>(exception handlers)"]
        log[logging]
    end

    db_[(SQLite)]

    client --> routes
    routes --> deps
    deps --> services
    deps -. injeta .-> impl
    deps -. injeta .-> clock
    services --> ifaces
    services --> domain
    impl -. implementa .-> ifaces
    impl --> models --> db_
    impl --> domain
    errors --> exc
```

| Camada | Responsabilidade (SRP) | Não pode |
|---|---|---|
| `api/routes` | traduzir HTTP ↔ chamada de serviço, declarar o contrato (schemas, códigos) | ter regra de negócio ou acessar o banco |
| `services` | aplicar RF/RN, orquestrar repositórios e relógio | conhecer FastAPI ou SQLAlchemy |
| `repositories/interfaces` | contrato de acesso a dados (`Protocol`) | ter implementação |
| `repositories/sqlalchemy` | consultas e mapeamento ORM ↔ entidade; traduzir `SQLAlchemyError` em `PersistenceError` | ter regra de negócio |
| `domain` | entidades, enums, exceções | depender de qualquer outra camada |
| `core` | configuração, sessão/transação, relógio, logging, mapeamento de erros | — |

## Injeção de dependências e pontos de teste

Tudo é resolvido via `Depends` em [`api/dependencies.py`](../src/agendafacil/api/dependencies.py):

```
get_database → get_session (transação) → get_*_repository → get_*_service → rota
get_clock ───────────────────────────────────────────────┘
```

Cada função dessas é um **ponto de substituição**:

| Objetivo | Como substituir |
|---|---|
| Testes unitários | instanciar o serviço com repositórios *fake* em memória e `FixedClock` |
| Testes de integração / BDD | `create_app(settings, clock=FixedClock(...))` com `sqlite:///:memory:` |
| Fault Injection | `app.dependency_overrides[get_appointment_repository] = lambda: RepoQueFalha()` ou `unittest.mock.patch` em um método do repositório |

## Transação por requisição (RN07)

`get_session` abre `Database.session_scope()`:

1. a rota executa e os repositórios fazem `flush`;
2. sem exceção: `commit`;
3. com **qualquer** exceção (de domínio, de infraestrutura ou inesperada): `rollback` e a exceção segue para o handler global.

Nada fica gravado pela metade. Falhas do SQLAlchemy, inclusive no `commit`, viram `PersistenceError` (HTTP 503).

## Tratamento de erros

Um único módulo, [`core/errors.py`](../src/agendafacil/core/errors.py), traduz exceções em respostas:

| Exceção | HTTP | `code` |
|---|---|---|
| `RequestValidationError` (Pydantic) | 422 | `VALIDATION_ERROR` |
| `ServiceNotFound` / `AppointmentNotFound` | 404 | `SERVICE_NOT_FOUND` / `APPOINTMENT_NOT_FOUND` |
| `SlotUnavailable` / `AppointmentAlreadyCancelled` | 409 | `SLOT_UNAVAILABLE` / `APPOINTMENT_ALREADY_CANCELLED` |
| `PastDateNotAllowed` | 422 | `PAST_DATE_NOT_ALLOWED` |
| `PersistenceError` (`InfrastructureError`) | 503 | `PERSISTENCE_ERROR` |
| `HTTPException` (404 de rota, 405, 501) | o próprio | `NOT_FOUND`, `METHOD_NOT_ALLOWED`, `NOT_IMPLEMENTED` |
| qualquer outra `Exception` | 500 | `INTERNAL_ERROR` |

O stack trace vai **só para o log**, nunca para a resposta.

## Observabilidade

- Logs em JSON (`core/logging.py`) com `request_id` em todos os registros.
- O `X-Request-ID` recebido é reaproveitado; se não vier, um novo é gerado. Ele volta no header da resposta.
- Cada requisição gera um log `request completed` com método, rota, status e `duration_ms`.

## Tempo e fuso

- `Clock` é injetado: `SystemClock` em produção, `FixedClock` em testes e BDD.
- O banco grava datas em **UTC** (`UTCDateTime`). A API recebe e devolve ISO 8601 com offset.
  Datas sem fuso são interpretadas no fuso configurado (`America/Sao_Paulo`).
