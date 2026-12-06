# ADR 0001 – Escolha de stack

- **Status:** aceita
- **Data:** 2026-12-04

## Contexto

O trabalho de Teste de Software pede uma API simples de agendamento, avaliada em três frentes:
BDD, Fault Injection e teste de desempenho. A stack precisa:

- deixar fácil substituir dependências (banco, relógio) por *doubles* nos testes;
- ter ferramentas maduras para as três frentes no mesmo ecossistema;
- rodar sem infraestrutura externa, tanto no CI quanto nas máquinas do grupo.

## Decisão

| Necessidade | Escolha | Motivo |
|---|---|---|
| Linguagem | Python 3.12 | conhecida pelo grupo, ecossistema de testes forte |
| API | FastAPI + Uvicorn | `Depends` + `dependency_overrides` dão injeção de dependência pronta para o Fault Injection; Swagger automático |
| Validação | Pydantic v2 + pydantic-settings | validação declarativa (RN01) e configuração por ambiente |
| Persistência | SQLAlchemy 2.x + SQLite | transações reais (RN07) sem servidor; `:memory:` isola cada teste ou cenário |
| Testes | pytest + httpx TestClient | fixtures, parametrização, cobertura |
| BDD | behave | Gherkin nativo em português; integra com o mesmo `TestClient` |
| Fault Injection | `unittest.mock` + `dependency_overrides` | dispensa ferramenta externa; a falha é injetada exatamente na fronteira desejada |
| Desempenho | Locust | cenários em Python, modo headless com CSV/HTML para o relatório |
| Qualidade | ruff + pre-commit | lint e formatação rápidos, com uma ferramenta só |

Princípios de arquitetura: camadas com dependências para dentro, repositórios como `Protocol` (DIP),
`Clock` injetável e uma transação por requisição. Detalhes em [arquitetura.md](../arquitetura.md).

## Alternativas consideradas

- **Flask / Django REST:** viáveis, mas a injeção de dependências exigiria mais código de infraestrutura.
  Django também traz mais estrutura do que o escopo pede.
- **pytest-bdd** em vez de behave: integra melhor com fixtures do pytest, mas o behave tem suporte
  mais direto a features em português e separa melhor a suíte BDD.
- **PostgreSQL:** mais realista para desempenho, mas exige um serviço extra em todo lugar.
  Fica como proposta de melhoria no Desafio 3.
- **JMeter / k6** para carga: o Locust mantém tudo em Python e é suficiente para os experimentos A e B.
- **Toxiproxy / Chaos Toolkit** para Fault Injection: poderosos, porém voltados a falhas de rede entre
  serviços. Aqui as falhas relevantes estão dentro do processo (repositório, transação).

## Consequências

- Os testes rodam em segundos, sem Docker nem banco externo.
- O SQLite serializa escritas, o que pode limitar o desempenho do `POST /appointments` sob carga.
  Isso deve aparecer na análise do Desafio 3.
- Toda regra que depende de tempo usa o `Clock`; usar `datetime.now()` direto é considerado defeito.
