# Renders the whole bakery walk on this PC. Stop it any time with Ctrl+C and run it again to carry on.
#   .\render.ps1 -Test    three pictures only, to check the look and see how long the rest will take
#   .\render.ps1          everything
param([switch]$Test, [string]$Blender)
$ErrorActionPreference = "Stop"
$here = $PSScriptRoot; $assets = Join-Path $here "..\assets"; $work = Join-Path $here "out"
if (-not $Blender) {
  $Blender = Get-ChildItem "$env:ProgramFiles\Blender Foundation\*\blender.exe" -ErrorAction SilentlyContinue | Sort-Object { [version]($_.VersionInfo.ProductVersion -replace '[^\d.].*$','') } | Select-Object -Last 1 -ExpandProperty FullName
}
if (-not $Blender -or -not (Test-Path $Blender)) { throw "Blender was not found. Run again with -Blender 'C:\path\to\blender.exe'" }
Write-Host "Using $Blender"
New-Item -ItemType Directory -Force $assets, $work | Out-Null
$env:WALK_ASSETS = (Resolve-Path $assets).Path
$scene = Join-Path $work "store.blend"
function Run([string[]]$a) { & $Blender @a; if ($LASTEXITCODE -ne 0) { throw "Blender stopped with an error. The lines above say why." } }

if (-not (Test-Path (Join-Path $assets "polyhaven\credits.json"))) {
  Write-Host "Downloading the scanned models (about 180 MB)..."
  Run @("-b", "--factory-startup", "--python-exit-code", "1", "-P", (Join-Path $here "..\scripts\fetch_polyhaven.py"))
}
Copy-Item (Join-Path $here "kit\*") $assets -Recurse -Force
if (-not (Test-Path $scene)) {
  Write-Host "Building the shop..."
  Run @("-b", "--factory-startup", "--python-exit-code", "1", "-P", (Join-Path $here "storefront.py"), "--", $scene)
}
$frames = Join-Path $work "final"
$job = @("-b", $scene, "--python-exit-code", "1", "-P", (Join-Path $here "tour.py"), "--", $frames, "final")
if ($Test) {
  Run ($job + "try")
  Write-Host "`nTest pictures are in $frames" -ForegroundColor Green
  Invoke-Item $frames
  return
}
Run $job
Run @("-b", "--factory-startup", "--python-exit-code", "1", "-P", (Join-Path $here "finish.py"), "--", $frames, (Join-Path $work "send"))
Compress-Archive -Path (Join-Path $work "send\*") -DestinationPath (Join-Path $work "bakery-walk.zip") -Force
Write-Host "`nDone. Send me this file: $(Join-Path $work 'bakery-walk.zip')" -ForegroundColor Green
