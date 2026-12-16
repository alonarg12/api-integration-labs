# LAB-005 · Expected outcomes

| Check | Expected | Diagnostic clue |
|---|---|---|
| GET /lab/health without key | 401 | The Key Auth plugin rejects the request before forwarding. |
| Same request with alpha | 200 | Kong strips /lab and FastAPI receives /health. |
| /unmapped/health with alpha | 404 | No configured route matches. Compare with an unknown order ID under a valid route. |
| /fault/health with alpha | 502 | Kong targets the API container on closed port 7999. Confirm connection refusal in Kong logs. A 502 alone does not prove the cause. |
| /quota/health with alpha three times | 200, 200, 429 | Two requests allowed per consumer in the same minute window. |
| /quota/health with beta | 200 | Independent consumer counter. |
| Change fault port to 8000 | 200 | The same logical request reaches the listening service. |

For the Postman exercise expect 201, then 200 with the original order ID, then 409. The API key identifies the caller. The idempotency key identifies a logical order. They have different purposes.

Inspect `docker compose logs --tail 60 kong edge api`. Compare timestamps, request path, upstream port and status. If every route returns 502, inspect edge-to-Kong connectivity before blaming FastAPI. LAB-004 showed a connection timeout to an old address. Here a closed port should refuse the connection promptly.
