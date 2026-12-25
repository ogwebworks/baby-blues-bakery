# Renders the whole bakery walk on this PC. Stop it any time with Ctrl+C and run it again to carry on.
#   .\render.ps1 -Preview  ten quick pictures of the shop, to check the layout
#   .\render.ps1 -Test    three pictures only, to check the look and see how long the rest will take
#   .\render.ps1          everything
#   .\render.ps1 -Best    everything, larger and cleaner: about six times the work
#   .\render.ps1 -FullHD  only the walk, in full HD: three frames to look at, then a complete walk, then the frames in between
#   .\render.ps1 -FullHD -Upload ogwebworks    the same, and puts each part on GitHub as that user when it is done
param([switch]$Preview, [switch]$Best, [switch]$Test, [switch]$FullHD, [string]$Upload, [string]$Blender)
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
$parts = "storefront.py", "cakes.py", "pastries.py", "fixtures.py", "surfaces.py", "tour.py" | ForEach-Object { Join-Path $here $_ }
$stamp = (Get-ChildItem ($parts + (Join-Path $here "kit\signs\*.png")) | Sort-Object Name | ForEach-Object { (Get-FileHash $_.FullName).Hash }) -join ""
$stampFile = Join-Path $work "version.txt"
if (-not (Test-Path $stampFile) -or (Get-Content $stampFile -Raw).Trim() -ne $stamp) {
  if (Test-Path $scene) { Remove-Item $scene }
  foreach ($d in "final", "best", "send", "hd", "send-hd") { $old = Join-Path $work $d; if (Test-Path $old) { Rename-Item $old ("old-" + $d + "-" + (Get-Date -Format "yyyyMMdd-HHmmss")) } }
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
if ($FullHD) {
  $frames = Join-Path $work "hd"; $send = Join-Path $work "send-hd"; $repo = Join-Path $work "upload-hd"; $remote = "https://$Upload@github.com/ogwebworks/baby-blues-bakery.git"
  New-Item -ItemType Directory -Force $send | Out-Null
  $free = (Get-Item $work).PSDrive.Free; if ($free -and $free -lt 4GB) { throw "Only $([math]::Round($free / 1GB, 1)) GB is free on this drive and the pictures need about 4. Make some room and run this again." }
  # Keeps the PC awake while this window is open; the screen may still switch off
  try { Add-Type -Name Awake -Namespace Walk -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint f);'; [Walk.Awake]::SetThreadExecutionState([uint32]2147483649) | Out-Null } catch { Write-Host "Could not keep the PC awake. Please switch off sleep in Windows settings." -ForegroundColor Yellow }
  function Git-Here { & git "--git-dir=$repo" "--work-tree=$send" -c user.name=render -c user.email=render@example.invalid -c core.autocrlf=false -c http.postBuffer=524288000 @args }
  # Every file is a commit of its own. If they can't go up together, they go up one by one, and a second try carries on from there.
  function Send-Up([string]$what) {
    if (-not $Upload) { return $false }
    foreach ($f in Get-ChildItem $send -Recurse -File) { Git-Here add -A $f.FullName | Out-Host; Git-Here diff --cached --quiet; if ($LASTEXITCODE -ne 0) { Git-Here commit -q -m "$($f.Name) ($what)" | Out-Host } }
    foreach ($try in 1..3) {
      Git-Here push $remote "+HEAD:refs/heads/renders-hd" | Out-Host; if ($LASTEXITCODE -eq 0) { Git-Here update-ref refs/walk/sent HEAD; return $true }
      Write-Host "That did not go through in one go. Sending the files one at a time." -ForegroundColor Yellow; $all = $true
      foreach ($c in @(Git-Here rev-list --reverse "refs/walk/sent..HEAD")) { Git-Here push -q $remote "+${c}:refs/heads/renders-hd" | Out-Host; if ($LASTEXITCODE -eq 0) { Git-Here update-ref refs/walk/sent $c } else { $all = $false; break } }
      if ($all) { return $true }
      if ($try -lt 3) { Write-Host "The upload did not go through. Trying again in a minute." -ForegroundColor Yellow; Start-Sleep 60 }
    }
    return $false
  }
  if ($Upload) {
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw "Git was not found, so nothing can be uploaded. Install it, or run again without -Upload." }
    if (-not (Test-Path $repo)) { & git init -q --bare $repo; Git-Here commit -q --allow-empty -m "Full HD walk"; Git-Here update-ref refs/walk/sent HEAD }
    Write-Host "Checking that this PC may upload. If a GitHub window opens, sign in as $Upload."
    Git-Here push --dry-run $remote "+HEAD:refs/heads/renders-hd"; if ($LASTEXITCODE -ne 0) { throw "GitHub did not accept the sign-in as $Upload. Nothing has been rendered yet. Run the same line again to try once more." }
  }
  $n = 0
  foreach ($part in "first", "one", "two") {
    Write-Host ("`n" + @("THREE FRAMES TO LOOK AT", "PART 1 OF 2: a complete walk in full HD", "PART 2 OF 2: the frames in between, for smoother movement")[$n]) -ForegroundColor Cyan
    # If Blender crashes in the night, it starts again and carries on with the next picture. It gives up after five crashes without a new picture.
    $crashes = 0; $have = -1
    while ($true) {
      try { Run @("-b", $scene, "--python-exit-code", "1", "-P", (Join-Path $here "tour.py"), "--", $frames, "hd", $part); break } catch {
        $now = @(Get-ChildItem $frames -Recurse -Filter "*.png" -ErrorAction SilentlyContinue | Where-Object Name -notlike "*.part.png").Count
        if ($now -gt $have) { $crashes = 0; $have = $now }; $crashes++; if ($crashes -ge 5) { throw }
        Write-Host "Blender stopped. Starting it again; the finished pictures are kept." -ForegroundColor Yellow; Start-Sleep 10
      }
    }
    $pack = @("-b", "--factory-startup", "--python-exit-code", "1", "-P", (Join-Path $here "finish.py"), "--", $frames, $send); if ($part -eq "first") { $pack += "first" }
    try { Run $pack } catch { if ($part -eq "first") { throw }; Write-Host "`nPacking part $n did not work, but every picture is kept. Send Claude a screenshot of the lines above." -ForegroundColor Red; $n++; continue }
    $up = Send-Up $part
    if ($part -eq "first") { try { Invoke-Item (Join-Path $send "first") } catch { Write-Host "Have a look at the pictures in $(Join-Path $send 'first')" } }
    elseif ($up) { Write-Host "`nPART $n IS DONE AND UPLOADED. You can tell Claude now." -ForegroundColor Green }
    else { Write-Host "`nPART $n IS DONE. The files are in $send" -ForegroundColor Green; if ($Upload) { Write-Host "They are not uploaded yet. Running the same line again later sends them." -ForegroundColor Yellow } }
    if ($n -eq 1) { Write-Host "Part 2 starts by itself. You may stop it at any time with Ctrl+C; the walk is already complete." }
    $n++
  }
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
