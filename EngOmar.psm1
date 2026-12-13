# Import this module explicitly. No profile modification or global aliases.
function Install-EngOmar {
    [CmdletBinding()]
    param([string]$Ref)
    $argsList = @("plugins", "install", "omarkamelte/EngOmar")
    if ($Ref) { $argsList += @("--ref", $Ref) }
    & hermes @argsList
    if ($LASTEXITCODE -ne 0) { throw "Hermes plugin install failed." }
    Write-Host "Check 'hermes plugins list', enable engomar if needed, then restart Hermes."
}
function Update-EngOmar {
    [CmdletBinding()]
    param([string]$Ref)
    if ($Ref) {
        & hermes plugins install omarkamelte/EngOmar --force --ref $Ref
    } else {
        & hermes plugins update engomar
    }
    if ($LASTEXITCODE -ne 0) { throw "Hermes plugin update failed." }
    Write-Host "Review the result and restart Hermes. User data is outside the plugin tree."
}
# Optional exact branded commands. Import with -NoClobber to protect existing commands.
function Install {
    [CmdletBinding()]
    param([Parameter(Mandatory, Position=0)][ValidateSet("EngOmar")][string]$Product,[string]$Ref)
    Install-EngOmar -Ref $Ref
}
function Update {
    [CmdletBinding()]
    param([Parameter(Mandatory, Position=0)][ValidateSet("EngOmar")][string]$Product,[string]$Ref)
    Update-EngOmar -Ref $Ref
}
Export-ModuleMember -Function Install-EngOmar, Update-EngOmar, Install, Update
