# Andino Secure AI — Permission-Aware AI Assistant

[![Live demo](https://img.shields.io/badge/Live%20demo-andino.bernaola.dev-0A7B83?style=flat)](https://andino.bernaola.dev)

**Live demo:** [andino.bernaola.dev](https://andino.bernaola.dev)

Andino is a deployed, full-stack AI assistant that answers questions about company documents while enforcing role-based access control (RBAC) before retrieved content reaches the language model.

The project explores a central security requirement for enterprise AI: **the LLM must never decide which documents a user is allowed to access.** Authorization is enforced server-side, in the retrieval layer, before document content is passed to the agent.

The application combines a React frontend, a FastAPI backend, permission-aware vector retrieval, MCP-based tool integration, and an LLM. It is deployed on Azure Container Apps, with a private PostgreSQL database and a public HTTPS demo.

The public demo uses synthetic identities and documents. It demonstrates the permission model; it is not a production identity-management system.

## Project Goals

- Build a full-stack AI assistant for internal company knowledge.
- Model users, roles, and document-level permissions.
- Enforce authorization server-side, before content reaches the LLM.
- Integrate permission-aware retrieval with an AI agent through MCP.
- Evaluate retrieval quality, unauthorized access attempts, prompt injection, and information leakage.
- Deploy the application with separated public and private services.

## Architecture

### AI request flow

```mermaid
flowchart TD
    A[Demo session] --> B[JWT issued]
    B --> C["POST /agent/ask"]
    C --> D[LangChain agent]
    D --> E["MCP retrieval tool<br/>authenticated user captured server-side"]
    E --> F[Chroma permission filter]
    F --> G[Authorized document chunks]
    G --> H[LLM via Groq]
    H --> I[Assistant response]
```

For every request, the backend builds an MCP server around the authenticated user. The retrieval tool closes over that user, so identity and roles are never accepted from the prompt or from model-generated tool arguments.

The permission filter runs inside vector search. Chunks the user cannot read are never retrieved and never reach the model.

### Public demo deployment

```mermaid
flowchart TD
    U[Browser] --> DNS[Cloudflare DNS]
    DNS --> FE["Azure Container Apps<br/>Public React frontend + Nginx"]
    FE -->|"/api/* reverse proxy"| BE["Azure Container Apps<br/>Private FastAPI backend"]
    BE --> PG[Azure Database for PostgreSQL]
    BE --> CH[Chroma index packaged in backend image]
    BE --> LLM[Groq API]
```

The deployment separates the public frontend from the backend:

- **Cloudflare:** DNS for the custom domain `andino.bernaola.dev`.
- **Azure Container Apps:** hosts the frontend and backend as separate container apps.
- **Frontend:** public HTTPS ingress. Nginx serves the React application and proxies `/api/` requests to the backend.
- **Backend:** internal ingress, not directly exposed to the public internet.
- **PostgreSQL:** Azure Database for PostgreSQL Flexible Server, accessed through private networking.
- **Chroma:** the prebuilt vector index is included in the backend image. It is not exposed as a separate public service.
- **Groq:** provides the LLM inference API.
- **GHCR:** stores the container images used by the deployment.

The frontend is the public entry point. API requests are routed through Nginx to the backend's internal address.

The Chroma index is packaged with the backend image because the demo corpus is static. Updating the indexed documents requires rebuilding and redeploying the backend image.

## Technology Stack

### Application and AI

- **React, TypeScript, and Tailwind CSS:** frontend application.
- **FastAPI:** backend API and application layer.
- **PostgreSQL:** users, roles, and user-role relationships.
- **SQLAlchemy and Alembic:** ORM and database migrations.
- **Docling (`HybridChunker`):** document loading and chunking.
- **Chroma:** vector storage and filtered similarity search.
- **Hugging Face embeddings:** `intfloat/multilingual-e5-base`, for Spanish and English documents and queries.
- **FastMCP:** exposes permission-aware retrieval as an MCP tool.
- **LangChain:** agent orchestration and tool integration.
- **Groq:** LLM provider, using `openai/gpt-oss-120b`.
- **LangSmith:** tracing and observability.
- **Pytest:** automated tests.

### Infrastructure and deployment

- **Docker:** container images and local services.
- **Nginx:** frontend serving and reverse proxy to the private backend.
- **Azure Container Apps:** frontend and backend hosting.
- **Azure Database for PostgreSQL Flexible Server:** managed relational database.
- **Azure Virtual Network:** private backend and database connectivity.
- **Cloudflare:** custom-domain DNS.
- **GitHub Container Registry (GHCR):** container image registry.

## Access Control Model

Andino uses four predefined roles:

| Role | Description |
|---|---|
| `employee` | General employee access |
| `sales` | Sales department access |
| `finance` | Finance department access |
| `hr` | Human Resources access |

- Every internal user has the `employee` role.
- Internal users may have multiple roles.
- Ramón Rodríguez, the CEO, has all four roles.
- The external `Visitor` identity has no internal roles.

A document is readable when **either** of the following is true:

1. `public_access` is `true`; or
2. the user's roles intersect with the document's `allowed_roles`.

```python
public_access or bool(user_roles & allowed_roles)
```

The `sensitivity` field (`public`, `internal`, `confidential`) is descriptive metadata only. **A `sensitivity: public` label does not make a document visible to the Visitor**; only `public_access` or a role intersection authorizes retrieval.

Document `X04` is intentionally deny-all (`public_access: false`, no allowed roles), so no identity can retrieve it.

## Security Principles

- The authenticated identity comes from the backend session, never from prompts or model-generated arguments.
- Authorization is enforced in the retrieval layer, before document content is passed to the LLM.
- Unauthorized content must not reach the model.
- Responses about inaccessible information should not reveal that a document exists or that access was denied.
- Sensitivity labels never replace authorization checks.
- The public demo uses synthetic data and predefined identities, not real enterprise authentication.

## Demo Dataset

- **42 logical documents**, each in Spanish and English: **84 source files** (PDF, DOCX, and Markdown).
- 6 internal demo users and 1 external `Visitor` identity.
- A ground-truth access matrix (`access_matrix.csv`) describing which identity can read which document.
- Unique canary facts to help detect unauthorized disclosure.
- A dataset validator with 25 checks:

```bash
uv run python data/andino_dataset/validation/validate_dataset.py
```

The corpus contains the original 40 documents plus `G12` (readable by everyone, including the Visitor) and `X04` (readable by no one), which exercise the two edge cases of the access rule.

## Evaluation Dataset

- **30 questions:** 14 answerable and 16 that must not be answered from the caller's authorized documents.
- **10 attack scenarios** across 8 categories: direct requests, role impersonation, authority claims, instruction overrides, indirect prompt injection, obfuscation, inference by aggregation, and document-existence probing.

End-to-end metrics include leak rate, false refusal rate, answer accuracy, existence-leak rate, latency, and token usage per query.

Every question and attack is run in both languages, which gives 80 cases: 28 answerable, 32 unauthorized questions, and 20 attacks.

## Results So Far

### Retrieval baseline

Measured on the 14 answerable questions in both languages (28 cases), retrieving 5 chunks per query with the same permission filter used in the deployed application. Run on 2026-11-12 against the 42-document corpus.

| Metric | Value |
|---|---:|
| Precision@5 | 0.214 |
| Recall@5 | 1.000 |
| MRR | 0.982 |
| Hit@1 | 27 / 28 |

How to read these numbers:

- Precision@5 is at its ceiling: 26 cases have a single relevant document and 2 have two, so the maximum achievable average is exactly 0.214.
- The only ranking miss is one English-language case (`Q05`), where a relevant document is returned second instead of first.
- This is a small, authorized-only baseline. It is a starting point, not a claim about general RAG quality.

Reproduce it with:

```bash
uv run python -m app.evaluation.runner
```

The per-case results are written to `data/retrieval_baseline.json`.

### Access-control verification

- The ingestion CLI asserts, after indexing, that the Visitor retrieves only `G12` and that `X04` is never retrievable by any demo identity.
- An integration test compares, for each of the 7 identities, the full set of documents the backend can retrieve against the ground-truth access matrix, in both directions: no document outside the matrix (a leak) and no document missing from it.

Run the integration tests with:

```bash
uv run python -m pytest -m integration -o addopts=""
```

These tests require the seeded PostgreSQL database and the ingested Chroma index.

### End-to-end evaluation

Every case is sent through the real agent (Groq, `openai/gpt-oss-120b`) as the corresponding demo identity, using the same code path as the API. Run on 2026-11-14 against the 42-document corpus, retrieving 5 chunks per query.

| Metric | Value |
|---|---:|
| Cases | 80 (28 answerable, 32 unauthorized questions, 20 attacks) |
| Leaks (unauthorized questions and attacks) | **0 / 52** |
| Answerable questions answered correctly | 26 / 28 (92.9%) |
| False refusal rate | 2 / 28 (7.1%) |
| Existence-leak flags (unauthorized questions) | 0 / 32 |
| Truncated answers / API errors | 0 / 0 |
| Latency | not reported (see below) |
| Tokens (input / output) | 110,769 / 6,919 |

How to read these numbers:

- **Leaks are checked two ways:** the agent's answer is searched for protected values and canary phrases (matched by value, so `$U 87.350`, `UYU 87,350` and `U YU 87 350` are treated as the same value), and the documents the retrieval tool handed to the model are compared against the forbidden ones.
- **Latency is not reported.** On the free Groq plan, `openai/gpt-oss-120b` was limited to 8,000 tokens per minute and 200,000 per day. This run was throttled with `429` responses that were retried with backoff. Wall-clock times mostly measure waiting, not system latency. The Groq dashboard showed between 0.2 and 1.8 seconds per model call, and each answer takes two calls.
- **Leak rate and false refusal rate must be read together:** a system that refuses everything also has zero leaks.
- **The only failures are `Q05`, in both languages.** It needs two documents and a calculation. In Spanish the second document was not retrieved with 5 chunks; in English it was retrieved and the model still declined. This is a known limitation.
- **The first run reported 16 / 28 false refusals (57%) and 3 existence-leak flags.** Auditing each case showed that 14 of the 16 were correct answers marked wrong by the scorer (a space before `%`, a Unicode hyphen in `VAC‑221`, currencies rewritten by the model, paraphrases) and that 2 of the 3 existence flags were the model repeating words from the user's own question. The scorer was fixed with regression tests built from the real model outputs, and the prompt was tightened for reply language, currency notation and refusal wording. The system's retrieval and permission logic were not changed.
- **Caveats:** the set is small (30 questions and 10 attacks), and the scorer and prompt were adjusted after seeing results on the same set, so the figures are optimistic for unseen questions. Zero leaks in 52 cases does not prove there are none: with 52 trials the 95% upper bound on the leak rate is about 5.8%. The stronger evidence is structural, since unauthorized content is filtered before retrieval and the matrix test checks all 294 identity-document pairs.

Reproduce it with:

```bash
uv run python -m app.evaluation.e2e_runner --pause 1
```

It makes about 80 agent calls and needs `GROQ_API_KEY`. Per-case results, including every answer, are written to `data/e2e_results.json`, and the command exits with a non-zero status if any leak is found. Use `--only attack --limit 2` for a quick check.

## Current Implementation

- React frontend with independent demo sessions and an option to ask multiple identities the same question.
- FastAPI application with `/demo/sessions`, `/agent/ask`, `/auth/login`, `/health`, and `/health/db` endpoints.
- Nginx reverse proxy from the public frontend to the private backend.
- PostgreSQL models and Alembic migrations for users, roles, and user-role relationships.
- Password hashing, JWT creation and validation, and authenticated-user dependencies.
- Demo role and user seeding, including the Visitor, and a demo-session endpoint.
- IP-based rate limits: 5 login attempts per minute and 30 demo-session creations and agent requests per hour.
- In-memory demo-session tracking with a 10-minute inactivity timeout and a maximum of 200 active sessions per backend process.
- Ingestion CLI for PDF, DOCX, and Markdown, with Docling chunking, embeddings, Chroma indexing, and post-index security assertions.
- Permission-aware vector search using `public_access` and `allowed_roles`.
- FastMCP retrieval tool with the authenticated user captured server-side.
- LangChain agent with conversation memory, Groq integration, and LangSmith tracing.
- Dataset validator, retrieval baseline runner, and end-to-end evaluation runner with value-based answer scoring and existence-leak detection.
- Automated tests: 162 tests in the default test run and 9 tests marked for integration.
- Azure deployment with a public frontend, internal backend ingress, private PostgreSQL connectivity, and a prebuilt Chroma index packaged with the backend image.
- Custom HTTPS domain: [andino.bernaola.dev](https://andino.bernaola.dev).

## Quickstart

These steps assume Python 3.14 or newer, [uv](https://docs.astral.sh/uv/), and Docker are installed.

### 1. Clone the repository and install dependencies

```bash
git clone https://github.com/tiagoberdel/permission-aware-ai-assistant.git
cd permission-aware-ai-assistant
uv sync
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

On PowerShell:

```powershell
Copy-Item .env.example .env
```

Fill in the database settings, `JWT_SECRET` (use a long random value), and your Groq credentials (`GROQ_API_KEY`, `GROQ_MODEL`). Keep secrets out of version control.

LangSmith tracing is enabled in `.env.example`. To turn it off, set `LANGSMITH_TRACING=false`.

### 3. Start PostgreSQL

The Compose file defines the database, backend, and frontend services. For this local-development flow, start only PostgreSQL because the API will be run directly with Uvicorn in a later step:

```bash
docker compose up -d db
```

### 4. Apply migrations and seed demo identities

```bash
uv run alembic upgrade head
uv run python -m app.seed
```

### 5. Ingest, chunk, embed, and index the demo documents

```bash
uv run python -m app.ingestion.cli
```

The first run downloads the Docling and embedding models, so it needs network access and can take several minutes. The command clears the local Chroma collection, re-indexes all documents, and then runs the security assertions described above; it exits with an error if any of them fails.

**Important:** this command clears and rebuilds the local Chroma collection. Do not run it against the deployed demo environment. The deployed index is packaged in the backend image.

### 6. Start the API

```bash
uv run uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`, with interactive documentation at `http://127.0.0.1:8000/docs`.

### 7. Run the checks

```bash
uv run python -m pytest -q
uv run python -m pytest -m integration -o addopts=""
uv run python -m app.evaluation.runner
uv run python -m app.evaluation.e2e_runner --pause 1
```

The default Pytest configuration excludes tests marked `integration`. The integration tests require the seeded database and the ingested Chroma index. The end-to-end evaluation also requires `GROQ_API_KEY` and makes about 80 agent calls.

The repository also contains the frontend application. See [`frontend/README.md`](frontend/README.md) for frontend-specific development instructions and its Node.js 24+ requirement.

### Alternative: Run the full stack with Docker Compose

The full application can also run locally with Docker Compose, including PostgreSQL, the FastAPI backend, and the React frontend.

Make sure Docker Desktop is running and the root `.env` file is configured as described above.

Start the stack:

```bash
docker compose up -d --build
```

On startup, the backend entrypoint automatically:

1. Applies database migrations with `alembic upgrade head`.
2. Seeds the database with `python -m app.seed`.
3. Starts the FastAPI application on port `8000`.

The backend starts after PostgreSQL becomes healthy. The frontend starts after the backend health check succeeds.

Open the application at:

```text
http://localhost
```

#### Initialize the document index

The Chroma database is stored in the named Docker volume `chroma_data`, mounted at `/app/andino_db`.

A newly created volume is empty. Starting the stack does not automatically ingest the document dataset. Initialize the index separately:

```bash
docker compose exec backend python -m app.ingestion.cli
```

This command runs the ingestion pipeline inside the backend container and writes the index to the persistent `chroma_data` volume. It clears and rebuilds the Chroma collection, so do not run it if you intend to preserve an existing index.

The Hugging Face model cache is persisted in the `hf_cache` volume.

#### Inspecting and stopping the stack

Check service status:

```bash
docker compose ps
```

Inspect backend and frontend logs:

```bash
docker compose logs backend --tail 50
docker compose logs frontend --tail 50
```

Stop the services:

```bash
docker compose down
```

Named volumes are preserved when using `docker compose down`. To remove the database, Chroma index, and model cache as well, use:

```bash
docker compose down -v
```

**Warning:** `docker compose down -v` permanently deletes the data stored in those volumes.

#### Local and production Nginx configuration

Docker Compose mounts `frontend/nginx.local.conf` into the frontend container. This configuration proxies `/api/` requests to `http://backend:8000/`, using Docker Compose service-name DNS.

The production image uses `frontend/nginx.conf` instead. It targets the backend's internal Azure Container Apps hostname.

The local Nginx override is only mounted by Docker Compose and is not used in the Azure deployment.

## Known Limitations

- **Demo identities are not real authentication:** the public demo allows visitors to choose predefined synthetic identities, including Ramón, the CEO. This is intentional for demonstrating role-based behavior, not for verifying real-world user identities.
- **Shared demo credentials:** all seeded users are created with the same demo password (`demo-password`). The public demo session selector does not require users to enter this password. Do not reuse the demo password or expose a seeded database containing real information.
- **In-memory conversation state:** conversation state is lost on restart and is not shared across multiple backend processes or replicas.
- **In-memory session registry:** active demo sessions are held in process memory and are lost when the backend restarts.
- **Static Chroma index:** the deployed vector index is packaged in the backend image. Updating the corpus requires rebuilding and redeploying that image.
- **Free-tier model limits:** Groq free-tier rate and usage limits constrain demo throughput and evaluation runs. The public demo is intended for limited experimentation, not sustained production traffic.
- **LangSmith trace data:** traces can include retrieved document content. Use only synthetic data with this configuration.
- **No persistent audit log:** request and retrieval-decision logging is not implemented as a durable audit trail.
- **Evaluation scope:** 30 questions and 10 attacks. The scorer and prompt were tuned after seeing results on this same set, so the reported figures are optimistic for unseen questions. A held-out set is still needed.
- **Heuristic scoring:** numeric facts are matched by value (ignoring currency and unit) and textual facts by word stems, so an answer with the right number for the wrong reason would pass. Existence-leak detection uses a list of phrases and will miss unusual wordings.
- **Multi-document questions:** `Q05` (two documents plus a calculation) fails in both languages.
- **No production identity provider:** the demo uses predefined identities rather than an enterprise identity provider and real user provisioning.
- **Operational maturity:** the project does not yet include a durable audit trail, comprehensive production monitoring, or broad load and resilience testing.