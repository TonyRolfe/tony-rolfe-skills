# Run one Git command over HTTPS. The caller environment is restored after the child exits.
# Usage:
#   $env:GITHUB_AGENT_ISOLATION = "os-account"
#   $env:GITHUB_AGENT_ENFORCED_ROLE = "developer"
#   .\Invoke-Git.ps1 -Config C:\AgentKeys\config.json -- git ls-remote https://git.example.invalid/example-org/example-repo.git

[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$Config,
    [ValidateSet("agent", "provisioning")]
    [string]$Mode = "agent",
    [string]$Role = "",
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$GitArguments
)

$ErrorActionPreference = "Stop"
if (Test-Path variable:PSNativeCommandUseErrorActionPreference) {
    $PSNativeCommandUseErrorActionPreference = $false
}
$GitArguments = @($GitArguments | Where-Object { $_ -ne "--" })
$names = @(
    "GH_TOKEN", "GITHUB_TOKEN", "GH_ENTERPRISE_TOKEN", "GITHUB_ENTERPRISE_TOKEN",
    "GITHUB_APP_PRIVATE_KEY", "GITHUB_PRIVATE_KEY", "SSH_AUTH_SOCK",
    "GIT_ASKPASS", "SSH_ASKPASS", "GIT_SSH", "GIT_SSH_COMMAND",
    "GIT_CONFIG_COUNT", "GIT_CONFIG_PARAMETERS"
)
$saved = @{}
foreach ($name in $names) {
    $item = Get-Item -Path "Env:$name" -ErrorAction SilentlyContinue
    if ($null -ne $item) { $saved[$name] = $item.Value }
}
$savedPythonPath = $env:PYTHONPATH
$snapshot = $null
$code = 1
try {
    foreach ($name in $names) { Remove-Item "Env:$name" -ErrorAction SilentlyContinue }
    $scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
    $pythonDir = (Resolve-Path (Join-Path $scriptDir "..\python")).Path
    $env:PYTHONPATH = if ($savedPythonPath) { "$pythonDir$([IO.Path]::PathSeparator)$savedPythonPath" } else { $pythonDir }
    $helper = (Resolve-Path (Join-Path $scriptDir "GitCredential.ps1")).Path
    $snapshot = New-TemporaryFile
    & git config --show-origin --get-regexp "^(url\..*\.(insteadof|pushinsteadof)|http\..*extraheader|remote\..*\.url)$" > $snapshot.FullName 2>$null
    $cli = @("--config", $Config, "--mode", $Mode)
    if ($Mode -eq "provisioning") { $cli += @("--role", $Role) }
    & python -m github_agent_auth @cli exec-git --snapshot-file $snapshot.FullName --helper $helper -- @GitArguments
    $code = $LASTEXITCODE
} finally {
    if ($null -ne $snapshot) { Remove-Item $snapshot.FullName -ErrorAction SilentlyContinue }
    if ($null -eq $savedPythonPath) { Remove-Item "Env:PYTHONPATH" -ErrorAction SilentlyContinue }
    else { $env:PYTHONPATH = $savedPythonPath }
    foreach ($name in $names) {
        if ($saved.ContainsKey($name)) { Set-Item -Path "Env:$name" -Value $saved[$name] }
        else { Remove-Item "Env:$name" -ErrorAction SilentlyContinue }
    }
}
exit $code
