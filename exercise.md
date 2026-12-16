# Exercise · A missing order confirmation

**Objective** · Trace one logical order across retries and isolate a proxy failure. Allow 20 minutes.

Start the offline server in one terminal. In a second PowerShell terminal run the following. For Docker change 8010 to 8088.

```powershell
$base = 'http://127.0.0.1:8010'
$headers = @{'Idempotency-Key' = [guid]::NewGuid().ToString()}
$body = '{"sku":"CR-42","quantity":2}'
Invoke-RestMethod "$base/health"
$params = @{Uri="$base/v1/orders"; Method="Post"; Headers=$headers; ContentType="application/json"; Body=$body}
$first = Invoke-WebRequest @params -UseBasicParsing
$first.StatusCode
$first.Content
```

1. Assume the response was lost. Repeat the POST without generating a fresh key. Compare status and ID.
2. Change quantity to 3 with the same key. Record the status. Retrieve the first order and verify its quantity.
3. Run the eight contract tests. Explain why the parallel test expects one creation.
4. Docker only. Stop the API with `docker compose stop api`. Probe /health through ports 8011 and 8088. Record which layer still returns HTTP. Restore the stack with `docker compose down` then `docker compose up -d --wait`. Predict whether the first order still exists.

Keep the status, ID and observation for each attempt. Never use production data.
