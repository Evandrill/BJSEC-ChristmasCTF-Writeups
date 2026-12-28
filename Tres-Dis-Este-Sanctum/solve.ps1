$ErrorActionPreference = 'Stop'
$inputPath = Join-Path $PSScriptRoot 'gifts.enc'
$key = [Text.Encoding]::ASCII.GetBytes('NorthPole2024Key')

if (-not (Test-Path -LiteralPath $inputPath)) {
    throw "Fichier absent : $inputPath"
}

$cipher = [IO.File]::ReadAllBytes($inputPath)
$tripleDes = [Security.Cryptography.TripleDES]::Create()
$tripleDes.Mode = [Security.Cryptography.CipherMode]::ECB
$tripleDes.Padding = [Security.Cryptography.PaddingMode]::None
$tripleDes.Key = $key
$decryptor = $tripleDes.CreateDecryptor()
try {
    $plain = $decryptor.TransformFinalBlock($cipher, 0, $cipher.Length)
}
finally {
    $decryptor.Dispose()
    $tripleDes.Dispose()
}

$text = [Text.Encoding]::ASCII.GetString($plain)
$match = [regex]::Match($text, 'BJSEC\{[^}]+\}')
if (-not $match.Success) {
    throw 'Le texte déchiffré ne contient pas de flag BJSEC.'
}
Write-Output $match.Value
