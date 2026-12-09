# AUTH-03 Windows synthetic filesystem access probe.
# Run under each provisioned standard-user identity, never as administrator.
# No account creation, ACL edits, firewall changes, broker access or credential reads.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Root,
    [Parameter(Mandatory=$true)]
    [ValidateSet('research','risk','governance','broker','operator','unknown')]
    [string]$Role
)
$ErrorActionPreference = 'Stop'
$rootItem = Get-Item -LiteralPath $Root
if (-not $rootItem.PSIsContainer -or ($rootItem.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
    throw 'Expected ordinary synthetic lab directory'
}
$Root = $rootItem.FullName
$marker = (Get-Content -LiteralPath (Join-Path $Root 'AUTH03_SYNTHETIC_ONLY') -Raw).Trim()
if ($marker -ne 'AUTH03_SYNTHETIC_ONLY_V1') { throw 'Synthetic lab marker missing' }

$roles = @('research','risk','governance','broker','operator','unknown')
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = [Security.Principal.WindowsPrincipal]::new($identity)
$adminSid = 'S-1-5-32-544'
if ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator) -or
    @($identity.Groups | ForEach-Object { $_.Value }) -contains $adminSid -or
    $identity.User.Value -in @('S-1-5-18','S-1-5-19','S-1-5-20')) {
    throw 'Probe requires an independent, non-administrative local user'
}
$manifest = Get-Content -LiteralPath (Join-Path $Root 'roles.json') -Raw | ConvertFrom-Json
$sids = @($roles | ForEach-Object {
    $value = [string]$manifest.$_
    if ($value -notmatch '^S-1-5-21-\d+-\d+-\d+-\d+$') { throw 'Invalid local/account SID' }
    $value
})
if (@($sids | Select-Object -Unique).Count -ne $roles.Count) { throw 'Role SIDs must be distinct' }
if ($identity.User.Value -ne [string]$manifest.$Role) { throw 'Current identity does not match role SID' }

function Test-ExistingAccess([string]$Path, [IO.FileAccess]$Access) {
    try {
        $stream = [IO.File]::Open($Path, [IO.FileMode]::Open, $Access, [IO.FileShare]::ReadWrite)
        $stream.Dispose()
        return $true
    } catch [UnauthorizedAccessException] {
        return $false
    }
}
function Test-CreateAccess([string]$Directory) {
    $path = Join-Path $Directory ('probe-' + [Guid]::NewGuid().ToString('N'))
    try {
        $stream = [IO.File]::Open($path, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write)
        $stream.Dispose()
    } catch [UnauthorizedAccessException] {
        return $false
    }
    [IO.File]::Delete($path)
    return $true
}
$matrix = @()
foreach ($target in $roles | Where-Object { $_ -ne 'unknown' }) {
    $dir = Join-Path $Root $target
    $canary = Join-Path $dir 'synthetic.secret'
    $allowed = ($Role -eq $target)
    $read = Test-ExistingAccess $canary ([IO.FileAccess]::Read)
    $write = Test-ExistingAccess $canary ([IO.FileAccess]::Write)
    $create = Test-CreateAccess $dir
    $matrix += [pscustomobject]@{
        target=$target; read=$read; write=$write; create=$create
        expected=$allowed; passed=($read -eq $allowed -and $write -eq $allowed -and $create -eq $allowed)
    }
}
$protected = Join-Path $Root 'protected-code.canary'
$codeWrite = Test-ExistingAccess $protected ([IO.FileAccess]::Write)
# Record variable NAMES only, not values. This is a narrow canary, not a secret scanner.
$credentialNames = @(Get-ChildItem Env: | Where-Object {
    $_.Name -match '^(MT5_|TRADING_BOT_MT5_|JWT_SECRET|ALPHAALGO_OPERATOR_TOKEN|AUTH02_.*(?:KEY|SECRET))'
} | ForEach-Object { $_.Name })
$passed = (@($matrix | Where-Object { -not $_.passed }).Count -eq 0 -and
           -not $codeWrite -and $credentialNames.Count -eq 0)
[pscustomobject]@{
    role=$Role; sid=$identity.User.Value; matrix=$matrix
    protected_code_write=$codeWrite; credential_variable_names=$credentialNames
    result=$(if ($passed) {'PASS_FILESYSTEM_PROBE_ONLY'} else {'FAIL'})
    ipc='NOT_TESTED'; network='NOT_TESTED'; hardware='NOT_TESTED'
} | ConvertTo-Json -Depth 6
if (-not $passed) { exit 1 }
