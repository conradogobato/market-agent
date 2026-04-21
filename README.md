# m_assistant

Projeto para coletar preços de produtos em diferentes mercados, persistir no Postgres (com opção de pgvector) e expor os dados via Django (admin + endpoints simples).

## Componentes

- `utils/market_api/`: clientes/coletor dos mercados (Tauste, Atacadão, Spani) + persistência no banco
- `utils/embedder.py`: serviço FastAPI de embeddings (endpoint `POST /embed`)
- `agent/`: agente de IA (futuro LangGraph) + tools (ex: acesso ao banco)
- `core/` + `api/`: Django (interface para conversar com o agente + endpoints auxiliares)

## Setup rápido

1) Suba o Postgres com pgvector:

`docker compose up -d`

2) Configure o `.env` a partir do `.env.example`.

3) Instale dependências:

`pip install -r requirements.txt`

## Coleta + persistência

- Rodar via módulo do coletor:
  - `python3 -m utils.market_api.collect`

Observações:
- Se `SPANI_BEARER_TOKEN` não estiver definido, o coletor pula o Spani.
- Para persistir embeddings, defina `EMBED_DIM` e (opcionalmente) `EMBED_ENDPOINT`.

## Serviço de embeddings (opcional)

- `uvicorn utils.embedder:app --reload --port 8000`

## Django (opcional)

- `python3 manage.py runserver`
- Endpoints:
  - `GET /api/health/`
  - `GET /api/products/?q=cerveja&market=Tauste&limit=50`
  - `POST /api/chat/` com body `{"message": "buscar: macarrão", "thread_id": "u123"}` (o `thread_id` mantém o contexto)
- Interface web:
  - A raiz `/` agora serve um frontend React simples com chat integrado ao endpoint `POST /api/chat/`.
  - Para editar a interface, use os arquivos em `frontend/src/`.
  - Para rebuildar os assets do frontend:
    - `cd frontend`
    - `npm install`
    - `npm run build`

Se `DATABASE_URL` estiver configurado, o Django aponta para Postgres; caso contrário, usa `db.sqlite3`.

### Memória do agente em Postgres

- O runtime do `agent/` agora usa um checkpointer configurável.
- Se `AGENT_MEMORY_DATABASE_URL` estiver definido, a memória/checkpoints do LangGraph será persistida nesse Postgres.
- Se `AGENT_MEMORY_DATABASE_URL` não estiver definido, o agente tenta usar `DATABASE_URL` quando ela for Postgres.
- Sem URL de Postgres válida, o fallback continua sendo memória em processo.
- Na primeira inicialização com Postgres, o runtime executa `checkpointer.setup()` para criar as tabelas necessárias.

### Produção (visão geral)

- Configure secrets/variáveis: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=0`, `DJANGO_ALLOWED_HOSTS`, `DATABASE_URL`, `OPENAI_API_KEY`.
- Sirva Django com um servidor de app (ex: `gunicorn core.wsgi:application` atrás de Nginx) ou via ASGI (`uvicorn core.asgi:application`).
- Se rodar múltiplos workers/pods, configure `AGENT_MEMORY_DATABASE_URL` para evitar perder checkpoints do agente a cada restart.
