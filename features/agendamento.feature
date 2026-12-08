# language: pt
Funcionalidade: Realizar agendamento
  Como cliente do AgendaFácil
  Quero agendar um serviço em um horário livre
  Para garantir meu atendimento

  # "Agora" é 15/01/2026 09:00 (America/Sao_Paulo) em todos os cenários (features/environment.py).

  Contexto:
    Dado que o sistema possui os serviços padrão cadastrados

  Cenário: Agendamento realizado com sucesso
    Quando eu agendo "Massagem" para "Maria Silva" em "2026-01-16" às "10:00"
    Então a resposta deve ter o status 201
    E o agendamento deve estar com o status "CONFIRMED"
    E o agendamento deve terminar às "11:30"
    E deve existir 1 agendamento cadastrado

  Esquema do Cenário: Impedir agendamento em horário ocupado (RN04) – <situação>
    Dado que existe um agendamento confirmado de "Manicure" em "2026-01-16" às "10:00"
    Quando eu agendo "<serviço>" para "João Souza" em "2026-01-16" às "<horário>"
    Então a resposta deve ter o status 409
    E o código de erro deve ser "SLOT_UNAVAILABLE"
    E deve existir 1 agendamento cadastrado

    Exemplos:
      | situação             | serviço         | horário |
      | mesmo horário        | Corte de cabelo | 10:00   |
      | sobreposição parcial | Massagem        | 09:30   |
      | horário contido      | Corte de cabelo | 10:15   |

  Cenário: Permitir agendamento logo após outro (intervalos encostados não conflitam)
    Dado que existe um agendamento confirmado de "Manicure" em "2026-01-16" às "10:00"
    Quando eu agendo "Corte de cabelo" para "João Souza" em "2026-01-16" às "11:00"
    Então a resposta deve ter o status 201
    E o agendamento deve estar com o status "CONFIRMED"
    E deve existir 2 agendamentos cadastrados

  Cenário: Rejeitar agendamento em data passada (RN03)
    Quando eu agendo "Corte de cabelo" para "Maria Silva" em "2026-01-15" às "08:30"
    Então a resposta deve ter o status 422
    E o código de erro deve ser "PAST_DATE_NOT_ALLOWED"
    E não deve existir nenhum agendamento cadastrado
