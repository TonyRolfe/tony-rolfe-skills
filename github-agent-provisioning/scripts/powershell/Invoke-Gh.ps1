# Run gh with an installation token in the child only. Caller variables are restored.
# Usage:
#   $env:GITHUB_AGENT_ISOLATION = "os-account"
#   $env:GITHUB_AGENT_ENFORCED_ROLE = "developer"
#   .\Invoke-Gh.ps1 -Config C:\AgentKeys\config.json -- api user

[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$Config,
    [ValidateSet("agent", "provisioning")]
    [string]$Mode = "agent",
    [string]$Role = "",
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$GhArguments
)

$ErrorActionPreference = "Stop"
if (Test-Path variable:PSNativeCommandUseErrorActionPreference) {
    $PSNativeCommandUseErrorActionPreference = $false
}
$GhArguments = @($GhArguments | Where-Object { $_ -ne "--" })
$names = @(
    "GH_TOKEN", "GITHUB_TOKEN", "GH_ENTERPRISE_TOKEN", "GITHUB_ENTERPRISE_TOKEN",
    "GITHUB_APP_PRIVATE_KEY", "GITHUB_PRIVATE_KEY"
)
$saved = @{}
foreach ($name in $names) {
    $item = Get-Item -Path "Env:$name" -ErrorAction SilentlyContinue
    if ($null -ne $item) { $saved[$name] = $item.Value }
}
$savedPythonPath = $env:PYTHONPATH
$code = 1
try {
    foreach ($name in $names) { Remove-Item "Env:$name" -ErrorAction SilentlyContinue }
    $scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
    $pythonDir = (Resolve-Path (Join-Path $scriptDir "..\python")).Path
    $env:PYTHONPATH = if ($savedPythonPath) { "$pythonDir$([IO.Path]::PathSeparator)$savedPythonPath" } else { $pythonDir }
    $cli = @("--config", $Config, "--mode", $Mode)
    if ($Mode -eq "provisioning") { $cli += @("--role", $Role) }
    & python -m github_agent_auth @cli exec-gh -- @GhArguments
    $code = $LASTEXITCODE
} finally {
    if ($null -eq $savedPythonPath) { Remove-Item "Env:PYTHONPATH" -ErrorAction SilentlyContinue }
    else { $env:PYTHONPATH = $savedPythonPath }
    foreach ($name in $names) {
        if ($saved.ContainsKey($name)) { Set-Item -Path "Env:$name" -Value $saved[$name] }
        else { Remove-Item "Env:$name" -ErrorAction SilentlyContinue }
    }
}
exit $code
