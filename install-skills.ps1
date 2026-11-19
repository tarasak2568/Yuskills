param(
    [ValidateSet('all', 'gemini', 'claude', 'codex', 'gpt')]
    [string]$Agent = 'all'
)

# Reuse the same skill list and copy rules as the original installer.
$ErrorActionPreference = 'Stop'
$installer = Join-Path $PSScriptRoot 'install-codex-skills.cmd'
$targets = @()
if ($Agent -in 'all', 'gemini', 'codex', 'gpt') {
    $targets += Join-Path $env:USERPROFILE '.agents/skills'
}
if ($Agent -in 'all', 'claude') {
    $claudeDir = if ($env:CLAUDE_CONFIG_DIR) { $env:CLAUDE_CONFIG_DIR } else { Join-Path $env:USERPROFILE '.claude' }
    $targets += Join-Path $claudeDir 'skills'
}
if ($Agent -in 'all', 'codex', 'gpt') {
    $codexDir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE '.codex' }
    $legacySkills = Join-Path $codexDir 'skills'
    if ($env:CODEX_HOME -or (Test-Path -LiteralPath $legacySkills)) {
        $targets += $legacySkills
    }
}
foreach ($target in ($targets | Select-Object -Unique)) {
    & $installer $target
    if ($LASTEXITCODE -ne 0) { throw "Skill installation failed in $target" }
}
