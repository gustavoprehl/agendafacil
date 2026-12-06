# language: pt
Funcionalidade: Consultar serviços
  Como cliente do AgendaFácil
  Quero ver os serviços oferecidos, com preço e duração
  Para escolher o que desejo agendar

  Cenário: Listar os serviços cadastrados
    Dado que o sistema possui os serviços padrão cadastrados
    Quando eu consulto a lista de serviços
    Então a resposta deve ter o status 200
    E devem ser retornados 4 serviços
    E a lista deve conter os serviços:
      | nome            | duração | preço  |
      | Corte de cabelo | 30      | 45.00  |
      | Barba           | 30      | 30.00  |
      | Manicure        | 60      | 40.00  |
      | Massagem        | 90      | 120.00 |
