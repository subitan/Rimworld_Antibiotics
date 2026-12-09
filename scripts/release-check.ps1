<#
.SYNOPSIS
  Release gate: loads this mod in the installed RimWorld and fails on load errors.

.DESCRIPTION
  1. Refuses to run if the shipped folders (About, Defs, Patches, Textures, Languages, Sounds)
     have uncommitted or untracked files, because RimWorld uploads the mod folder as it is.
  2. Runs scripts/validate_mod.py against the game's own Data folder.
  3. Backs up ModsConfig.xml, activates only Core (plus the official expansions with
     -IncludeExpansions) and this mod, starts RimWorld, waits until loading has finished,
     closes the game, and always restores ModsConfig.xml. "Finished" is detected with a
     temporary marker Defs file (see $MarkerFile below), which also proves the game loaded this
     folder rather than a Workshop copy with the same packageId.
  4. Scans Player.log and fails on any [Verse] error, or any error or warning that names this
     mod's packageId, folder or defs.

  A copy of the log and a summary are kept under %TEMP%\rimworld-release-check\ (outside the
  mod folder, so they are never uploaded). RimWorld must be closed before you run this.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\release-check.ps1
  powershell -ExecutionPolicy Bypass -File scripts\release-check.ps1 -IncludeExpansions
#>
[CmdletBinding()]
param(
    [string]$GameDir,
    [switch]$IncludeExpansions,
    [switch]$AllowDirty,
    [int]$TimeoutSec = 600,
    # Loading counts as finished when the log has stopped growing for this long.
    [int]$SettleSec = 30
)

$ErrorActionPreference = 'Stop'
$ModRoot = Split-Path -Parent $PSScriptRoot
if (-not $GameDir) { $GameDir = (Resolve-Path (Join-Path $ModRoot '..\..')).Path }
$Exe = Join-Path $GameDir 'RimWorld.exe'
$UserDir = Join-Path $env:USERPROFILE 'AppData\LocalLow\Ludeon Studios\RimWorld by Ludeon Studios'
$ModsConfig = Join-Path $UserDir 'Config\ModsConfig.xml'
$Backup = "$ModsConfig.release-check.bak"
$LogFile = Join-Path $UserDir 'Logs\Player.log'
$OutDir = Join-Path $env:TEMP 'rimworld-release-check'

# Fail throws so that the finally block restoring ModsConfig.xml always runs; the trap turns it
# into exit code 1.
function Fail([string]$msg) { throw "FAIL: $msg" }
trap { Write-Host $_ -ForegroundColor Red; exit 1 }
function Step([string]$msg) { Write-Host "== $msg" -ForegroundColor Cyan }

if (-not (Test-Path $Exe)) { Fail "RimWorld.exe not found in $GameDir (pass -GameDir)" }
if (Get-Process -Name RimWorld -ErrorAction SilentlyContinue) { Fail 'RimWorld is running. Close it and run this again.' }
if (Test-Path $Backup) { Fail "$Backup exists: a previous run did not finish. Check ModsConfig.xml, then delete the backup." }

[xml]$about = Get-Content -Raw -Encoding UTF8 (Join-Path $ModRoot 'About\About.xml')
$PackageId = $about.ModMetaData.packageId.Trim()
$ModVersion = (Get-Content -Raw (Join-Path $ModRoot 'Version.txt')).Trim()
$GameVersion = (Get-Content -Raw (Join-Path $GameDir 'Version.txt')).Trim()
$Commit = (git -C $ModRoot rev-parse --short HEAD).Trim()

Step "Antibiotics $ModVersion ($Commit) on RimWorld $GameVersion"

Step 'Working tree'
$dirty = git -C $ModRoot status --porcelain --untracked-files=all -- About Defs Patches Textures Languages Sounds
if ($dirty) {
    $dirty | ForEach-Object { Write-Host "  $_" }
    if (-not $AllowDirty) { Fail 'uncommitted files in shipped folders would be uploaded. Commit, stash or move them (or pass -AllowDirty for a test run that cannot be released).' }
    Write-Host '  -AllowDirty given: this run does not qualify a release.' -ForegroundColor Yellow
}

Step 'Static checks'
if (Get-Command py -ErrorAction SilentlyContinue) { $py = 'py'; $pyArgs = @('-3', '-I') } else { $py = 'python'; $pyArgs = @('-I') }
& $py @pyArgs (Join-Path $PSScriptRoot 'validate_mod.py') --game-data (Join-Path $GameDir 'Data')
if ($LASTEXITCODE -ne 0) { Fail 'validate_mod.py reported errors' }

# Words that mark a log line as being about this mod.
$defNames = Get-ChildItem (Join-Path $ModRoot 'Defs') -Recurse -Filter *.xml |
    ForEach-Object { ([xml](Get-Content -Raw -Encoding UTF8 $_.FullName)).SelectNodes('//defName') } |
    ForEach-Object { $_.InnerText.Trim() } | Sort-Object -Unique
$markers = @($PackageId, (Split-Path -Leaf $ModRoot)) + $defNames
$markerRegex = ($markers | ForEach-Object { '\b' + [regex]::Escape($_) + '\b' }) -join '|'

# A temporary Defs file with two deliberately broken defs. The game logs both, which shows that
# it loaded this folder (not a Workshop copy with the same packageId) and how far loading got:
# the XML error comes while defs are read, the config error after references are resolved,
# near the end of loading. The game logs nothing after a clean load, so without these a quiet
# log can't be told apart from a load that is still running.
$MarkerFile = Join-Path $ModRoot 'Defs\zz_ReleaseCheckMarker.xml'
$MarkerXml = 'ReleaseCheckMarkerXml'
$MarkerConfig = 'ReleaseCheckMarkerConfig'

Step 'Configure mods'
Copy-Item $ModsConfig $Backup
$proc = $null
try {
    @"
<?xml version="1.0" encoding="utf-8"?>
<!-- Written by scripts/release-check.ps1 and deleted when it finishes. Never commit this file. -->
<Defs>
  <HediffDef>
    <defName>$MarkerXml</defName>
    <label>release check marker</label>
    <releaseCheckNoSuchField>1</releaseCheckNoSuchField>
  </HediffDef>
  <ThingDef>
    <defName>$MarkerConfig</defName>
  </ThingDef>
</Defs>
"@ | Set-Content -Encoding UTF8 $MarkerFile

    [xml]$cfg = Get-Content -Raw -Encoding UTF8 $ModsConfig
    $active = $cfg.ModsConfigData.activeMods
    $active.RemoveAll()
    $ids = @('ludeon.rimworld')
    if ($IncludeExpansions) { $ids += @($cfg.ModsConfigData.knownExpansions.li) }
    $ids += $PackageId
    foreach ($id in $ids) { $li = $cfg.CreateElement('li'); $li.InnerText = $id; [void]$active.AppendChild($li) }
    $cfg.Save($ModsConfig)
    Write-Host "  active: $($ids -join ', ')"

    Step 'Start RimWorld'
    $started = Get-Date
    $proc = Start-Process -FilePath $Exe -WorkingDirectory $GameDir -PassThru
    $lastSize = -1; $lastChange = Get-Date; $ready = $false
    while (((Get-Date) - $started).TotalSeconds -lt $TimeoutSec) {
        Start-Sleep -Seconds 2
        if ($proc.HasExited) { Fail "RimWorld exited during loading (code $($proc.ExitCode)). See $LogFile" }
        if (-not (Test-Path $LogFile) -or (Get-Item $LogFile).LastWriteTime -lt $started) { continue }
        $size = (Get-Item $LogFile).Length
        if ($size -ne $lastSize) { $lastSize = $size; $lastChange = Get-Date; continue }
        $reachedEnd = Select-String -Path $LogFile -Pattern $MarkerConfig -SimpleMatch -Quiet
        if ($reachedEnd -and ((Get-Date) - $lastChange).TotalSeconds -ge $SettleSec) { $ready = $true; break }
    }
    if (-not $ready) {
        Fail ("loading did not reach the end within $TimeoutSec s: the config-error marker never appeared in the log. " +
              "Either loading is stuck or slow (raise -TimeoutSec), or the game loaded another copy of $PackageId (e.g. a Workshop subscription) instead of this folder.")
    }
    if (-not (Select-String -Path $LogFile -Pattern $MarkerXml -SimpleMatch -Quiet)) {
        Fail "the XML-error marker never appeared, so this folder's Defs may not be the ones the game loaded"
    }
    Write-Host ("  loading finished and the log settled after {0:N0} s" -f ((Get-Date) - $started).TotalSeconds)
}
finally {
    Remove-Item $MarkerFile -ErrorAction SilentlyContinue
    if ($proc -and -not $proc.HasExited) {
        Stop-Process -Id $proc.Id -Force
        $proc.WaitForExit(30000) | Out-Null
    }
    Copy-Item $Backup $ModsConfig -Force
    Remove-Item $Backup
    Write-Host '  ModsConfig.xml restored'
}

Step 'Scan log'
New-Item -ItemType Directory -Force $OutDir | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$keptLog = Join-Path $OutDir "$stamp-$PackageId-$ModVersion-rw$($GameVersion.Split(' ')[0]).log"
Copy-Item $LogFile $keptLog

# Group the log into entries: a headline "date time LEVEL [Category] message" plus its continuation lines.
$entries = @(); $cur = $null
foreach ($line in Get-Content $keptLog) {
    if ($line -match '^\d{4}-\d\d-\d\d \S+\s+(INFO|WARN|ERROR)\s+\[([^\]]+)\]') {
        if ($cur) { $entries += $cur }
        $cur = [pscustomobject]@{ Level = $Matches[1]; Category = $Matches[2]; Head = $line; Text = $line }
    } elseif ($cur) { $cur.Text += "`n" + $line }
}
if ($cur) { $entries += $cur }
if (-not ($entries | Where-Object { $_.Category -eq 'Verse' })) { Fail "no [Verse] lines in the log: the game did not get as far as loading mods. See $keptLog" }

$probeRegex = "$MarkerXml|$MarkerConfig"
$probeEntries = $entries | Where-Object { $_.Text -match $probeRegex }
Write-Host "  marker lines (expected, ignored): $(@($probeEntries).Count)"
$problems = $entries | Where-Object { $_.Text -notmatch $probeRegex } | Where-Object {
    ($_.Level -eq 'ERROR' -and $_.Category -eq 'Verse') -or
    ($_.Level -ne 'INFO' -and $_.Text -match $markerRegex)
}
function Format-Head([string]$s) { if ($s.Length -gt 300) { $s.Substring(0, 300) + ' ...' } else { $s } }
$verseWarnings = $entries | Where-Object { $_.Level -eq 'WARN' -and $_.Category -eq 'Verse' -and $_ -notin $problems }

$summary = @(
    "mod: $PackageId $ModVersion ($Commit)$(if ($dirty) { ' DIRTY' })",
    "game: $GameVersion",
    "mods: $($ids -join ', ')",
    "log: $keptLog",
    "problems: $(@($problems).Count)"
) + ($problems | ForEach-Object { "  $(Format-Head $_.Head)" }) +
    "other [Verse] warnings (not about this mod): $(@($verseWarnings).Count)" +
    ($verseWarnings | ForEach-Object { "  $(Format-Head $_.Head)" })
$summary | Set-Content -Encoding UTF8 ($keptLog -replace '\.log$', '.summary.txt')
$summary | ForEach-Object { Write-Host $_ }

if (@($problems).Count -gt 0) { Fail 'load errors found (see above)' }
if ($dirty) { Write-Host 'PASS (dirty tree: not a release qualification)' -ForegroundColor Yellow; exit 0 }
Write-Host "PASS: $PackageId $ModVersion ($Commit) loads cleanly on RimWorld $GameVersion" -ForegroundColor Green
