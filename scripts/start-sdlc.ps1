<#
.SYNOPSIS
  Start the DIGI SIDL agent team in Claude Code.
.DESCRIPTION
  Default: Claude mode - Claude Code uses your Claude subscription login directly (no gateway).
  -Backup: Kimi mode - routes Claude Code through OmniRoute to the Kimi models in
           docs/sdlc/model-policy.yaml, for when your Claude usage limit is reached.
  Settings apply to this window only.
.PARAMETER Backup
  Use the Kimi backup through OmniRoute instead of the Claude subscription.
.PARAMETER DryRun
  Show what would happen without changing anything or launching.
#>
param([switch]$Backup, [switch]$DryRun)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)

if (-not $Backup) {
    # ---- Claude mode: subscription login, nothing routed through a gateway ----
    Write-Host "Mode: Claude subscription (your Claude login; no OmniRoute)" -ForegroundColor Green
    Write-Host "If Claude reports a usage limit, exit and re-run with -Backup, then: /sdlc resume <feature-id>"
    if (-not $DryRun) {
        Remove-Item "env:ANTHROPIC_BASE_URL" -ErrorAction SilentlyContinue
        Remove-Item "env:ANTHROPIC_AUTH_TOKEN" -ErrorAction SilentlyContinue
        Remove-Item "env:ANTHROPIC_API_KEY" -ErrorAction SilentlyContinue
        Remove-Item "env:ANTHROPIC_DEFAULT_HAIKU_MODEL" -ErrorAction SilentlyContinue
        Remove-Item "env:ANTHROPIC_DEFAULT_SONNET_MODEL" -ErrorAction SilentlyContinue
        Remove-Item "env:ANTHROPIC_DEFAULT_OPUS_MODEL" -ErrorAction SilentlyContinue
        '{"mode": "claude", "env": {}, "chosen": {"cheap": "haiku", "standard": "sonnet", "premium": "opus"}}' |
            Set-Content -Encoding UTF8 ".sdlc-session.json"
    }
} else {
    # ---- Kimi backup mode: through OmniRoute ----
    foreach ($name in "OMNIROUTE_URL", "OMNIROUTE_KEY") {
        if (-not (Test-Path "env:$name")) {
            $value = [Environment]::GetEnvironmentVariable($name, "User")
            if ($value) { Set-Item "env:$name" $value }
        }
    }
    $python = if (Get-Command python -ErrorAction SilentlyContinue) { "python" } else { "py" }
    Write-Host "Checking which backup models answer through OmniRoute..."
    $json = & $python scripts/policy.py launch-env
    $code = $LASTEXITCODE
    if ($code -eq 5) {
        Write-Host "OmniRoute rejected OMNIROUTE_KEY (401). Refresh the key in the OmniRoute dashboard (API Keys)," -ForegroundColor Red
        Write-Host "save it again as the OMNIROUTE_KEY user variable, open a new window and re-run with -Backup." -ForegroundColor Red
        exit 5
    }
    if ($code -ne 0) { throw "scripts/policy.py launch-env failed (exit $code). Did you run: python -m pip install -r requirements-dev.txt ?" }
    $plan = $json | ConvertFrom-Json
    foreach ($w in @($plan.warnings)) { if ($w) { Write-Host "  WARNING: $w" -ForegroundColor Yellow } }

    if ($plan.mode -ne "omniroute") {
        Write-Host "Kimi backup unavailable - OmniRoute is not reachable or no backup model answered." -ForegroundColor Red
        if ($plan.reason) { Write-Host "  Reason: $($plan.reason)" }
        Write-Host "Start OmniRoute (run: omniroute) and check Providers > Kimi, then re-run with -Backup."
        exit 3
    }
    if ($plan.needs_confirmation -and -not $DryRun) {
        $answer = Read-Host "A cheaper tier will use a MORE EXPENSIVE model (see warnings). Continue? (y/N)"
        if ($answer -notmatch '^(y|yes)$') { Write-Host "Stopped. Nothing was changed."; exit 1 }
    }
    Write-Host "Mode: Kimi backup via OmniRoute (applies to this window only)" -ForegroundColor Green
    foreach ($p in $plan.env.PSObject.Properties) {
        Write-Host ("  {0} = {1}" -f $p.Name, $p.Value)
        if (-not $DryRun) { Set-Item "env:$($p.Name)" $p.Value }
    }
    if (-not $DryRun) {
        $env:ANTHROPIC_AUTH_TOKEN = $env:OMNIROUTE_KEY
        # Never forward a real Anthropic key to the third-party gateway.
        Remove-Item "env:ANTHROPIC_API_KEY" -ErrorAction SilentlyContinue
        # The orchestrator reads this to fill model / served_model / via in the ledger.
        $json | Set-Content -Encoding UTF8 ".sdlc-session.json"
    }
}

if ($DryRun) {
    Write-Host "Dry run: nothing changed. Would run: claude --agent sdlc-orchestrator"
    return
}
claude --agent sdlc-orchestrator
