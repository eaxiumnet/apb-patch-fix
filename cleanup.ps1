# APB Patch Fix - cleanup
# Removes ONLY our hosts line and stops our proxy. Leaves everything else alone.

$hosts = "$env:SystemRoot\System32\drivers\etc\hosts"

# 1) Remove the mirror line from the hosts file (all other lines kept).
$lines = Get-Content -LiteralPath $hosts -ErrorAction Stop
$kept = $lines | Where-Object { $_ -notmatch 'APB_PATCH_MIRROR' }
if ($kept.Count -ne $lines.Count) {
    [System.IO.File]::WriteAllLines($hosts, $kept)
    Write-Output "Hosts entry removed."
} else {
    Write-Output "Hosts entry not found (already clean)."
}

# 2) Stop the proxy if it is still running on port 80 and is ours.
$proxyPid = $null
foreach ($c in @(Get-NetTCPConnection -LocalPort 80 -State Listen -ErrorAction SilentlyContinue)) {
    if ($c.OwningProcess) { $proxyPid = $c.OwningProcess; break }
}
if ($proxyPid) {
    $cmd = (Get-CimInstance Win32_Process -Filter "ProcessId=$proxyPid" -ErrorAction SilentlyContinue).CommandLine
    if ($cmd -match 'apb_proxy') {
        Stop-Process -Id $proxyPid -Force -ErrorAction SilentlyContinue
        Write-Output "Proxy stopped (PID $proxyPid)."
    }
}

# 3) Flush the DNS cache so the hosts change takes effect immediately.
ipconfig /flushdns > $null
Write-Output "DNS cache flushed."
