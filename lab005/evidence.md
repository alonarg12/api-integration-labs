# LAB-005 | Recorded observations

Manual probes and automated runs transcribed from the operator's PowerShell session on 16 December 2026. Times are UTC. No consumer keys are included.

| Time | Path | HTTP | Evidence |
|---|---|---:|---|
| 23:35:48 | /lab/health | 401 | Missing key |
| 23:37:35 | /lab/health | 200 | Valid key |
| 23:37:40 | /lab/health | 401 | Invalid test key |
| 23:37:48 | /unmapped/health | 404 | No route matched |
| 23:37:53 | /fault/health | 502 | Connection refused at 172.23.0.2:7999 |
| 23:39:40 | /quota/health | 200, 200, 429, 429 | Alpha, Retry-After 20 seconds |
| 23:39:48 | /quota/health | 200 | Beta, one request remaining |
| 23:44:17 | /fault/health | 200 | Repaired target api:8000 |

| Suite | Contract tests | Contract time | Gateway probes | Expected fault status |
|---|---:|---:|---:|---:|
| Baseline | 8/8 | 0.131 s | 8/8 | 502 |
| Recovery | 8/8 | 0.212 s | 8/8 | 200 |

## Follow-up samples on /lab/health

All ten requests returned 200. Each column below is in milliseconds. The initial 3160 ms proxy reading is separate.

| Sample | Proxy | Upstream |
|---|---:|---:|
| 1 | 1 | 1 |
| 2 | 0 | 1 |
| 3 | 1 | 1 |
| 4 | 0 | 2 |
| 5 | 0 | 2 |
| 6 | 0 | 2 |
| 7 | 0 | 1 |
| 8 | 1 | 1 |
| 9 | 1 | 1 |
| 10 | 0 | 2 |
