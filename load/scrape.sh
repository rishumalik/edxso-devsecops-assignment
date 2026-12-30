#!/bin/sh
# Own local demo only: 100 rapid requests through the edge; expect many 429s.
for i in $(seq 100); do curl -s -o /dev/null -w '%{http_code}\n' http://localhost:8080/api/jobs/x & done | sort | uniq -c; wait
