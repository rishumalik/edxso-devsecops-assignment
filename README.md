# Fictional ad video studio
## Run
`cp .env.example .env`, replace every change-me (keep DB passwords matching), then `docker compose up -d --build`.
App :8080, Grafana :3000 (admin), Prometheus :9090/alerts.
Rollback: `git checkout <last-good-tag> && docker compose up -d --build`. Schema changes are not rolled back.
## Architecture and trust boundaries
```mermaid
flowchart LR
 U[Browser: untrusted] --> N[nginx: rate limit, headers]
 subgraph private network
 N --> A[API: auth, ownership] --> D[(Postgres)]
 A --> R[(Redis)] --> W[Worker] --> D
 O[ops: reconcile, probe] --> N
 P[Prometheus] --> A
 P --> O
 G[Grafana] --> P
 end
```
## Credits
Reserve on create, deduct on success, release on final failure (2 retries). State changes are guarded so settlement happens once; Idempotency-Key stops duplicate jobs. Stale jobs are failed and released by ops.py.
## Release gates
Block: localhost in web, secrets, vulnerable dependencies, critical fixable image CVEs. Warn: high image CVEs. Require this check in branch protection.
## Incident response
Triage (alert, logs by job_id), contain (roll back, stop worker), preserve (`docker compose logs > incident.log`, DB dump), remediate (rotate tokens, patch), recover (smoke test), communicate (affected users, status, refunds).
## Known limitations
No Cloudflare (nginx only; IP limits do not stop distributed scraping). No TLS, real login, admin role or RLS; the app connects as the Postgres superuser. Probe checks the bundle text and API, not a real browser. Metrics are reachable on localhost:8000.
## AI disclosure
Claude (Anthropic) generated the initial code and documents. Independently verified by me: TODO.
