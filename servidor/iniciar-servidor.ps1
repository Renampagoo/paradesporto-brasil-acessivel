<#
.SYNOPSIS
  Inicia o backend do site Paradesporto (API + frontend): backend/run.py.

.EXAMPLE
  .\servidor\iniciar-servidor.ps1
  .\servidor\iniciar-servidor.ps1 -Porta 9000 -Abrir
  .\servidor\iniciar-servidor.ps1 -Rede          # visível para outros aparelhos da rede local
  .\servidor\iniciar-servidor.ps1 -ComSenha      # pede usuário e senha para proteger o site
#>
param(
  [int]$Porta = 8765,
  [switch]$Rede,
  [switch]$ComSenha,
  [switch]$Abrir
)
$ErrorActionPreference = 'Stop'
$raiz = Split-Path -Parent $PSScriptRoot

$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) { $python = Get-Command py -ErrorAction SilentlyContinue }
if (-not $python) { Write-Host 'Python 3 não encontrado. Instale com: winget install Python.Python.3.12' -ForegroundColor Red; exit 1 }
& $python.Source -c "import flask" 2>$null
if ($LASTEXITCODE -ne 0) { Write-Host 'Instale as dependências: python -m pip install -r backend\requirements.txt' -ForegroundColor Red; exit 1 }

if ($ComSenha) {
  $env:PD_USUARIO = Read-Host 'Usuário para acessar o site'
  $seg = Read-Host 'Senha (mínimo 8 caracteres)' -AsSecureString
  $env:PD_SENHA = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($seg))
  if ($env:PD_SENHA.Length -lt 8) { Write-Host 'Senha muito curta.' -ForegroundColor Red; exit 1 }
}

$hostIp = if ($Rede) { '0.0.0.0' } else { '127.0.0.1' }
if ($Abrir) { Start-Process "http://localhost:$Porta/" }
try {
  & $python.Source -P (Join-Path $raiz 'backend\run.py') --porta $Porta --host $hostIp
} finally {
  Remove-Item Env:PD_USUARIO, Env:PD_SENHA -ErrorAction SilentlyContinue
}
