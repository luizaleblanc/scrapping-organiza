# Compila artigo/latex/main.tex e grava o resultado em artigo/pdf/artigo.pdf.
# Uso, de qualquer pasta:  powershell -ExecutionPolicy Bypass -File artigo/compilar.ps1

$ErrorActionPreference = 'Stop'

# MiKTeX instalado só para o usuário; funciona mesmo que o terminal não tenha o PATH atualizado.
$bin = Join-Path $env:LOCALAPPDATA 'Programs\MiKTeX\miktex\bin\x64'
if (Test-Path $bin) { $env:PATH = "$bin;$env:PATH" }

$latex = Join-Path $PSScriptRoot 'latex'
$pdf   = Join-Path $PSScriptRoot 'pdf'
New-Item -ItemType Directory -Force (Join-Path $latex 'build'), $pdf | Out-Null

Push-Location $latex
try {
    $opts = @('-interaction=nonstopmode', '-output-directory=build', 'main.tex')
    pdflatex @opts | Out-Null
    biber --input-directory build --output-directory build main | Out-Null
    pdflatex @opts | Out-Null
    pdflatex @opts | Out-Null

    $erros = Select-String -Path 'build\main.log' -Pattern '^!' | Select-Object -First 5
    if ($erros) { $erros | ForEach-Object { Write-Host $_.Line -ForegroundColor Red } }

    Copy-Item 'build\main.pdf' (Join-Path $pdf 'artigo.pdf') -Force
    Write-Host "PDF gerado: $(Join-Path $pdf 'artigo.pdf')" -ForegroundColor Green
}
finally {
    Pop-Location
}
