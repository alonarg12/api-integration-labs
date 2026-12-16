$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
$previous = $env:LAB004_IP
function Invoke-LabCompose {
    $output = docker compose -p alonarg12-lab004 -f compose.yaml @args
    if ($LASTEXITCODE -ne 0) { throw "Compose failed: $args" }
    $output
}
function Test-LabRoute([int]$Port) {
    $lines = curl.exe --noproxy '*' -sS -i --max-time 10 "http://127.0.0.1:$Port/health"
    if ($LASTEXITCODE -ne 0) { throw "No HTTP response on $Port" }
    $status = ($lines[0] -split ' ')[1]
    $target = (($lines | Where-Object { $_ -like 'X-Lab-Upstream:*' }) -join '') -replace '^X-Lab-Upstream: *',''
    Write-Host "$Port HTTP $status $target"
    [pscustomobject]@{Code=$status; Target=$target}
}
function Wait-LabDynamic([string]$Address) {
    for ($i=0; $i -lt 10; $i++) {
        $result = Test-LabRoute 18089
        if ($result.Code -eq '200' -and $result.Target -eq "$($Address):8000") { return }
        Start-Sleep -Seconds 2
    }
    throw 'Dynamic upstream did not converge. Inspect the proxy logs.'
}
try {
    $env:LAB004_IP = '172.30.244.10'
    if (Invoke-LabCompose ps -a -q) { throw 'Existing LAB-004 detected. Save evidence and clean up before rerunning.' }
    Invoke-LabCompose up -d --wait
    Invoke-LabCompose exec -T proxy nginx -t
    $proxy = Invoke-LabCompose ps -q proxy
    Write-Host 'BASELINE'
    $direct = Test-LabRoute 18011
    $initial = Test-LabRoute 18088
    if ($direct.Code -ne '200' -or $initial.Code -ne '200' -or $initial.Target -ne '172.30.244.10:8000') { throw 'Unexpected baseline' }
    Wait-LabDynamic $env:LAB004_IP
    $env:LAB004_IP = '172.30.244.20'
    Invoke-LabCompose up -d --no-deps --force-recreate --wait api
    Write-Host 'AFTER API REPLACEMENT'
    Invoke-LabCompose exec -T proxy getent hosts api
    $direct = Test-LabRoute 18011
    $stale = Test-LabRoute 18088
    Wait-LabDynamic $env:LAB004_IP
    Invoke-LabCompose logs --tail 18 proxy
    if ($proxy -ne (Invoke-LabCompose ps -q proxy)) { throw 'Proxy container changed' }
    if ($direct.Code -ne '200' -or $stale.Target -ne '172.30.244.10:8000' -or $stale.Code -notin @('502','504')) { throw 'Stale address not confirmed. Preserve logs.' }
    Write-Host 'RECOVERY'
    Invoke-LabCompose exec -T proxy nginx -t
    Invoke-LabCompose exec -T proxy nginx -s reload
    Start-Sleep -Seconds 2
    $fixed = Test-LabRoute 18088
    if ($fixed.Code -ne '200' -or $fixed.Target -ne '172.30.244.20:8000') { throw 'Static recovery not confirmed' }
    Wait-LabDynamic $env:LAB004_IP
    Write-Host 'PASS. Run regression tests and clean up as described in README.md.'
} finally {
    $env:LAB004_IP = $previous
    Pop-Location
}
