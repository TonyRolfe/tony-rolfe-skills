# Create a directory and restrict its ACL to the current user.
# Does not read or write private key bytes.
# Usage: .\Protect-KeyDirectory.ps1 -Path C:\AgentKeys\developer

[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$Path
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($Path) -or -not [System.IO.Path]::IsPathRooted($Path)) {
    Write-Error "Path must be absolute."
    exit 2
}

New-Item -ItemType Directory -Force -Path $Path | Out-Null
$acl = Get-Acl -Path $Path
$acl.SetAccessRuleProtection($true, $false)
$acl.Access | ForEach-Object { $acl.RemoveAccessRule($_) } | Out-Null
$rule = New-Object System.Security.AccessControl.FileSystemAccessRule(
    [System.Security.Principal.WindowsIdentity]::GetCurrent().Name,
    "FullControl",
    "ContainerInherit,ObjectInherit",
    "None",
    "Allow"
)
$acl.AddAccessRule($rule)
Set-Acl -Path $Path -AclObject $acl
Write-Host "Directory ACL now grants the current user only. Move the PEM in separately. This command did not read a key."
