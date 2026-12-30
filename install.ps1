# Windows / Codex. Create only directory junctions pointing into this checkout.
[CmdletBinding(SupportsShouldProcess=$true)]
param(
    [string]$SkillsDir = (Join-Path $HOME '.agents\skills'),
    [switch]$Uninstall
)
$ErrorActionPreference = 'Stop'
$names = @('pcb-design-workflow','kicad-mcp','pcb-schematic','pcb-placement',
           'pcb-routing','pcb-current-check','pcb-verify','pcb-fab-export')
$checkout = [IO.Path]::GetFullPath($PSScriptRoot)
$dest = [IO.Path]::GetFullPath($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($SkillsDir))
if ($env:OS -ne 'Windows_NT') { throw 'This installer requires Windows directory junctions.' }
if ($dest -eq (Join-Path $checkout 'skills')) { throw 'Choose a directory outside the source skills directory.' }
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
        throw "Missing SKILL.md in $source"
    }
    $entry = Get-Item -LiteralPath $link -Force -ErrorAction SilentlyContinue
    if ($entry -and !(Test-OurJunction $link $source)) {
        if ($Uninstall) { Write-Warning "Skipped unrelated path $link" }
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
    throw ("Existing skills detected. No changes made. Review before installing: " + ($conflicts -join ', '))
}
if (!$plan.Count) { Write-Output 'No changes required.'; return }
foreach ($item in $plan) {
    $link = $item.Link
    if ($Uninstall) {
        if ($PSCmdlet.ShouldProcess($link,'Remove matching junction only')) {
            if (!(Test-OurJunction $link $item.Source)) { throw "Link changed: $link" }
            [IO.Directory]::Delete($link, $false)
            Write-Output "Unlinked $link"
        }
    } elseif ($PSCmdlet.ShouldProcess($link,'Create skill junction')) {
        [void][IO.Directory]::CreateDirectory($dest)
        New-Item -ItemType Junction -Path $link -Target $item.Source -ErrorAction Stop | Out-Null
        if (!(Test-OurJunction $link $item.Source)) { throw "Check failed: $link" }
        Write-Output "Linked $link"
    }
}
