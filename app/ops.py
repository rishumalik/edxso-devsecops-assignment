"""Reconciler for abandoned jobs, plus a synthetic check of the user path through the web tier."""
import os, time, uuid, httpx
from prometheus_client import Gauge, start_http_server
from core import db, log, settle
OK = Gauge("synthetic_ok", "1 if the frontend path works"); start_http_server(9100)
while True:
    try:
        with db() as c:
            stale = c.execute("SELECT id FROM jobs WHERE (status='running' AND updated<now()-interval '10 min') OR (status='queued' AND updated<now()-interval '60 min')").fetchall()
        for j in stale: settle(j["id"], False)
        page = httpx.get("http://web:8080/app.js").raise_for_status().text
        if "localhost" in page or "/api/generate" not in page: raise RuntimeError("bad frontend bundle")
        httpx.post("http://web:8080/api/generate", json={"product": "synthetic"}, headers={"Authorization": "Bearer " + os.environ["PROBE_TOKEN"], "Idempotency-Key": str(uuid.uuid4())}).raise_for_status()
        OK.set(1)
    except Exception as e:
        OK.set(0); log("probe_or_reconcile_failed", error=str(e))
    time.sleep(60)
