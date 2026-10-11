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
$code = $LASTEXITCODE
if ($code -eq 5) {
    Write-Host "OmniRoute rejected OMNIROUTE_KEY (401). Create or refresh the key in the OmniRoute dashboard (API Keys)," -ForegroundColor Red
    Write-Host "save it again as the OMNIROUTE_KEY user variable, open a new window and re-run this script." -ForegroundColor Red
    exit 5
}
if ($code -ne 0) { throw "scripts/policy.py launch-env failed (exit $code)" }
$plan = $json | ConvertFrom-Json

$tierVars = "ANTHROPIC_BASE_URL", "ANTHROPIC_DEFAULT_HAIKU_MODEL", "ANTHROPIC_DEFAULT_SONNET_MODEL", "ANTHROPIC_DEFAULT_OPUS_MODEL", "ANTHROPIC_AUTH_TOKEN"

foreach ($w in @($plan.warnings)) { if ($w) { Write-Host "  WARNING: $w" -ForegroundColor Yellow } }

if ($plan.mode -eq "omniroute") {
    if ($plan.needs_confirmation -and -not $DryRun) {
        $answer = Read-Host "A cheaper tier will use a MORE EXPENSIVE model (see warnings). Continue? (y/N)"
        if ($answer -notmatch '^(y|yes)$') { Write-Host "Stopped. Nothing was changed."; exit 1 }
    }
    Write-Host "Mode: OmniRoute (applies to this window only)" -ForegroundColor Green
    foreach ($p in $plan.env.PSObject.Properties) {
        Write-Host ("  {0} = {1}" -f $p.Name, $p.Value)
        if (-not $DryRun) { Set-Item "env:$($p.Name)" $p.Value }
    }
    if (-not $DryRun) {
        $env:ANTHROPIC_AUTH_TOKEN = $env:OMNIROUTE_KEY
        # Never forward a real Anthropic key to the third-party gateway.
        Remove-Item "env:ANTHROPIC_API_KEY" -ErrorAction SilentlyContinue
    }
} else {
    Write-Host "OmniRoute unavailable - using Claude directly." -ForegroundColor Yellow
    if ($plan.reason) { Write-Host "  Reason: $($plan.reason)" }
    if (-not $DryRun) {
        foreach ($name in $tierVars) { Remove-Item "env:$name" -ErrorAction SilentlyContinue }
    }
}
# The orchestrator reads this to fill model / served_model / via in the ledger.
if (-not $DryRun) { $json | Set-Content -Encoding UTF8 ".sdlc-session.json" }

if ($DryRun) {
    Write-Host "Dry run: nothing changed. Would run: claude --agent sdlc-orchestrator"
    return
}
claude --agent sdlc-orchestrator
