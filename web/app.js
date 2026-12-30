const $ = id => document.getElementById(id);
$("b").onclick = async () => {
  const headers = {Authorization: "Bearer " + $("t").value, "Content-Type": "application/json", "Idempotency-Key": crypto.randomUUID()};
  const r = await fetch("/api/generate", {method: "POST", headers, body: JSON.stringify({product: $("p").value})});
  if (!r.ok) return $("s").textContent = "Could not start: error " + r.status;
  const {job_id} = await r.json();
  const timer = setInterval(async () => {
    const j = await (await fetch("/api/jobs/" + job_id, {headers})).json();
    $("s").textContent = "Job " + job_id + ": " + j.status;
    if (["succeeded", "failed"].includes(j.status)) clearInterval(timer);
  }, 5000);
};
