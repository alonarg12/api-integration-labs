# LAB-003 | NGINX 504 during a controlled FastAPI shutdown

16 December 2026 · Docker Compose · NGINX 1.30.6 · Personal lab

**Status** — Closed. Both routes recovered without restarting or reloading NGINX.

## Impact and timeline (UTC)

| Time | Evidence |
|---|---|
| 20:32:27 | Direct GET /health via port 8011 returned 200 from Uvicorn. |
| 20:32:33 | Proxied GET /health via port 8088 returned 200 from NGINX. |
| Between checks | The operator ran `docker compose stop api`. Uvicorn completed shutdown and exited with code 0. The proxy stayed up. Direct curl returned exit code 7 without HTTP headers. |
| 20:34:01 | NGINX returned 504. Its error log identified a timeout while connecting to 172.22.0.2:8000. |
| 20:34:26 | A fresh configuration test failed to resolve api at default.conf line 4. |

## Root cause

Stopping the only API instance removed the available backend. The running proxy still attempted a TCP connection to the previously resolved address. It timed out before FastAPI could process the request. The host and proxy use different network paths, so their failure modes can differ. The timestamps do not establish request duration.

The later configuration test parsed the static proxy_pass target again. Its name resolution failure is a separate observation. It does not establish a DNS outage as the original cause.

## Recovery and regression results

I ran `docker compose up -d --no-deps --wait api`. Compose reported the API healthy in 3.7 seconds. The proxy stayed up throughout the exercise.

| Check | Observed result |
|---|---|
| Docker inspect and getent hosts api from the proxy | Both returned 172.22.0.2, matching the failed upstream |
| nginx -t | Syntax OK and configuration test successful |
| 20:37:44 UTC · direct GET /health | HTTP 200, status ok |
| 20:37:49 UTC · proxied GET /health | HTTP 200, status ok |
| python verify.py 8011 | 8/8 passed in 0.213 s |
| python verify.py 8088 | 8/8 passed in 0.100 s |

The same eight tests ran on each route, including concurrent retries and key conflicts. Suite times do not measure proxy overhead. The 228 seconds between the observed 504 and the verified proxy success are a sampling interval. The exact outage duration is unknown.

## What this proves

The existing upstream address worked again once the API returned. This run cannot establish whether the running proxy would discover a changed address. The fresh configuration check tested name resolution separately. Restarting the API cleared its in-memory state, so passing tests with fresh orders does not demonstrate persistence.

## Follow-up

Monitor the client-facing route alongside backend health. Log request ID, upstream address, connect time and total duration. Test service address changes separately from application slowness.
