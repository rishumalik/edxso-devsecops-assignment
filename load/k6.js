import http from "k6/http"; import {check} from "k6";
export const options = {scenarios: {burst: {executor: "per-vu-iterations", vus: 50, iterations: 4}}};
export default function () {
  const r = http.post("http://localhost:8000/api/generate", JSON.stringify({product: "load"}), {headers: {Authorization: `Bearer ${__ENV.TOKEN}`, "Content-Type": "application/json", "Idempotency-Key": `k6-${Date.now()}-${__VU}-${__ITER}`}});
  check(r, {accepted: x => x.status === 202});
}
