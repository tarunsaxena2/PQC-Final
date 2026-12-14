$utf8 = New-Object System.Text.UTF8Encoding($false)
function Write-Utf8 { param($Path, $Text) [System.IO.File]::WriteAllText((Join-Path $PWD.Path $Path), $Text, $utf8) }
function Append-Utf8 { param($Path, $Text) [System.IO.File]::AppendAllText((Join-Path $PWD.Path $Path), $Text, $utf8) }