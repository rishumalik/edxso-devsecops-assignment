# Blameless postmortem (fictional incident)
**Summary.** A manual Friday release shipped a frontend calling `http://localhost:8000/api`. Generate failed 10:20 to 14:10 (3h50m).
**Impact.** 312 failed generations, credits deducted and not refunded. Number of users: unknown.
**Root cause.** Environment-specific API URL built into the bundle, with no build check or post-deploy test. The brief does not explain how credits were deducted if calls never reached the API; check server logs and the ledger to resolve this.
**Detection gap.** No synthetic test or alert; first complaint at 12:40, 2h20m after the first known failure.
**Timeline (IST).** 10:05 deploy; 10:20 failures; 12:40 WhatsApp complaint; 13:30 cause found; 14:10 manual restore.
| Action | Owner (role) | Priority |
|---|---|---|
| Relative API URL and CI localhost block | Frontend | P0 |
| Post-deploy browser smoke test with auto rollback | DevOps | P0 |
| Deduct only on success, append-only credit ledger | Backend | P0 |
| Synthetic alert with on-call routing | DevOps | P1 |
| Automated, approved releases; no unattended Friday deploys | Eng lead | P1 |
**Reconciliation.** Export debits from 10:05 to 14:10, match each to a successful output, list unmatched ones by user, check for earlier refunds, issue one refund per debit keyed on its ID, confirm the total against the 312, then notify users.
**Prevention.** The CI check blocks this URL; a smoke test stops the release; the 2-minute synthetic alert targets detection within 5 minutes.
