# LAB-005 | HTTP 502 on a single Kong route

**Closed · Controlled fault injection and recovery**

Personal Docker lab · 16 December 2026 · Kong 3.9.5 in DB-less mode

## Finding

Kong matched /fault/health and attempted /health at 172.23.0.2:7999. Its error log recorded connection refused (111). Request ID ac9220017ac24f2f9c67d12c67e2477c links the error to the HTTP 502 access log at 23:37:53 UTC. The orders and quota services both target api:8000. The fault service deliberately uses port 7999. All three strip the route prefix and have retries disabled.

## Baseline results

| Scenario | Observed |
|---|---|
| Missing key / valid key / invalid key | 401 / 200 / 401 |
| Unmatched route | 404 |
| Closed upstream port | 502 |
| Alpha consumer, four calls at 23:39:40 UTC | 200, 200, 429, 429 |
| Beta consumer at 23:39:48 UTC | 200, one remaining |
| Automated suite | 8 contract tests in 0.131 s plus 8 gateway probes passed |

The alpha responses instructed a 20-second wait. Beta retained a separate quota in the same window. The quota applies only to /quota, with two requests per minute per consumer and local counters.

The first authenticated request reported 3160 ms proxy latency. Ten follow-up 200 responses averaged 0.4 ms proxy and 1.4 ms upstream latency. The initial spike remains unexplained.

## Recovery and verification

I changed only the fault service port from 7999 to 8000 and recreated Kong with its DB-less configuration. Compose reported Kong healthy after 6.4 seconds. The script compared container IDs for FastAPI and NGINX before and after the operation. Both IDs were unchanged. This timing describes startup, not measured downtime.

The recovered route returned HTTP 200 in the automated check. At 23:44:17 UTC a separate authenticated GET /fault/health returned HTTP 200 and `{"status":"ok"}`. Kong's access log contained the same request ID as the response, `365dab1e86bb5867b2ac795df95d780d`. The response reported 1 ms of proxy latency and 2 ms of upstream latency.

All eight order contract tests and eight gateway probes passed again. The only changed expectation was the fault route, from 502 to 200. The quota test still rejected the third Alpha request and allowed Beta. The 0.212 s test time covers the eight contract tests only.

## Prevention

Validate each declared service port against the actual container listener and probe each public route after deployment. A successful backend health check alone missed this route-specific failure. Correlate gateway request IDs with the error log before changing timeouts.

[Evidence](evidence.md) · [Reproduction and rollback](README.md)
