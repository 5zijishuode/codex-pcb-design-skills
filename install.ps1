# Windows x64. Bootstrap a pinned, private Python without editing PATH or the user's Codex config.
[CmdletBinding(SupportsShouldProcess=$true)]
param(
    [string]$SkillsDir = (Join-Path $HOME '.agents\skills'),
    [ValidateSet('auto','zh','en')][string]$Language = 'auto',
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
function Get-PcbText([string]$En, [string]$Zh) {
    if ($pcbLocale -match '^zh([-_]|$)') { return $Zh }
    return $En
}

$previousLanguage = $env:PCB_SKILL_LANG
try {
if ($Language -ne 'auto') { $env:PCB_SKILL_LANG = $Language }
function Get-PcbLocale {
    if ($env:PCB_SKILL_LANG -and $env:PCB_SKILL_LANG -ne 'auto') { return $env:PCB_SKILL_LANG }
    # Windows PowerShell can use its own UI resources even in a Chinese desktop session.
    try {
        $override = Get-WinUILanguageOverride -ErrorAction Stop
        if ($override.Name) { return $override.Name }
        $preferred = @(Get-WinUserLanguageList -ErrorAction Stop)[0].LanguageTag
        if ($preferred) { return $preferred }
    } catch {
        # The International module may be unavailable on managed Windows images.
    }
    return [Globalization.CultureInfo]::InstalledUICulture.Name
}
$pcbLocale = Get-PcbLocale
$env:PCB_SKILL_LANG = $pcbLocale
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
        if ($Offline) { throw (Get-PcbText "Offline: missing or invalid $archive" "离线模式下文件缺失或无效 $archive") }
        Write-Host (Get-PcbText 'Downloading verified Python 3.14.11 x64 for setup (12.1 MiB)...' '正在下载并校验安装专用 Python 3.14.11 x64（12.1 MiB）…')
        $partial = $archive + '.' + [guid]::NewGuid().ToString('N') + '.part'
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        for ($i=1; $i -le 3; $i++) {
            try {
                Invoke-WebRequest -UseBasicParsing -Uri $Package.url -OutFile $partial -TimeoutSec 150
                if (!(Test-VerifiedFile $partial $Package.sha256)) { throw (Get-PcbText 'Python SHA-256 mismatch.' 'Python 的 SHA-256 校验失败。') }
                Move-Item -Force -LiteralPath $partial -Destination $archive
                break
            } catch {
                if (Test-Path -LiteralPath $partial) { Remove-Item -LiteralPath $partial -Force }
                if ($i -eq 3) { throw }
            }
        }
    }
    if (!(Test-VerifiedFile $archive $Package.sha256)) { throw (Get-PcbText 'Python cache verification failed.' 'Python 缓存校验失败。') }
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $new = Join-Path $state ('boot-' + [guid]::NewGuid().ToString('N'))
    [IO.Compression.ZipFile]::ExtractToDirectory($archive, $new)
    if (Test-Path -LiteralPath $boot) {
        throw (Get-PcbText "Existing bootstrap is incomplete. Move $boot aside, then rerun setup." "引导环境不完整。请先移走 $boot 再重新安装。")
    }
    [IO.Directory]::Move($new, $boot)
}
if ($env:OS -ne 'Windows_NT') { throw (Get-PcbText 'Windows x64 is required.' '需要 Windows x64。') }
if ($Check -and ($Uninstall -or $SkillsOnly)) { throw (Get-PcbText 'Use -Check alone.' '请单独使用 -Check。') }
if ($Uninstall -or $SkillsOnly) {
    & $links -SkillsDir $SkillsDir -Uninstall:$Uninstall -WhatIf:$WhatIfPreference
    return
}
if (![Environment]::Is64BitOperatingSystem -or
    ($env:PROCESSOR_ARCHITECTURE -ne 'AMD64' -and $env:PROCESSOR_ARCHITEW6432 -ne 'AMD64')) {
    throw (Get-PcbText 'Only Windows x64 is supported by this release.' '此版本仅支持 Windows x64。')
}
if ($Check) {
    if (!(Test-Path -LiteralPath $python)) { throw (Get-PcbText 'Not installed. Run setup.cmd first.' '尚未安装，请先运行 setup.cmd。') }
    & $python -I -B -X utf8 (Join-Path $PSScriptRoot 'installer\launch.py') doctor
    if ($LASTEXITCODE -ne 0) { throw (Get-PcbText 'Health check failed. See output above.' '自检失败，请查看上方输出。') }
    return
}

$SkillsDir = Get-AbsolutePath $SkillsDir
& $links -SkillsDir $SkillsDir -Preflight
if (!$CacheDir) { $CacheDir = Join-Path $state 'cache' }
$CacheDir = Get-AbsolutePath $CacheDir
if ($ToolsDir) { $ToolsDir = Get-AbsolutePath $ToolsDir }
if (!$Profile) { $Profile = 'Full' }
if (!(Test-Path -LiteralPath $entry) -or !(Test-Path -LiteralPath $lockFile)) {
    throw (Get-PcbText 'Extract the entire release ZIP before launching setup.cmd.' '请先完整解压 ZIP，再运行 setup.cmd。')
}
Write-Host "Codex PCB 1.1.1 / $Profile / Windows x64"
Write-Host (Get-PcbText "Skills: $SkillsDir" "技能目录  $SkillsDir")
Write-Host (Get-PcbText "Cache:  $CacheDir" "下载缓存  $CacheDir")
Write-Host (Get-PcbText 'Detect and install Codex CLI, KiCad 10, Python libraries, Node, KiCad MCP, both routers and Java.' '检测并安装 Codex CLI、KiCad 10、Python 库、Node、KiCad MCP、两个布线器和 Java。')
if ($Profile -eq 'Full') { Write-Host (Get-PcbText 'Also install ngspice, FDS, Smokeview, openEMS and simulation libraries.' '同时安装 ngspice、FDS、Smokeview、openEMS 及仿真库。') }
if (!$PSCmdlet.ShouldProcess($PSScriptRoot,(Get-PcbText 'Verify dependencies, run smoke tests and register eight skills' '校验依赖、运行自检并注册八个技能'))) { return }
[void][IO.Directory]::CreateDirectory($state)
$handle = [IO.File]::Open((Join-Path $state 'setup.lock'), 'OpenOrCreate', 'ReadWrite', 'None')
try {
    $lock = Get-Content -LiteralPath $lockFile -Raw -Encoding UTF8 | ConvertFrom-Json
    if (!(Test-Path -LiteralPath $python)) { Install-PrivatePython $lock.assets.bootstrap $CacheDir }
    if (!(Test-VerifiedFile $python 'fc50e7da042c5afdf66de615ddeb8aeea12bbfe098edd81b82340dbd9d8d0da6')) {
        throw (Get-PcbText 'Bootstrap Python verification failed. Move the private runtime aside and retry.' '引导 Python 校验失败。请先移走本地独立运行环境再重试。')
    }
    $options = @('--profile', $Profile.ToLowerInvariant(), '--cache', $CacheDir, '--skills', $SkillsDir)
    if ($ToolsDir) { $options += @('--tools', $ToolsDir) }
    if ($Repair) { $options += @('--repair', $Repair) }
    if ($Offline) { $options += '--offline' }
    if ($Isolated) { $options += '--isolated' }
    & $python -I -B -X utf8 $entry @options
    if ($LASTEXITCODE -ne 0) { throw (Get-PcbText 'Dependencies incomplete. Correct the reported issue and rerun setup.cmd.' '依赖安装未完成。请处理上述问题并重新运行 setup.cmd。') }
    & $links -SkillsDir $SkillsDir
    & $python -I -B -X utf8 (Join-Path $PSScriptRoot 'installer\launch.py') links
    if ($LASTEXITCODE -ne 0) { throw (Get-PcbText 'Registration incomplete.' '技能注册未完成。') }
    Write-Host (Get-PcbText 'Ready. Start a new Codex chat and use $pcb-design-workflow.' '安装就绪。请新开 Codex 对话并使用 $pcb-design-workflow。') -ForegroundColor Green
} finally {
    $handle.Dispose()
}
} finally {
    $env:PCB_SKILL_LANG = $previousLanguage
}
