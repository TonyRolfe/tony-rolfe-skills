# Invoke the reference authentication utility.
# Usage: .\Invoke-Auth.ps1 --config C:\AgentKeys\config.json --mode agent doctor

$ErrorActionPreference = "Stop"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$pythonDir = (Resolve-Path (Join-Path $scriptDir "..\python")).Path
if ($env:PYTHONPATH) {
    $env:PYTHONPATH = "$pythonDir$([IO.Path]::PathSeparator)$($env:PYTHONPATH)"
} else {
    $env:PYTHONPATH = $pythonDir
}
& python -m github_agent_auth @args
exit $LASTEXITCODE
