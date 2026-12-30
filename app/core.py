import os, json, time, logging, psycopg
from redis import Redis
from rq import Queue, Retry
from psycopg.rows import dict_row
redis = Redis.from_url(os.environ["REDIS_URL"]); queue = Queue("video", connection=redis); COST = 10
def db(): return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)
def log(event, **kw): logging.getLogger("app").warning(json.dumps({"ts": time.time(), "event": event, **kw}))
def enqueue(job_id):
    queue.enqueue("worker.generate", job_id, job_timeout=150, retry=Retry(max=2, interval=[10, 30]), on_failure="worker.failed")
def settle(job_id, ok):
    """Exactly-once: only the caller that moves the job out of an open state touches credits."""
    with db() as c:
        j = c.execute("UPDATE jobs SET status=%s, updated=now() WHERE id=%s AND status IN ('queued','running') RETURNING user_id",
                      ("succeeded" if ok else "failed", job_id)).fetchone()
        if j:
            c.execute("UPDATE users SET reserved=reserved-%s, credits=credits-%s WHERE id=%s", (COST, COST if ok else 0, j["user_id"]))
            log("settled", job_id=job_id, ok=ok)
