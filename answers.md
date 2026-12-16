# Answer key

```powershell
$again = Invoke-WebRequest @params -UseBasicParsing
$again.StatusCode
$id = ($first.Content | ConvertFrom-Json).id
$id -eq ($again.Content | ConvertFrom-Json).id
$params.Body = '{"sku":"CR-42","quantity":3}'
try { Invoke-WebRequest @params -UseBasicParsing } catch { [int]$_.Exception.Response.StatusCode }
Invoke-RestMethod "$base/v1/orders/$id"
```

Expect 201 then 200 and True. A changed payload returns 409. The original still has quantity 2. A new key would represent a separate purchase. The lock covers both lookup and insert, so four matching attempts produce one 201 and three 200 responses.

With the API stopped, the direct port should refuse or reset the connection. The live proxy normally returns 502 when it cannot connect upstream. Inspect `docker compose logs --tail 20 proxy`. After recreation the old ID returns 404 because state was in memory. Rerun both port checks after recovery.
