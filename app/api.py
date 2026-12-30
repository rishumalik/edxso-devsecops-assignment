import os, time, uuid, hashlib, hmac
from fastapi import FastAPI, Header, HTTPException, Request, Response, Depends
from pydantic import BaseModel, Field
from prometheus_client import Counter, Histogram, generate_latest
from rq import Worker
from core import db, log, enqueue, queue, redis, COST
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
REQ = Counter("http_requests_total", "Requests", ["route", "status"])
LAT = Histogram("http_request_seconds", "Latency", ["route"])
AUTHFAIL = Counter("auth_failures_total", "Rejected tokens")
TOKENS = {os.environ["ALICE_TOKEN"]: "alice", os.environ["BOB_TOKEN"]: "bob", os.environ["PROBE_TOKEN"]: "probe"}
@app.middleware("http")
async def observe(request: Request, call_next):
    rid, t = str(uuid.uuid4()), time.time(); request.state.rid = rid
    res = await call_next(request)
    route = getattr(request.scope.get("route"), "path", "unmatched")
    REQ.labels(route, res.status_code).inc(); LAT.labels(route).observe(time.time() - t)
    res.headers["X-Request-ID"] = rid; log("request", request_id=rid, route=route, status=res.status_code)
    return res
def user(authorization: str = Header("")):
    given = authorization.removeprefix("Bearer ").encode()
    for token, name in TOKENS.items():
        if hmac.compare_digest(given, token.encode()): return name
    AUTHFAIL.inc(); raise HTTPException(401, "unauthorized")
class Prompt(BaseModel):
    product: str = Field(min_length=1, max_length=200)
@app.post("/api/generate", status_code=202)
def generate(body: Prompt, request: Request, idempotency_key: str = Header(min_length=8, max_length=80), uid: str = Depends(user)):
    with db() as c:
        c.execute("SELECT 1 FROM users WHERE id=%s FOR UPDATE", (uid,))  # serialise per user
        old = c.execute("SELECT id FROM jobs WHERE user_id=%s AND idem=%s", (uid, idempotency_key)).fetchone()
        if old: return {"job_id": old["id"]}
        if not c.execute("UPDATE users SET reserved=reserved+%s WHERE id=%s AND credits-reserved>=%s RETURNING 1", (COST, uid, COST)).fetchone():
            raise HTTPException(402, "insufficient credits")
        jid = str(uuid.uuid4())
        c.execute("INSERT INTO jobs(id,user_id,idem,product) VALUES(%s,%s,%s,%s)", (jid, uid, idempotency_key, body.product))
    try: enqueue(jid)
    except Exception as e: log("enqueue_failed", job_id=jid, error=str(e))  # ops.py fails and releases it
    log("created", job_id=jid, request_id=request.state.rid)
    return {"job_id": jid}
@app.get("/api/jobs/{job_id}")
def job(job_id: uuid.UUID, uid: str = Depends(user)):
    with db() as c:
        j = c.execute("SELECT id,status FROM jobs WHERE id=%s AND user_id=%s", (str(job_id), uid)).fetchone()
    if not j: raise HTTPException(404, "not found")
    return j
@app.get("/metrics")
def metrics():
    with db() as c:
        rows = dict((r["status"], r["n"]) for r in c.execute("SELECT status, count(*) n FROM jobs WHERE updated>now()-interval '5 min' GROUP BY status"))
    extra = f"queue_length {len(queue)}\nworkers_alive {Worker.count(connection=redis)}\n"
    extra += "".join(f'jobs_recent{{status="{s}"}} {rows.get(s,0)}\n' for s in ("succeeded", "failed"))
    return Response(generate_latest() + extra.encode(), media_type="text/plain")
