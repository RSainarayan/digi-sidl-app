<#
.SYNOPSIS
  Start the DIGI SIDL agent team in Claude Code, routed through OmniRoute.
.DESCRIPTION
  Asks scripts/policy.py which policy models actually answer, maps Claude Code's
  haiku/sonnet/opus tiers to them FOR THIS WINDOW ONLY, then starts the orchestrator.
  If OmniRoute is not reachable, starts plain Claude Code instead.
.PARAMETER DryRun
  Show the chosen models without changing anything or launching.
#>
param([switch]$DryRun)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)

# Windows opened before `setx` don't see the user variables yet - load them for this process.
foreach ($name in "OMNIROUTE_URL", "OMNIROUTE_KEY") {
    if (-not (Test-Path "env:$name")) {
        $value = [Environment]::GetEnvironmentVariable($name, "User")
        if ($value) { Set-Item "env:$name" $value }
    }
}

$python = if (Get-Command python -ErrorAction SilentlyContinue) { "python" } else { "py" }
Write-Host "Checking which policy models answer through OmniRoute..."
$json = & $python scripts/policy.py launch-env
if ($LASTEXITCODE -ne 0) { throw "scripts/policy.py launch-env failed (exit $LASTEXITCODE)" }
$plan = $json | ConvertFrom-Json
# The resource-manager reads this to fill model / served_model / via in the ledger.
if (-not $DryRun) { $json | Set-Content -Encoding UTF8 ".sdlc-session.json" }

$tierVars = "ANTHROPIC_BASE_URL", "ANTHROPIC_DEFAULT_HAIKU_MODEL", "ANTHROPIC_DEFAULT_SONNET_MODEL", "ANTHROPIC_DEFAULT_OPUS_MODEL", "ANTHROPIC_AUTH_TOKEN"

if ($plan.mode -eq "omniroute") {
    Write-Host "Mode: OmniRoute (applies to this window only)" -ForegroundColor Green
    foreach ($p in $plan.env.PSObject.Properties) {
        Write-Host ("  {0} = {1}" -f $p.Name, $p.Value)
        if (-not $DryRun) { Set-Item "env:$($p.Name)" $p.Value }
    }
    if (-not $DryRun) { $env:ANTHROPIC_AUTH_TOKEN = $env:OMNIROUTE_KEY }
} else {
    Write-Host "OmniRoute unavailable - using Claude directly." -ForegroundColor Yellow
    if ($plan.reason) { Write-Host "  Reason: $($plan.reason)" }
    if (-not $DryRun) {
        foreach ($name in $tierVars) { Remove-Item "env:$name" -ErrorAction SilentlyContinue }
    }
}

if ($DryRun) {
    Write-Host "Dry run: nothing changed. Would run: claude --agent sdlc-orchestrator"
    return
}
claude --agent sdlc-orchestrator
