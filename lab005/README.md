# LAB-005 · From NGINX to Kong Gateway

One local orders API, two synthetic consumers and three gateway routes. Trace which layer produced an HTTP error and verify that a single consumer can exhaust its quota without affecting another.

```mermaid
flowchart LR
    C[Postman or curl] --> N[NGINX 19088]
    N --> K[Kong DB-less]
    K -->|/lab| A[FastAPI 8000]
    K -->|/quota · 2 per minute| A
    K -->|/fault| F[Unused port 7999]
```

## Setup on Windows

Use Python 3.12, Docker Desktop with Linux containers and a free loopback port 19088. Run from the extracted directory. Internet access is needed for the first build. Only NGINX publishes a host port. Kong reads its local JSON on startup and has no Admin API listener.

```powershell
py -3.12 prepare.py
docker compose config --quiet
docker compose up -d --build --wait
docker compose ps
curl.exe --noproxy "*" -i http://127.0.0.1:19088/lab/health
```

An unauthenticated 401 is the first checkpoint. If startup fails, inspect `docker compose logs --tail 40 kong api edge`. Do not publish runtime/kong.json, its keys, request headers or an unreviewed transcript. Upload only the clean distribution files to GitHub.

## Exercises

1. Trace /lab/health through the edge and gateway. Predict the upstream path after Kong strips the prefix. Use the commands below to compare the three paths. Never use a real credential here.

```powershell
$base = 'http://127.0.0.1:19088'
$cfg = Get-Content .\runtime\kong.json -Raw | ConvertFrom-Json
$alpha = $cfg.consumers[0].keyauth_credentials[0].key
$headers = @{apikey=$alpha}
Invoke-RestMethod "$base/lab/health" -Headers $headers
foreach ($path in 'lab/health','unmapped/health','fault/health') {
    try { (Invoke-WebRequest "$base/$path" -Headers $headers -UseBasicParsing).StatusCode }
    catch { if ($_.Exception.Response) { [int]$_.Exception.Response.StatusCode } else { throw } }
}
```

2. Run `py -3.12 gateway_tests.py`. Save the status and timestamp, excluding key values. The program uses a fresh order key per test. Wait at least 61 seconds before repeating a quota test. A failed quota assertion on a repeat run may reflect earlier requests.
3. Compare the failure on /fault with the 504 in LAB-004. Confirm the attempted port in Kong logs. Check whether FastAPI received that request.
4. Optional Postman exercise. Set a local secret variable for alpha, use the apikey header, and POST to /lab/v1/orders with Content-Type application/json, Idempotency-Key order-005 and body `{"sku":"CR-42","quantity":2}`. Repeat unchanged, then change quantity to 3 with the same key.
5. From the lab005 directory run `py -3.12 recover005.py fix`. This updates only the fault target, recreates Kong and runs verify_recovery.py. Expect HTTP 200 on /fault/health. To repeat the repaired tests after 61 seconds use `py -3.12 verify_recovery.py`.
6. Optional rollback for another exercise: `py -3.12 recover005.py restore`. This reintroduces the closed port and runs the original checks. The prepare script preserves an existing local configuration.

[Closed incident](LAB-005-RCA.md) · [Results](evidence.md) · [Answer key](answers.md)

## Cleanup and limitations

Run `docker compose down` in this folder and close the PowerShell session. The generated configuration remains local. This lab uses HTTP over loopback, synthetic data, a single process and local counters. Orders disappear on API restart. The local quotas are not shared across gateway replicas. The deliberate failure route belongs only in an isolated practice environment.
