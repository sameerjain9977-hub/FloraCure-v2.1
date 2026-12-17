# FloraCure v2.1 deployment

This repository is prepared for a Vercel-hosted React frontend and a separately hosted FastAPI backend. No deployment, push, or Git remote configuration has been performed.

## Environment variables

### Vercel project (frontend, build time)

| Variable | Required | Example | Notes |
| --- | --- | --- | --- |
| `VITE_API_BASE_URL` | Yes | `https://api.example.com/api/v1` | Public API base URL, including `/api/v1`; must use HTTPS. It is not a secret. Set it for Production, Preview, and Development as appropriate. |

The build checks this variable when Vercel runs the build. Local development may leave it empty: Vite proxies `/api` and `/uploads` to `http://127.0.0.1:8001`.

### FastAPI backend

| Variable | Required | Notes |
| --- | --- | --- |
| `SECRET_KEY` | Yes | Generate a fresh random value of at least 32 bytes. Never reuse the checked-in development example. |
| `CORS_ORIGINS` | Yes for split hosting | Comma-separated exact frontend origins, with no path or trailing slash. Include the production Vercel domain and any approved custom domain. |
| `DATABASE_URL` | Yes | Use a durable production database. SQLite is suitable only for a single persistent instance; a managed PostgreSQL URL is recommended for hosted production. |
| `ENVIRONMENT` | Recommended | Set to `production`. |
| `DEBUG` | Recommended | Set to `false`. |
| `MODEL_CHECKPOINT_PATH` | Recommended | `backend/app/ml/checkpoints/best_model.pt` in the included Docker image. This is the existing 40-class production model. |
| `MODEL_DEVICE` | Optional | `auto` by default. |
| `AI_PROVIDER` | Optional | `auto`, `ollama`, `gemini`, or `fallback`. |
| `OLLAMA_BASE_URL` | Optional | Network-reachable Ollama server URL from the backend host. A developer's `localhost` is not reachable from a cloud backend. |
| `OLLAMA_MODEL` | Optional | Defaults to `qwen3.5:2b`; the model must be installed on that Ollama server. |
| `AI_REQUEST_TIMEOUT_SECONDS` | Optional | Defaults to `15`. |
| `GEMINI_API_KEY` | Optional secret | Only needed if using Gemini; configure in the backend host's secret store. |
| `GEMINI_MODEL` | Optional | Defaults to `gemini-1.5-flash`. |

The backend also reads `APP_NAME`, `APP_VERSION`, `API_V1_PREFIX`, `DB_ECHO`, `LOG_LEVEL`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS`, `PASSWORD_RESET_TOKEN_EXPIRE_MINUTES`, `AI_MAX_TOOL_CALLS_PER_TURN`, and `AI_MAX_CONTEXT_MESSAGES`. See [`.env.example`](../.env.example). Do not place backend secrets in Vercel's `VITE_*` variables; Vite variables are included in browser assets.

## Vercel deployment steps (when approved)

1. In Vercel, import the approved GitHub repository and select the production branch. Do not push from this checkout unless separately approved.
2. Set **Root Directory** to `frontend` and keep the framework preset as Vite.
3. Set the build command to `npm run build` and output directory to `dist`.
4. Add `VITE_API_BASE_URL=https://<backend-host>/api/v1` to the Vercel project's Production, Preview, and Development environments as needed. Trigger a build; it fails early if the value is missing, non-HTTPS, or does not end in `/api/v1`.
5. Configure the matching frontend origin in backend `CORS_ORIGINS` before testing the Vercel deployment.
6. After deployment, open the Vercel URL and verify registration/login, API health, identification upload, and image rendering. Vercel SPA fallback is configured in [`frontend/vercel.json`](../frontend/vercel.json).

## Backend deployment steps

### Docker Compose option

1. On the deployment host, check out the approved repository revision and provision durable storage for the database and uploads.
2. Create a backend environment file or host environment entries for at least `SECRET_KEY` and `CORS_ORIGINS`. Add `DATABASE_URL` for the chosen durable database and AI provider settings only when configured. Do not commit the environment file.
3. Set `CORS_ORIGINS` to the exact deployed Vercel origin, such as `https://floracure.example`, plus any additional approved frontend origins.
4. Build/start with `docker compose up --build -d`. The included compose file exposes the frontend at port `5173` and backend at port `8001`, persists `/app/data` and `/app/uploads`, and waits for backend health before starting Nginx. For an internet-facing host, put TLS termination and access controls in the hosting platform or reverse proxy.
5. Run database migrations before opening traffic: with Compose, run `docker compose run --rm backend alembic upgrade head`; on another host, run `alembic upgrade head` as the release command. Check `https://<backend-host>/api/v1/health` and require `status: "ok"` with database connectivity.
6. Create the first administrator from a secure backend shell with `docker compose exec backend python -m backend.scripts.create_admin --email <admin-email> --full-name "<admin-name>"` (or omit `docker compose exec backend` on a direct host). The script prompts for a password. Do not use public registration to grant admin privileges.
7. Configure Ollama at a network-reachable URL if using Qwen. Install `qwen3.5:2b` on that Ollama host. Otherwise use `AI_PROVIDER=fallback` or configure a supported cloud provider secret.
8. Verify database connectivity, CORS preflight, frontend registration/login, user/admin authorization, upload persistence, identification, and assistant behavior from the deployed frontend.

### Render FastAPI Backend Deployment (Demo / Managed Host)

1. Connect the GitHub repository (`https://github.com/sameerjain9977-hub/FloraCure-v2.1.git`) in Render via **New + -> Blueprint** (auto-reads [`render.yaml`](../render.yaml)) or **New + -> Web Service** (`Python 3`).
2. **Build command** (uses CPU PyTorch wheels to avoid multi-GB CUDA downloads):
   `pip install --upgrade pip && pip install --extra-index-url https://download.pytorch.org/whl/cpu -r backend/requirements.txt`
3. **Start command** (migrates schema & seeds the 60-herb catalog automatically on boot):
   `alembic upgrade head && python -m backend.scripts.seed_herbs && uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT`
4. **Health check path:** `/api/v1/health`
5. **Required Render Environment Variables:**
   - `SECRET_KEY`: Random 32+ character string (`generateValue: true` in `render.yaml`)
   - `ENVIRONMENT`: `production`
   - `DEBUG`: `false`
   - `DATABASE_URL`: `sqlite:///./floracure_v2.db` (or `/var/data/floracure_v2.db` on a persistent disk; ephemeral on Free tier restarts)
   - `CORS_ORIGINS`: Exact Vercel URL, e.g. `https://flora-cure-v2-1.vercel.app`
   - `CORS_ORIGIN_REGEX`: `^https://.*\.vercel\.app$` (allows Vercel preview URLs over HTTPS)
   - `MODEL_CHECKPOINT_PATH`: `backend/app/ml/checkpoints/best_model.pt` *(Excluded from GitHub! Mount `best_model.pt` on a Render persistent disk and set this path, or `/api/v1/identify` will cleanly return HTTP 503 until weights are uploaded.)*
   - `MODEL_DEVICE`: `cpu`
   - `AI_PROVIDER`: `auto` (with `GEMINI_API_KEY` set for Gemini, or falls back cleanly to the grounded database engine)
6. **Vercel API URL Configuration:** Once Render gives you `https://<your-render-service>.onrender.com`, set `VITE_API_BASE_URL=https://<your-render-service>.onrender.com/api/v1` in Vercel Project Settings -> Environment Variables and redeploy Vercel.

### Separate Managed Backend Host / Docker Compose

Use `Dockerfile.backend` (port `8000`) or `docker compose up --build -d`. Set `SECRET_KEY` and `CORS_ORIGINS`, run `alembic upgrade head && python -m backend.scripts.seed_herbs`, and create the first administrator using `python -m backend.scripts.create_admin --email <admin-email> --full-name "<admin-name>"`.

## Local integration

For local split processes, run the backend on port `8001` and the frontend with `npm run dev`; Vite proxies API and upload paths to the backend. For a Docker Compose local run, set `SECRET_KEY` and start with `docker compose up --build`. The frontend API service uses the configured absolute API host when `VITE_API_BASE_URL` is set and resolves backend upload URLs against that host.
