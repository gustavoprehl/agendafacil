# Regras de negócio

## Regras

| Id | Regra | Onde é garantida | Erro |
|---|---|---|---|
| **RN01** | Todo agendamento tem nome e contato do cliente. | Schema `AppointmentCreate` (campos obrigatórios, sem espaços nas pontas, tamanho mínimo) | 422 `VALIDATION_ERROR` |
| **RN02** | Só serviços cadastrados podem ser agendados. | `AppointmentService` consulta o `ServiceRepository` | 404 `SERVICE_NOT_FOUND` |
| **RN03** | Não aceitar datas passadas. | `AppointmentService` compara com o `Clock` injetado | 422 `PAST_DATE_NOT_ALLOWED` |
| **RN04** | Não pode haver dois agendamentos **ativos** sobrepostos, considerando a duração do serviço. | `AppointmentRepository.has_active_overlap` sobre o intervalo `[início, início + duração)` | 409 `SLOT_UNAVAILABLE` |
| **RN05** | Só agendamentos existentes e não cancelados podem ser cancelados. | `AppointmentService.cancel` | 404 `APPOINTMENT_NOT_FOUND` / 409 `APPOINTMENT_ALREADY_CANCELLED` |
| **RN06** | Cancelar libera o horário. | Consultas de conflito/disponibilidade consideram só `CONFIRMED` | — |
| **RN07** | O agendamento só é confirmado (`CONFIRMED`) depois de todas as validações, e a persistência é atômica. | Validações antes de `add`; transação por requisição com rollback | 503 `PERSISTENCE_ERROR` em falha de banco |

## Decisões de domínio

### Status

| Status | Significado |
|---|---|
| `CONFIRMED` | Agendamento válido que ocupa o horário. É o único estado gerado na criação (RN07). |
| `CANCELLED` | Cancelado pelo cliente. Não ocupa mais o horário (RN06) e não pode ser cancelado de novo (RN05). |

Não existe estado "pendente". Se alguma validação falhar, nada é gravado.

### Conflito de horário (RN04)

- Cada agendamento ocupa o intervalo semiaberto `[start_at, end_at)`, com
  `end_at = start_at + duração do serviço`.
- Dois intervalos A e B conflitam quando `A.start < B.end` **e** `B.start < A.end`.
- Intervalos encostados **não** conflitam: um corte das 10:00 às 10:30 e outro às 10:30 podem coexistir.
- Há **uma única agenda** (um profissional/sala). O conflito vale entre quaisquer serviços.

### Horário de funcionamento e disponibilidade (RF05)

- Configurável por variável de ambiente. Padrão: **08:00–18:00**, slots a cada **30 min**.
- Um slot é oferecido quando:
  - começa em `abertura + k × slot`;
  - termina (`início + duração do serviço`) até o horário de fechamento;
  - não está no passado em relação ao `Clock`;
  - não conflita com nenhum agendamento `CONFIRMED` (RN04).
- Exemplo: uma massagem (90 min) não aparece às 17:00, porque terminaria às 18:30.

### Serviços

- São **pré-cadastrados via seed** (`python -m agendafacil.seed` ou automaticamente na subida da API).
  Não há CRUD de serviços.
- Seed padrão:

| Serviço | Duração | Preço |
|---|---|---|
| Corte de cabelo | 30 min | R$ 45,00 |
| Barba | 30 min | R$ 30,00 |
| Manicure | 60 min | R$ 40,00 |
| Massagem | 90 min | R$ 120,00 |

### Datas e fuso horário

- A API trabalha em **ISO 8601**, por exemplo `2027-01-15T10:00:00-03:00`.
- Fuso padrão `America/Sao_Paulo` (configurável). Datas sem offset são interpretadas nesse fuso.
- O banco armazena em UTC. A resposta volta com offset.
- "Agora" sempre vem do `Clock` injetado, nunca de `datetime.now()` espalhado pelo código.

### Agendamento no horário de funcionamento

RF02 aceita apenas horários que caibam no expediente? **Ainda a decidir na issue #6.**
A disponibilidade (RF05) só oferece slots dentro do expediente. A criação deve validar o mesmo
ou aceitar qualquer horário futuro sem conflito; a decisão será registrada aqui.
