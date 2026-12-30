import os, random, time
from core import db, log, settle
def generate(job_id):
    with db() as c:
        j = c.execute("UPDATE jobs SET status='running', updated=now() WHERE id=%s AND status IN ('queued','running') RETURNING id", (job_id,)).fetchone()
    if not j: return
    log("started", job_id=job_id)
    time.sleep(random.uniform(30, 90))
    if random.random() < float(os.getenv("FAIL_RATE", "0.05")): raise RuntimeError("simulated provider error")
    settle(job_id, True)
def failed(job, connection, etype, value, tb):
    log("attempt_failed", job_id=job.args[0], error=str(value), retries_left=job.retries_left)
    if not job.retries_left: settle(job.args[0], False)
