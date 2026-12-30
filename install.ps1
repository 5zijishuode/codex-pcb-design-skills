# Windows x64. Bootstrap a pinned, private Python without editing PATH or the user's Codex config.
[CmdletBinding(SupportsShouldProcess=$true)]
param(
    [string]$SkillsDir = (Join-Path $HOME '.agents\skills'),
    [string]$ToolsDir,
    [string]$CacheDir,
    [string]$Repair,
    [ValidateSet('Core','Full')][string]$Profile,
    [switch]$SkillsOnly,
    [switch]$Offline,
    [switch]$Isolated,
    [switch]$Check,
    [switch]$Uninstall
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$links = Join-Path $PSScriptRoot 'installer\links.ps1'
$entry = Join-Path $PSScriptRoot 'installer\setup.py'
$state = Join-Path $PSScriptRoot '.pcb'
$boot = Join-Path $state 'python-3.14.11'
$python = Join-Path $boot 'python.exe'
$lockFile = Join-Path $PSScriptRoot 'installer\dependencies.lock.json'

function Get-AbsolutePath([string]$Path) {
    [IO.Path]::GetFullPath($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Path))
}
function Test-VerifiedFile([string]$FilePath, [string]$Digest) {
    if (!(Test-Path -LiteralPath $FilePath -PathType Leaf)) { return $false }
    $stream = [IO.File]::OpenRead($FilePath)
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        return [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-', '') -eq $Digest
    } finally {
        $stream.Dispose()
        $sha.Dispose()
    }
}
function Install-PrivatePython($Package, [string]$Cache) {
    [void][IO.Directory]::CreateDirectory($Cache)
    $archive = Join-Path $Cache ([IO.Path]::GetFileName($Package.url))
    if (!(Test-VerifiedFile $archive $Package.sha256)) {
        if ($Offline) { throw "Offline: missing or invalid $archive" }
        Write-Host 'Downloading verified Python 3.14.11 x64 for setup (12.1 MiB)...'
        $partial = $archive + '.' + [guid]::NewGuid().ToString('N') + '.part'
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        for ($i=1; $i -le 3; $i++) {
            try {
                Invoke-WebRequest -UseBasicParsing -Uri $Package.url -OutFile $partial -TimeoutSec 150
                if (!(Test-VerifiedFile $partial $Package.sha256)) { throw 'Python SHA-256 mismatch.' }
                Move-Item -Force -LiteralPath $partial -Destination $archive
                break
            } catch {
                if (Test-Path -LiteralPath $partial) { Remove-Item -LiteralPath $partial -Force }
                if ($i -eq 3) { throw }
            }
        }
    }
    if (!(Test-VerifiedFile $archive $Package.sha256)) { throw 'Python cache verification failed.' }
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $new = Join-Path $state ('boot-' + [guid]::NewGuid().ToString('N'))
    [IO.Compression.ZipFile]::ExtractToDirectory($archive, $new)
    if (Test-Path -LiteralPath $boot) {
        throw "Existing bootstrap is incomplete. Move $boot aside, then rerun setup."
    }
    [IO.Directory]::Move($new, $boot)
}
if ($env:OS -ne 'Windows_NT') { throw 'Windows x64 is required.' }
if ($Check -and ($Uninstall -or $SkillsOnly)) { throw 'Use -Check alone.' }
if ($Uninstall -or $SkillsOnly) {
    & $links -SkillsDir $SkillsDir -Uninstall:$Uninstall -WhatIf:$WhatIfPreference
    return
}
if (![Environment]::Is64BitOperatingSystem -or
    ($env:PROCESSOR_ARCHITECTURE -ne 'AMD64' -and $env:PROCESSOR_ARCHITEW6432 -ne 'AMD64')) {
    throw 'Only Windows x64 is supported by this release.'
}
if ($Check) {
    if (!(Test-Path -LiteralPath $python)) { throw 'Not installed. Run setup.cmd first.' }
    & $python -I -B -X utf8 (Join-Path $PSScriptRoot 'installer\launch.py') doctor
    if ($LASTEXITCODE -ne 0) { throw 'Health check failed. See output above.' }
    return
}

$SkillsDir = Get-AbsolutePath $SkillsDir
& $links -SkillsDir $SkillsDir -Preflight
if (!$CacheDir) { $CacheDir = Join-Path $state 'cache' }
$CacheDir = Get-AbsolutePath $CacheDir
if ($ToolsDir) { $ToolsDir = Get-AbsolutePath $ToolsDir }
if (!$Profile) { $Profile = 'Full' }
if (!(Test-Path -LiteralPath $entry) -or !(Test-Path -LiteralPath $lockFile)) {
    throw 'Extract the entire release ZIP before launching setup.cmd.'
}
Write-Host "Codex PCB 1.0.0 / $Profile / Windows x64"
Write-Host "Skills: $SkillsDir"
Write-Host "Cache:  $CacheDir"
Write-Host 'Detect and install Codex CLI, KiCad 10, Python libraries, Node, KiCad MCP, both routers and Java.'
if ($Profile -eq 'Full') { Write-Host 'Also install ngspice, FDS, Smokeview, openEMS and simulation libraries.' }
if (!$PSCmdlet.ShouldProcess($PSScriptRoot,'Verify dependencies, run smoke tests and register eight skills')) { return }
[void][IO.Directory]::CreateDirectory($state)
$handle = [IO.File]::Open((Join-Path $state 'setup.lock'), 'OpenOrCreate', 'ReadWrite', 'None')
try {
    $lock = Get-Content -LiteralPath $lockFile -Raw -Encoding UTF8 | ConvertFrom-Json
    if (!(Test-Path -LiteralPath $python)) { Install-PrivatePython $lock.assets.bootstrap $CacheDir }
    if (!(Test-VerifiedFile $python 'fc50e7da042c5afdf66de615ddeb8aeea12bbfe098edd81b82340dbd9d8d0da6')) {
        throw 'Bootstrap Python verification failed. Move the private runtime aside and retry.'
    }
    $options = @('--profile', $Profile.ToLowerInvariant(), '--cache', $CacheDir, '--skills', $SkillsDir)
    if ($ToolsDir) { $options += @('--tools', $ToolsDir) }
    if ($Repair) { $options += @('--repair', $Repair) }
    if ($Offline) { $options += '--offline' }
    if ($Isolated) { $options += '--isolated' }
    & $python -I -B -X utf8 $entry @options
    if ($LASTEXITCODE -ne 0) { throw 'Dependencies incomplete. Correct the reported issue and rerun setup.cmd.' }
    & $links -SkillsDir $SkillsDir
    & $python -I -B -X utf8 (Join-Path $PSScriptRoot 'installer\launch.py') links
    if ($LASTEXITCODE -ne 0) { throw 'Registration incomplete.' }
    Write-Host 'Ready. Start a new Codex chat and use $pcb-design-workflow.' -ForegroundColor Green
} finally {
    $handle.Dispose()
}
