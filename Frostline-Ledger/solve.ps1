$ErrorActionPreference = 'Stop'
$directory = (& wsl wslpath -a $PSScriptRoot).Trim()
if ($LASTEXITCODE -ne 0 -or -not $directory) {
    throw 'WSL est requis pour lancer le binaire Linux frostline.'
}

wsl --cd $directory ./frostline --route route.txt --ticket 'NORTHSTAR-LEDGER-24!' --proof proof.bin
if ($LASTEXITCODE -ne 0) {
    throw "Le solveur frostline a échoué avec le code $LASTEXITCODE."
}

Write-Output "Preuve prête dans $PSScriptRoot\proof.bin"
