# Funcionalidades

| Id | Funcionalidade | Endpoint | Regras | Issue | Status |
|---|---|---|---|---|---|
| RF01 | Consultar serviços (nome, descrição, preço, duração em minutos) | `GET /services` | – | #5 | ✅ |
| RF02 | Realizar agendamento (nome, contato, serviço, data/hora de início) | `POST /appointments` | RN01, RN02, RN03, RN04, RN07 | #6 | ✅ |
| RF03 | Consultar agendamentos (lista e por id) | `GET /appointments`, `GET /appointments/{id}` | – | #8 | ✅ |
| RF04 | Cancelar agendamento | `PATCH /appointments/{id}/cancel` | RN05, RN06 | #8 | ✅ |
| RF05 | Consultar disponibilidade de horários, impedindo conflitos | `GET /appointments/availability?service_id=&date=` | RN02, RN04, RN06 | #7 | ✅ |

Rota auxiliar: `GET /health` retorna o estado da API e do banco (200 ou 503).

## Contratos

Os contratos completos (schemas, exemplos e códigos de erro) estão no Swagger em
<http://localhost:8000/docs> e no OpenAPI em `/openapi.json`.

### RF02 – exemplo de requisição

```http
POST /appointments
Content-Type: application/json

{
  "customer_name": "Maria Silva",
  "customer_contact": "maria@example.com",
  "service_id": 1,
  "start_at": "2027-01-15T10:00:00-03:00"
}
```

Resposta `201`:

```json
{
  "id": 1,
  "customer_name": "Maria Silva",
  "customer_contact": "maria@example.com",
  "service_id": 1,
  "start_at": "2027-01-15T10:00:00-03:00",
  "end_at": "2027-01-15T10:30:00-03:00",
  "status": "CONFIRMED",
  "created_at": "2027-01-10T12:00:00-03:00"
}
```

### RF05 – exemplo de requisição

```http
GET /appointments/availability?service_id=4&date=2027-01-15
```

Resposta `200`:

```json
{
  "service_id": 4,
  "date": "2027-01-15",
  "slots": [
    {"start_at": "2027-01-15T08:00:00-03:00", "end_at": "2027-01-15T09:30:00-03:00"},
    {"start_at": "2027-01-15T08:30:00-03:00", "end_at": "2027-01-15T10:00:00-03:00"}
  ]
}
```

### Erros

```json
{"error": {"code": "SLOT_UNAVAILABLE", "message": "..."}}
```

Mapeamento completo em [arquitetura.md](arquitetura.md#tratamento-de-erros).
