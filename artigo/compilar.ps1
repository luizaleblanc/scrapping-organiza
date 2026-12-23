# Compila o material suplementar e o artigo e grava os PDFs em artigo/pdf/.
# Uso, de qualquer pasta:  powershell -ExecutionPolicy Bypass -File artigo/compilar.ps1

$ErrorActionPreference = 'Stop'

# MiKTeX instalado só para o usuário; funciona mesmo que o terminal não tenha o PATH atualizado.
$bin = Join-Path $env:LOCALAPPDATA 'Programs\MiKTeX\miktex\bin\x64'
if (Test-Path $bin) { $env:PATH = "$bin;$env:PATH" }

$latex = Join-Path $PSScriptRoot 'latex'
$pdf   = Join-Path $PSScriptRoot 'pdf'
New-Item -ItemType Directory -Force (Join-Path $latex 'build'), $pdf | Out-Null

function Invoke-Pdflatex($doc) {
    pdflatex -interaction=nonstopmode -output-directory=build "$doc.tex" | Out-Null
}

Push-Location $latex
try {
    # 1) suplementar primeiro: o artigo lê build/suplementar.aux para as referências às tabelas S
    Invoke-Pdflatex 'suplementar'; Invoke-Pdflatex 'suplementar'

    # 2) artigo, com bibliografia
    Invoke-Pdflatex 'main'
    biber --input-directory build --output-directory build main | Out-Null
    Invoke-Pdflatex 'main'; Invoke-Pdflatex 'main'

    foreach ($doc in 'suplementar', 'main') {
        $erros = Select-String -Path "build\$doc.log" -Pattern '^!|undefined' | Select-Object -First 5
        if ($erros) { $erros | ForEach-Object { Write-Host "${doc}: $($_.Line)" -ForegroundColor Red } }
    }

    Copy-Item 'build\main.pdf' (Join-Path $pdf 'artigo.pdf') -Force
    Copy-Item 'build\suplementar.pdf' (Join-Path $pdf 'material_suplementar.pdf') -Force
    Write-Host "PDFs gerados em $pdf" -ForegroundColor Green
}
finally {
    Pop-Location
}
