# Security assessment
Surface: web :8080 (/, /app.js, /api/generate, /api/jobs/{id}); API :8000 and /metrics (localhost); Grafana, Prometheus (localhost); Postgres, Redis (private). Roles: user, probe. No file storage or third parties.
| ID | Severity | Asset | Risk | Fix in code | Owner | Retest evidence |
|---|---|---|---|---|---|---|
| F1 | High | Job records | Cross-user read | Owner filter | Backend | TODO |
| F2 | Medium | API | Bulk requests | nginx limit | DevOps | TODO |
| F3 | High | DB | App is superuser | Open: least-privilege role, RLS | Backend | Open |
| F4 | Medium | /metrics | Unauthenticated on :8000 | Open | DevOps | Open |

F1 and F2 were designed in. For real before/after evidence, remove each control on a test branch, record the result, restore it and retest.
