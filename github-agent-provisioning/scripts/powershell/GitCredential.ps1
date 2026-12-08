# Git credential helper for Windows. Prints a token only on the "get" action.
# Requires GITHUB_AGENT_CONFIG. In agent mode the role comes from
# GITHUB_AGENT_ENFORCED_ROLE, not from a helper argument.

$ErrorActionPreference = "Stop"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$pythonDir = (Resolve-Path (Join-Path $scriptDir "..\python")).Path
if ($env:PYTHONPATH) {
    $env:PYTHONPATH = "$pythonDir$([IO.Path]::PathSeparator)$($env:PYTHONPATH)"
} else {
    $env:PYTHONPATH = $pythonDir
}
if (-not $env:GITHUB_AGENT_CONFIG) {
    Write-Error "GITHUB_AGENT_CONFIG is not set."
    exit 2
}
$mode = "agent"
if ($env:GITHUB_AGENT_AUTH_MODE) { $mode = $env:GITHUB_AGENT_AUTH_MODE }
$cli = @("--config", $env:GITHUB_AGENT_CONFIG, "--mode", $mode)
if ($mode -eq "provisioning") {
    if (-not $env:GITHUB_AGENT_ROLE) {
        Write-Error "provisioning mode requires GITHUB_AGENT_ROLE."
        exit 2
    }
    $cli += @("--role", $env:GITHUB_AGENT_ROLE)
}
& python -m github_agent_auth @cli git-credential @args
exit $LASTEXITCODE
