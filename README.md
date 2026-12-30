# Video Generation Platform

## Running the Project

1. Copy the environment configuration file:

   `cp .env.example .env`

2. Update all placeholder values in `.env`. Ensure that the database passwords match wherever they are used.

3. Build and start the services:

   `docker compose up -d --build`

### Service Endpoints

- Application: `http://localhost:8080`
- Grafana: `http://localhost:3000`
- Prometheus: `http://localhost:9090`
- Prometheus Alerts: `http://localhost:9090/alerts`

### Rollback

To return to a previously tagged release:

`git checkout <last-good-tag> && docker compose up -d --build`

Note: Database schema changes are not automatically reverted during rollback.

## System Architecture

The application uses a containerized architecture with separate services for request handling, background processing, data storage, monitoring, and operational management.

### Architecture and Trust Boundaries

```mermaid
flowchart LR
 U[Browser: Untrusted] --> N[Nginx: Rate Limiting and Security Headers]
 subgraph Private Network
 N --> A[API: Authentication and Ownership Checks] --> D[(PostgreSQL)]
 A --> R[(Redis)] --> W[Background Worker] --> D
 O[Operations Service] --> N
 P[Prometheus] --> A
 P --> O
 G[Grafana] --> P
 end
```

## Credit Management and Job Processing

- Credits are reserved when a job is created.
- Credits are deducted after successful job completion.
- Reserved credits are released when a job fails after two retries.
- State transitions prevent duplicate credit settlement.
- The `Idempotency-Key` header prevents duplicate job submissions.
- The operations service identifies stale jobs, marks them as failed, and releases reserved credits.

## Security and Release Checks

The CI pipeline includes the following release checks:

**Blocking checks:**
- Localhost references in frontend code.
- Exposed secrets and credentials.
- Vulnerable dependencies.
- Critical fixable container image vulnerabilities.

**Warning checks:**
- High-severity container image vulnerabilities.

The CI workflow should be configured as a required status check in GitHub branch protection settings.

## Incident Response Procedure

1. **Triage:** Review alerts and application logs using the relevant `job_id`.
2. **Containment:** Roll back the deployment or stop the background worker if necessary.
3. **Evidence Preservation:** Export Docker logs and create a database backup.
4. **Remediation:** Rotate affected credentials and apply required security patches.
5. **Recovery:** Restart services and perform application health checks.
6. **Communication:** Inform affected users about the incident, its impact, and any applicable refunds.

## Known Limitations

- Nginx provides rate limiting, but distributed scraping is not fully prevented.
- HTTPS/TLS is not configured.
- A production-grade authentication system and administrative roles are not implemented.
- PostgreSQL currently uses a superuser account for application connections.
- Row-Level Security (RLS) is not configured.
- The probe checks application bundle content and API availability rather than performing a real browser-based test.
- Application metrics are accessible through port `8000` and should be restricted appropriately in production.

