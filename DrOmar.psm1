# Import explicitly; no profile modifications.
function Install-DrOmar {
    [CmdletBinding()]
    param([string]$Ref)
    $argsList = @("plugins", "install", "omarkamelte/DrOmar")
    if ($Ref) { $argsList += @("--ref", $Ref) }
    & hermes @argsList
    if ($LASTEXITCODE -ne 0) { throw "Hermes plugin install failed." }
}
function Update-DrOmar {
    [CmdletBinding()]
    param([string]$Ref)
    if ($Ref) { & hermes plugins install omarkamelte/DrOmar --force --ref $Ref }
    else { & hermes plugins update dromar }
    if ($LASTEXITCODE -ne 0) { throw "Hermes plugin update failed." }
}
Export-ModuleMember -Function Install-DrOmar, Update-DrOmar
