# Renders the whole bakery walk on this PC. Stop it any time with Ctrl+C and run it again to carry on.
#   .\render.ps1 -Preview  ten quick pictures of the shop, to check the layout
#   .\render.ps1 -Test    three pictures only, to check the look and see how long the rest will take
#   .\render.ps1          everything
#   .\render.ps1 -Best    everything, larger and cleaner: about six times the work
param([switch]$Preview, [switch]$Best, [switch]$Test, [string]$Blender)
$ErrorActionPreference = "Stop"
$here = $PSScriptRoot; $assets = Join-Path $here "..\assets"; $work = Join-Path $here "out"
if (-not $Blender) {
  $places = "$env:ProgramFiles\Blender Foundation\*\blender.exe", "D:\Program Files\Blender Foundation\*\blender.exe", "D:\Blender Foundation\*\blender.exe", "D:\*\blender.exe", "D:\*\*\blender.exe", "${env:ProgramFiles(x86)}\Steam\steamapps\common\Blender\blender.exe", "D:\SteamLibrary\steamapps\common\Blender\blender.exe"
  $found = @(Get-ChildItem $places -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName)
  $onPath = Get-Command blender.exe -ErrorAction SilentlyContinue; if ($onPath) { $found += $onPath.Source }
  $Blender = $found | Sort-Object { if ((Get-Item $_).VersionInfo.ProductVersion -match '\d+\.\d+') { [version]$Matches[0] } else { [version]"0.0" } } | Select-Object -Last 1
}
if (-not $Blender -or -not (Test-Path $Blender)) { throw "Blender was not found. Run again with -Blender 'C:\path\to\blender.exe'" }
Write-Host "Using $Blender"
New-Item -ItemType Directory -Force $assets, $work | Out-Null
# Blender's temporary files, settings and graphics-card caches stay beside the renders, not on C:
$temp = Join-Path $work "temp"; New-Item -ItemType Directory -Force $temp, "$temp\blender" | Out-Null
$env:TEMP = $temp; $env:TMP = $temp; $env:BLENDER_USER_RESOURCES = "$temp\blender"; $env:OPTIX_CACHE_PATH = "$temp\optix"
$env:WALK_ASSETS = (Resolve-Path $assets).Path
$scene = Join-Path $work "store.blend"
function Run([string[]]$a) { & $Blender @a; if ($LASTEXITCODE -ne 0) { throw "Blender stopped with an error. The lines above say why." } }

if (-not (Test-Path (Join-Path $assets "polyhaven\credits.json"))) {
  Write-Host "Downloading the scanned models (about 180 MB)..."
  Run @("-b", "--factory-startup", "--python-exit-code", "1", "-P", (Join-Path $here "..\scripts\fetch_polyhaven.py"))
}
Copy-Item (Join-Path $here "kit\*") $assets -Recurse -Force
# When the scripts have changed, the old shop is rebuilt and its pictures are set aside
$stamp = (Get-ChildItem (Join-Path $here "*.py"), (Join-Path $here "kit\signs\*.png") | Sort-Object Name | ForEach-Object { (Get-FileHash $_.FullName).Hash }) -join ""
$stampFile = Join-Path $work "version.txt"
if (-not (Test-Path $stampFile) -or (Get-Content $stampFile -Raw).Trim() -ne $stamp) {
  if (Test-Path $scene) { Remove-Item $scene }
  foreach ($d in "final", "best", "send") { $old = Join-Path $work $d; if (Test-Path $old) { Rename-Item $old ("old-" + $d + "-" + (Get-Date -Format "yyyyMMdd-HHmmss")) } }
}
if (-not (Test-Path $scene)) {
  Write-Host "Building the shop..."
  Run @("-b", "--factory-startup", "--python-exit-code", "1", "-P", (Join-Path $here "storefront.py"), "--", $scene)
}
Set-Content $stampFile $stamp
if ($Preview) {
  $quick = Join-Path $work "preview"
  if (@(Get-ChildItem $quick -Filter "*.png" -ErrorAction SilentlyContinue | Where-Object Name -notlike "*.part.png").Count -ge 10) { Rename-Item $quick ("old-preview-" + (Get-Date -Format "yyyyMMdd-HHmmss")) }
  Run @("-b", $scene, "--python-exit-code", "1", "-P", (Join-Path $here "tour.py"), "--", $quick, "look")
  Write-Host "`nPreview pictures are in $quick" -ForegroundColor Green
  Invoke-Item $quick -ErrorAction SilentlyContinue
  return
}
$quality = if ($Best) { "best" } else { "final" }
$frames = Join-Path $work $quality
$job = @("-b", $scene, "--python-exit-code", "1", "-P", (Join-Path $here "tour.py"), "--", $frames, $quality)
if ($Test) {
  Run ($job + "try")
  Write-Host "`nTest pictures are in $frames" -ForegroundColor Green
  Invoke-Item $frames -ErrorAction SilentlyContinue
  return
}
Run $job
Run @("-b", "--factory-startup", "--python-exit-code", "1", "-P", (Join-Path $here "finish.py"), "--", $frames, (Join-Path $work "send"))
Compress-Archive -Path (Join-Path $work "send\*") -DestinationPath (Join-Path $work "bakery-walk.zip") -Force
Write-Host "`nDone. Send me this file: $(Join-Path $work 'bakery-walk.zip')" -ForegroundColor Green
