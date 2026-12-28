# Thin entry: delegates to the framework copy in ~/.config/opencode/scripts/verify.ps1
# (framework installed once globally, plan 12.3.2; workspace keeps only thin entries).
$ErrorActionPreference = 'Stop'
$globalImpl = Join-Path $env:USERPROFILE '.config\opencode\scripts\verify.ps1'
if (-not (Test-Path -LiteralPath $globalImpl)) {
    Write-Output ('error= global verify.ps1 not found: ' + $globalImpl)
    Write-Output 'verdict= FAIL'
    exit 2
}
$repoRoot = Split-Path -Parent $PSScriptRoot
$hasRepo = $false
foreach ($a in $args) { if ($a -match '^-Repo(:.*)?$') { $hasRepo = $true; break } }
if ($hasRepo) {
    & $globalImpl @args
} else {
    & $globalImpl -Repo $repoRoot @args
}
exit $LASTEXITCODE
