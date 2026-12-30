# Windows / Codex. Create only directory junctions pointing into this checkout.
[CmdletBinding(SupportsShouldProcess=$true)]
param(
    [string]$SkillsDir = (Join-Path $HOME '.agents\skills'),
    [switch]$Preflight, [switch]$Uninstall
)
function Get-PcbText([string]$En, [string]$Zh) {
    if ($pcbLocale -match '^zh([-_]|$)') { return $Zh }
    return $En
}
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
$ErrorActionPreference = 'Stop'
$names = @('pcb-design-workflow','kicad-mcp','pcb-schematic','pcb-placement',
           'pcb-routing','pcb-current-check','pcb-verify','pcb-fab-export')
$checkout = [IO.Path]::GetFullPath((Split-Path -Parent $PSScriptRoot))
$dest = [IO.Path]::GetFullPath($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($SkillsDir))
if ($env:OS -ne 'Windows_NT') { throw (Get-PcbText 'This installer requires Windows directory junctions.' '安装需要 Windows 目录联接功能。') }
if ($dest -eq (Join-Path $checkout 'skills')) { throw (Get-PcbText 'Choose a directory outside the source skills directory.' '请指定技能源目录以外的目录。') }
function Test-OurJunction([string]$link, [string]$source) {
    $entry = Get-Item -LiteralPath $link -Force -ErrorAction Stop
    if ($entry.LinkType -ne 'Junction' -or !$entry.Target) { return $false }
    $actual = [IO.Path]::GetFullPath(@($entry.Target)[0])
    return $actual.TrimEnd('\') -eq $source.TrimEnd('\')
}
$plan = @()
$conflicts = @()
foreach ($name in $names) {
    $source = Join-Path $checkout "skills\$name"
    $link = Join-Path $dest $name
    if (!$Uninstall -and !(Test-Path -LiteralPath (Join-Path $source 'SKILL.md') -PathType Leaf)) {
        throw (Get-PcbText "Missing SKILL.md in $source" "找不到 SKILL.md，目录为 $source")
    }
    $entry = Get-Item -LiteralPath $link -Force -ErrorAction SilentlyContinue
    if ($entry -and !(Test-OurJunction $link $source)) {
        if ($Uninstall) { Write-Warning (Get-PcbText "Skipped unrelated path $link" "已跳过无关路径 $link") }
        else { $conflicts += $link }
        continue
    }
    if (!$Uninstall -and $dest -eq [IO.Path]::GetFullPath((Join-Path $HOME '.agents\skills'))) {
        $legacy = Join-Path $HOME ".codex\skills\$name"
        if (Test-Path -LiteralPath $legacy) { $conflicts += $legacy; continue }
    }
    if (($Uninstall -and $entry) -or (!$Uninstall -and !$entry)) {
        $plan += [pscustomobject]@{Name=$name;Link=$link;Source=$source}
    }
}
if ($conflicts.Count) {
    throw ((Get-PcbText "Existing skills detected. No changes made. Review before installing: " "检测到同名技能，未做更改。请先核对以下路径 ") + ($conflicts -join ', '))
}
if ($Preflight) { Write-Output (Get-PcbText "Skills checked. New junctions needed: $($plan.Count)" "已检查技能，需要新建的目录联接数为 $($plan.Count)"); return }
if (!$plan.Count) { Write-Output (Get-PcbText 'No changes required.' '无需更改。'); return }
$created = @()
try {
foreach ($item in $plan) {
    $link = $item.Link
    if ($Uninstall) {
        if ($PSCmdlet.ShouldProcess($link,(Get-PcbText 'Remove matching junction only' '仅移除本安装的联接'))) {
            if (!(Test-OurJunction $link $item.Source)) { throw (Get-PcbText "Link changed: $link" "联接已变化 $link") }
            [IO.Directory]::Delete($link, $false)
            Write-Output (Get-PcbText "Unlinked $link" "已解除联接 $link")
        }
    } elseif ($PSCmdlet.ShouldProcess($link,(Get-PcbText 'Create skill junction' '创建技能目录联接'))) {
        [void][IO.Directory]::CreateDirectory($dest)
        New-Item -ItemType Junction -Path $link -Target $item.Source -ErrorAction Stop | Out-Null
        if (!(Test-OurJunction $link $item.Source)) { throw (Get-PcbText "Check failed: $link" "联接检查失败 $link") }
        $created += $item
        Write-Output (Get-PcbText "Linked $link" "已创建联接 $link")
    }
}
} catch {
    foreach ($item in $created) {
        if (Test-OurJunction $item.Link $item.Source) { [IO.Directory]::Delete($item.Link, $false) }
    }
    throw
}
