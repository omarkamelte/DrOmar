# Legacy shim. Never update the old plugin in place across the identity change.
function Install-EngOmar { throw "Product renamed to DrOmar. Follow docs/migration-dromar.md." }
function Update-EngOmar { throw "Product renamed to DrOmar. Follow docs/migration-dromar.md; do not update engomar in place." }
Export-ModuleMember -Function Install-EngOmar, Update-EngOmar
