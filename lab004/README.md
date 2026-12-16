# LAB-004 · What happens when a healthy API changes address?

Personal Docker Desktop exercise. See the [completed investigation](../docs/LAB-004.md). The table below gives expectations for a fresh run. Build the image using Lab 02 at the repository root before entering this directory.

Use the local images from LAB-003 (api-integration-labs-api:latest and nginx:stable-alpine, NGINX 1.27.3+). This standalone project uses its own network and synthetic orders. It never changes LAB-003. If the subnet overlaps another network or VPN, stop and select an unused private subnet consistently in compose.yaml and run.ps1. Do not remove other networks.

| Host port | Route | Baseline | After API replacement | After reload |
|---|---|---|---|---|
| 18011 | FastAPI direct | 200 | 200 | 200 |
| 18088 | NGINX static | 200 via .10 | 502 or 504 via .10 | 200 via .20 |
| 18089 | NGINX dynamic | 200 via .10 | 200 via .20 after convergence | 200 via .20 |

## Run

From the extracted directory in PowerShell, inspect run.ps1 and run it using the local execution policy. The script starts a fresh stack, replaces only the disposable API, checks both routes, then reloads NGINX to recover the static route. The stack stays up for inspection. If scripts are disabled, use the manual sequence below.

## Manual sequence

Use this directory only, with no other Compose project selected. Always specify the lab name.

~~~powershell
$env:LAB004_IP = '172.30.244.10'
docker compose -p alonarg12-lab004 up -d --wait
docker compose -p alonarg12-lab004 exec proxy nginx -t
function Show-LabRoutes {
    foreach ($port in 18011,18088,18089) {
        Write-Host "Port $port"
        curl.exe --noproxy '*' -i --max-time 10 "http://127.0.0.1:$port/health"
    }
}
Show-LabRoutes
~~~

Wait for three 200 responses before continuing. Write down both X-Lab-Upstream values.

~~~powershell
$env:LAB004_IP = '172.30.244.20'
docker compose -p alonarg12-lab004 up -d --no-deps --force-recreate --wait api
docker compose -p alonarg12-lab004 exec proxy getent hosts api
Show-LabRoutes
docker compose -p alonarg12-lab004 logs --tail 20 proxy
~~~

Retry the probes after a few seconds if DNS is still converging. Compare the DNS answer with the actual socket target in X-Lab-Upstream. A 5xx by itself cannot identify stale resolution. Save the output before the reload.

~~~powershell
docker compose -p alonarg12-lab004 exec proxy nginx -t
if ($LASTEXITCODE -eq 0) { docker compose -p alonarg12-lab004 exec proxy nginx -s reload }
Start-Sleep -Seconds 2
Show-LabRoutes
Remove-Item Env:LAB004_IP -ErrorAction SilentlyContinue
~~~

## Regression and cleanup

~~~powershell
py -3.12 ../verify.py 18088
py -3.12 ../verify.py 18089
docker compose -p alonarg12-lab004 down
~~~

## Interpretation

The static route resolves its literal target at configuration load. The other route uses shared upstream state and periodic resolution via Docker DNS. A reload refreshes both routes, so capture dynamic recovery first. The two routes share one NGINX process and one API. The short timeouts and diagnostic response headers are intended for this local experiment only.

[NGINX upstream resolution](https://nginx.org/en/docs/http/ngx_http_upstream_module.html#resolve) · [Docker DNS](https://docs.docker.com/engine/network/#dns-services)
