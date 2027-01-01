# Video Generation Platform

A containerized demo application for submitting video-generation jobs, processing them in the background, and monitoring the services.

## Prerequisites

- Docker Engine
- Docker Compose plugin
- Git

The commands below are suitable for a Linux terminal. Run them from the repository root.

## Run locally

1. Clone the repository and enter the project directory:

   ```bash
   git clone https://github.com/rishumalik/edxso-devsecops-assignment.git
   cd edxso-devsecops-assignment
   ```

2. Create the local environment file:

   ```bash
   cp .env.example .env
   ```

3. Edit `.env`. Replace every `change-me` value with a unique value. The password in `DB_PASSWORD` must match the password in `DATABASE_URL`. Set a separate strong value for `GRAFANA_PASSWORD`. Keep this file private; it is ignored by Git.

   You can generate random values on Linux with:

   ```bash
   openssl rand -hex 32
   ```

4. Build and start the services:

   ```bash
   docker compose up -d --build
   ```

5. Check service status:

   ```bash
   docker compose ps
   ```

PostgreSQL and Redis have health checks. The API, worker, and operations service wait for those dependencies to become healthy.

## Service endpoints

| Service | URL | Notes |
|---|---|---|
| Web application | http://localhost:8080 | Nginx serves the frontend and proxies `/api/` to the API. |
| API | http://localhost:8000 | Bound to localhost; includes the `/metrics` endpoint. |
| Prometheus | http://localhost:9090 | Metrics and targets. |
| Grafana | http://localhost:3000 | Sign in as `admin`; use `GRAFANA_PASSWORD` from your local `.env`. |

The Prometheus alerts page is available at http://localhost:9090/alerts when alert rules are configured.

## Smoke tests

Check the frontend and API metrics endpoint:

```bash
curl -i http://localhost:8080/
curl -i http://localhost:8000/metrics
```

Submit a test job through Nginx. Replace the placeholder with the local `ALICE_TOKEN` value from `.env`; do not paste real tokens into documentation, source control, or issue reports.

```bash
curl -i -X POST http://localhost:8080/api/generate \
  -H "Authorization: Bearer YOUR_ALICE_TOKEN" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: local-test-001" \
  -d '{"product":"Test Product"}'
```

A successful submission returns HTTP `202 Accepted` and a JSON response containing a `job_id`. Reuse of an idempotency key is intended to prevent duplicate job submissions.

Inspect service logs:

```bash
docker compose logs --tail=50 api
docker compose logs --tail=50 worker
docker compose logs --tail=50 web
docker compose logs --tail=50 ops
```

## Architecture and trust boundaries

The browser is treated as untrusted. Nginx serves the frontend, applies request rate limiting and security headers, and forwards API requests to the API service. The API validates bearer tokens and creates jobs in PostgreSQL and Redis. The worker consumes queued jobs and updates job state. The operations service checks for stale jobs and probes the web/API path. Prometheus collects metrics, and Grafana displays them.

```mermaid
flowchart LR
    U[Browser - untrusted] --> N[Nginx - rate limit and headers]

    subgraph Docker network
        N --> A[API - token validation]
        A --> D[(PostgreSQL)]
        A --> R[(Redis)]
        R --> W[Worker]
        W --> D
        O[Operations service] --> N
        P[Prometheus] --> A
        P --> O
        G[Grafana] --> P
    end
```

## Credits and job processing

- Credits are reserved when a job is accepted.
- Credits are deducted when a job succeeds.
- Reserved credits are released when a job reaches a final failed state.
- Job state transitions guard credit settlement against being applied more than once.
- The `Idempotency-Key` header is used to prevent duplicate submissions.
- The operations service identifies stale jobs and reconciles them as failed.

The worker is configured with retries. The exact retry and failure behaviour is implemented in the application code.

## Security and CI checks

The GitHub Actions workflow runs checks for:

- Accidental localhost references in frontend files.
- Exposed secrets using Gitleaks.
- Python dependency vulnerabilities using `pip-audit`.
- Container image vulnerabilities using Trivy.

The workflow fails for critical fixable image vulnerabilities. The high-severity Trivy step reports findings but does not currently set an explicit failing exit code.

Configure the workflow check as a required status check in GitHub branch protection if that enforcement is desired; the workflow file alone does not enable branch protection.

Do not commit `.env`, real credentials, access tokens, database dumps, or incident logs containing secrets.

## Incident response

1. **Triage:** Check alerts and inspect the relevant service logs. Use the job ID to correlate application events.
2. **Containment:** If necessary, stop the worker with `docker compose stop worker`. For a deployment rollback, use a previously validated Git tag (see below).
3. **Preserve evidence:** Save logs and take a database backup before making destructive changes.

   ```bash
   docker compose logs --no-color > incident.log
   docker compose exec -T db pg_dump -U postgres postgres > db-backup.sql
   ```

   Store evidence securely. Logs and database dumps may contain sensitive information; do not commit them to Git.

4. **Remediate:** Rotate affected credentials, update vulnerable dependencies or images, and rebuild.
5. **Recover:** Start services and repeat the smoke tests above.
6. **Communicate:** Document impact, actions taken, and any required user follow-up.

## Release and rollback

After verifying a working version, create and push a release tag:

```bash
git tag -a v1.0.0 -m "Known-good release"
git push origin v1.0.0
```

To roll back to an existing tag, first list available tags and choose the known-good version:

```bash
git tag --list
git switch --detach v1.0.0
docker compose up -d --build
```

Replace `v1.0.0` with the tag you selected. To return to the main branch afterwards, run `git switch main` and update it with `git pull`.

A code rollback does not automatically reverse PostgreSQL schema or data changes. Back up the database before releases that change the schema. Do not use `docker compose down -v` for routine rollback; it removes named volumes and can delete persistent database and Redis data.

## Known limitations

- Nginx rate limiting is IP-based and does not prevent distributed abuse.
- HTTPS/TLS is not configured; this setup is for local development, not direct public production use.
- The application uses bearer tokens rather than a production identity provider or full user-management system.
- The application database connection currently uses the PostgreSQL superuser.
- PostgreSQL Row-Level Security (RLS) is not configured.
- The operations probe checks frontend bundle content and makes an API request; it is not a real browser end-to-end test.
- The API metrics endpoint is published on localhost port 8000. Keep it restricted to trusted local access.
