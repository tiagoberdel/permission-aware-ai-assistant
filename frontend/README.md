# Andino Secure AI — Frontend

React + TypeScript frontend for Andino Secure AI, a permission-aware enterprise AI assistant.

## Tech Stack

- React
- TypeScript
- Vite
- Tailwind CSS
- Nginx

## Requirements

- Node.js 24+
- npm
- An Andino backend instance:
  - `http://localhost:8000` when using the Vite development server.
  - The backend service when running with Docker Compose.

## Setup

Install dependencies:

```bash
npm install
```

Start the development server:

```bash
npm run dev
```

The frontend runs at `http://localhost:5173`.

## Backend Integration

The frontend uses `/api` as its API base URL.

The API routing depends on how the frontend is running:

- **Vite development server:** Vite proxies `/api` requests to `http://localhost:8000`.
- **Docker Compose:** Nginx proxies `/api/` requests to the backend service at `http://backend:8000`, using `nginx.local.conf`.
- **Azure deployment:** Nginx proxies `/api/` requests to the backend's internal Azure Container Apps address, using `nginx.conf`.

The Docker Compose configuration mounts `nginx.local.conf` over the default Nginx configuration inside the local frontend container. This keeps local Docker networking separate from the production configuration.

The frontend communicates with two endpoints:

- `POST /demo/sessions` — creates an isolated demo session for a selected user.
- `POST /agent/ask` — sends a question using that session's bearer token.

Each demo user has an independent session and conversation history.

Authorization is enforced by the backend. The frontend does not determine or enforce document permissions.

## Available Scripts

| Command | Description |
|---|---|
| `npm run dev` | Start development server |
| `npm run lint` | Run ESLint |
| `npm run build` | Type-check and build production assets |
| `npm run preview` | Preview production build |