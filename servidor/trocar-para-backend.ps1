<#
.SYNOPSIS
  Troca o site no ar do servidor antigo (servidor/servidor.py, pasta site/) para o backend novo (backend/run.py,
  pasta frontend/site + API). O site fica fora do ar por 1 a 2 segundos. O endereço do túnel não muda.

.DESCRIPTION
  1. roda os testes do backend (para se algum falhar)
  2. para o servidor antigo na porta (só se for o servidor/servidor.py)
  3. inicia o backend novo na mesma porta, em segundo plano, e espera /api/saude responder
  4. apaga a cópia congelada site/ com segurança: primeiro desfaz os atalhos (junções) para as pastas grandes,
     confere que não sobrou nenhum, e só então apaga o resto (os PDFs e vídeos em frontend/site não são tocados)

.EXAMPLE
  .\servidor\trocar-para-backend.ps1
  .\servidor\trocar-para-backend.ps1 -ManterCopia     # não apaga a cópia site/ (para poder voltar rápido)
#>
param(
  [int]$Porta = 8765,
  [switch]$ManterCopia
)
$ErrorActionPreference = 'Stop'
$raiz = Split-Path -Parent $PSScriptRoot
$python = (Get-Command python -ErrorAction Stop).Source

Write-Host '1/4 Testes do backend...'
Push-Location (Join-Path $raiz 'backend\tests')
& $python -m unittest discover -s . -p 'test_*.py'
$ok = $LASTEXITCODE
Pop-Location
if ($ok -ne 0) { Write-Host 'Testes falharam: nada foi trocado.' -ForegroundColor Red; exit 1 }

Write-Host '2/4 Parando o servidor antigo...'
$con = Get-NetTCPConnection -LocalPort $Porta -State Listen -ErrorAction SilentlyContinue
foreach ($c in $con) {
  $p = Get-CimInstance Win32_Process -Filter "ProcessId=$($c.OwningProcess)"
  if ($p.CommandLine -notmatch 'servidor\\servidor\.py|backend\\run\.py|backend/run\.py') {
    Write-Host "A porta $Porta está com outro programa: $($p.CommandLine). Nada foi trocado." -ForegroundColor Red; exit 1
  }
  Stop-Process -Id $c.OwningProcess -Force -Confirm:$false
}

Write-Host '3/4 Iniciando o backend...'
$log = Join-Path $raiz 'servidor\backend.log'
Start-Process -FilePath $python -ArgumentList '-P', (Join-Path $raiz 'backend\run.py'), '--porta', $Porta, '--host', '127.0.0.1' `
  -WorkingDirectory $raiz -WindowStyle Hidden -RedirectStandardError $log
$no_ar = $false
foreach ($i in 1..40) {
  try { if ((Invoke-WebRequest "http://127.0.0.1:$Porta/api/saude" -UseBasicParsing -TimeoutSec 2).StatusCode -eq 200) { $no_ar = $true; break } } catch { }
  Start-Sleep -Milliseconds 250
}
if (-not $no_ar) {
  Write-Host "O backend não respondeu. Veja $log. Para voltar ao antigo (a cópia site/ ainda existe): python -P servidor\servidor.py --porta $Porta" -ForegroundColor Red; exit 1
}
Write-Host "Backend no ar em http://127.0.0.1:$Porta/" -ForegroundColor Green

if ($ManterCopia) { Write-Host '4/4 Cópia site/ mantida (-ManterCopia).'; exit 0 }
Write-Host '4/4 Apagando a cópia congelada site/...'
$copia = Join-Path $raiz 'site'
if (Test-Path $copia) {
  # desfaz SÓ os atalhos (rmdir numa junção não apaga o conteúdo do destino)
  Get-ChildItem $copia -Recurse -Force -Attributes ReparsePoint -ErrorAction SilentlyContinue | ForEach-Object {
    cmd /c rmdir "$($_.FullName)"
  }
  $restam = Get-ChildItem $copia -Recurse -Force -Attributes ReparsePoint -ErrorAction SilentlyContinue
  if ($restam) { Write-Host 'Ainda há atalhos em site/: a cópia não foi apagada, por segurança.' -ForegroundColor Yellow; exit 1 }
  Remove-Item $copia -Recurse -Force -Confirm:$false
}
Write-Host 'Pronto.' -ForegroundColor Green
