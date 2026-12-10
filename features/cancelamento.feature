# language: pt
Funcionalidade: Cancelar agendamento
  Como cliente do AgendaFácil
  Quero cancelar um agendamento
  Para liberar o horário quando não puder comparecer

  # "Agora" é 15/01/2026 09:00 (America/Sao_Paulo) em todos os cenários (features/environment.py).

  Contexto:
    Dado que o sistema possui os serviços padrão cadastrados

  Cenário: Cancelar agendamento libera o horário (RN05, RN06)
    Dado que existe um agendamento confirmado de "Manicure" em "2026-01-16" às "10:00"
    Quando eu cancelo esse agendamento
    Então a resposta deve ter o status 200
    E o agendamento deve estar com o status "CANCELLED"
    Quando eu agendo "Manicure" para "João Souza" em "2026-01-16" às "10:00"
    Então a resposta deve ter o status 201
    E o agendamento deve estar com o status "CONFIRMED"
    E deve existir 2 agendamentos cadastrados

  Cenário: Impedir cancelamento de agendamento já cancelado (RN05)
    Dado que existe um agendamento confirmado de "Barba" em "2026-01-16" às "14:00"
    E esse agendamento foi cancelado
    Quando eu cancelo esse agendamento
    Então a resposta deve ter o status 409
    E o código de erro deve ser "APPOINTMENT_ALREADY_CANCELLED"

  Cenário: Impedir cancelamento de agendamento inexistente (RN05)
    Quando eu cancelo o agendamento de id 999
    Então a resposta deve ter o status 404
    E o código de erro deve ser "APPOINTMENT_NOT_FOUND"
