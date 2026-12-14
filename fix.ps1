# APB Patch Fix - one-command runner.
# Downloads this repo's files to a temp folder and runs fix.py from there.
# Everything fix.py does is visible in the repo - audit it before running!
$ErrorActionPreference = "Stop"
$dir = Join-Path $env:TEMP "apb-patch-fix"
New-Item -ItemType Directory -Path $dir -Force | Out-Null
$base = "https://raw.githubusercontent.com/eaxiumnet/apb-patch-fix/main"
foreach ($f in @("fix.py", "apb_proxy.py", "cleanup.ps1", "Patches.xml")) {
    Invoke-WebRequest "$base/$f" -OutFile (Join-Path $dir $f) -UseBasicParsing
}
$py = if (Get-Command py -ErrorAction SilentlyContinue) { "py" } elseif (Get-Command python -ErrorAction SilentlyContinue) { "python" } else { $null }
if (-not $py) {
    Write-Host "Python 3 not found - install from https://www.python.org/downloads/ (tick 'Add python.exe to PATH'), then run this again."
    Start-Process "https://www.python.org/downloads/"
    return
}
$args = if ($py -eq "py") { @("-3", (Join-Path $dir "fix.py")) } else { @((Join-Path $dir "fix.py")) }
& $py @args
