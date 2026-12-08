# Run one Git command over HTTPS without inheriting human token variables.
# Usage:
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
$GitArguments = @($GitArguments | Where-Object { $_ -ne "--" })
foreach ($argument in $GitArguments) {
    if ($argument -like "git@*" -or $argument -like "ssh://*") {
        Write-Error "Refusing an SSH Git URL. Use HTTPS so the human SSH agent is not a fallback."
        exit 6
    }
}
$helper = (Resolve-Path (Join-Path $PSScriptRoot "GitCredential.ps1")).Path
if ($helper -match "['!]") {
    Write-Error "Helper path contains characters that are unsafe in a Git credential helper string."
    exit 2
}
$env:GITHUB_AGENT_CONFIG = $Config
$env:GITHUB_AGENT_AUTH_MODE = $Mode
if ($Role) { $env:GITHUB_AGENT_ROLE = $Role }
foreach ($name in @(
    "GH_TOKEN", "GITHUB_TOKEN", "GH_ENTERPRISE_TOKEN", "GITHUB_ENTERPRISE_TOKEN",
    "GITHUB_APP_PRIVATE_KEY", "GITHUB_PRIVATE_KEY", "SSH_AUTH_SOCK"
)) {
    Remove-Item "Env:$name" -ErrorAction SilentlyContinue
}
$helperCommand = "powershell.exe -NoProfile -File `"$helper`""
& git -c credential.helper= -c "credential.helper=!$helperCommand" @GitArguments
exit $LASTEXITCODE
