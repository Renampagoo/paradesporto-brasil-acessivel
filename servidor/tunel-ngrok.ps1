<#
.SYNOPSIS
  Publica o servidor local do site Paradesporto na internet por um túnel ngrok.

.DESCRIPTION
  Sobe o servidor local (se ainda não estiver rodando) e abre o túnel. Dois modos:

  -Modo ssh     (padrão) túnel SSH reverso do ngrok, sem instalar nada além do OpenSSH do Windows.
                Autenticação por chave SSH: cadastre sua chave pública em https://dashboard.ngrok.com/ssh-keys
                Comando usado: ssh -R 443:localhost:<porta> v2@connect.ngrok-agent.com http

  -Modo agente  usa o programa ngrok (winget install ngrok.ngrok).
                Autenticação por authtoken: ngrok config add-authtoken SEU_TOKEN
                (o token fica em https://dashboard.ngrok.com/get-started/your-authtoken)

  O endereço público aparece na tela. Ctrl+C fecha o túnel e o servidor iniciado por este script.
  Recomendado: -ComSenha, para que só quem tiver usuário e senha veja o site (proteção feita pelo
  próprio servidor local, funciona em qualquer plano do ngrok).

.EXAMPLE
  .\servidor\tunel-ngrok.ps1 -ComSenha
  .\servidor\tunel-ngrok.ps1 -Modo agente -ComSenha
  .\servidor\tunel-ngrok.ps1 -Modo agente -Dominio meu-dominio.ngrok-free.app
  .\servidor\tunel-ngrok.ps1 -Modo ssh -Regiao sa
  .\servidor\tunel-ngrok.ps1 -Verificar          # só confere se está tudo pronto, sem abrir o túnel

  Configuração no arquivo .env da raiz do projeto (veja .env.example): NGROK_AUTHTOKEN, NGROK_DOMAIN,
  NGROK_MODO e PD_PORTA. Parâmetros passados na linha de comando têm prioridade sobre o .env.
#>
param(
  [ValidateSet('ssh', 'agente')][string]$Modo = 'ssh',
  [int]$Porta = 8765,
  [string]$Dominio = '',            # domínio reservado/estático da sua conta ngrok (opcional)
  [ValidateSet('', 'us', 'eu', 'ap', 'au', 'in', 'jp', 'sa')][string]$Regiao = '',  # só no modo ssh
  [string]$ChaveSsh = '',           # caminho da chave privada (opcional; padrão do ssh)
  [switch]$ComSenha,
  [switch]$Verificar
)
$ErrorActionPreference = 'Stop'
$raiz = Split-Path -Parent $PSScriptRoot

# ---------------------------------------------------------------- arquivo .env (raiz do projeto)
# Linhas CHAVE=valor; # para comentários. Variáveis já definidas no ambiente têm prioridade.
$arqEnv = Join-Path $raiz '.env'
if (Test-Path $arqEnv) {
  foreach ($linha in Get-Content -Path $arqEnv -Encoding UTF8) {
    if ($linha -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$') {
      $k = $Matches[1]; $v = $Matches[2].Trim('"').Trim("'")
      if ($v -and -not [Environment]::GetEnvironmentVariable($k, 'Process')) { Set-Item -Path "Env:$k" -Value $v }
    }
  }
}
# o que vier na linha de comando vale mais que o .env
if (-not $PSBoundParameters.ContainsKey('Modo') -and $env:NGROK_MODO -in @('ssh', 'agente')) { $Modo = $env:NGROK_MODO }
if (-not $PSBoundParameters.ContainsKey('Dominio') -and $env:NGROK_DOMAIN) { $Dominio = $env:NGROK_DOMAIN }
if (-not $PSBoundParameters.ContainsKey('Porta') -and $env:PD_PORTA -match '^\d+$') { $Porta = [int]$env:PD_PORTA }
$Dominio = ($Dominio -replace '^https?://', '').TrimEnd('/')

function Escreve-Ok($t) { Write-Host "  [ok] $t" -ForegroundColor Green }
function Escreve-Falta($t) { Write-Host "  [falta] $t" -ForegroundColor Yellow }
function Porta-Ocupada([int]$p) {
  try { $c = New-Object Net.Sockets.TcpClient; $c.Connect('127.0.0.1', $p); $c.Close(); return $true } catch { return $false }
}

# ---------------------------------------------------------------- verificações
Write-Host "Verificando o ambiente (modo $Modo)..."
$pronto = $true
$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) { $python = Get-Command py -ErrorAction SilentlyContinue }
if ($python) { Escreve-Ok "Python: $($python.Source)" } else { Escreve-Falta 'Python 3 (winget install Python.Python.3.12)'; $pronto = $false }
if (Test-Path (Join-Path $raiz 'site\index.html')) { Escreve-Ok 'site gerado (site\index.html)' }
else { Escreve-Falta 'site não gerado: rode python -P scraper\build.py'; $pronto = $false }

if ($Modo -eq 'ssh') {
  $ssh = Get-Command ssh -ErrorAction SilentlyContinue
  if ($ssh) { Escreve-Ok "OpenSSH: $($ssh.Source)" } else { Escreve-Falta 'OpenSSH (Configurações > Aplicativos > Recursos opcionais > Cliente OpenSSH)'; $pronto = $false }
  $chaves = if ($ChaveSsh) { @("$ChaveSsh.pub") } else { @("$env:USERPROFILE\.ssh\id_ed25519.pub", "$env:USERPROFILE\.ssh\id_rsa.pub", "$env:USERPROFILE\.ssh\id_ecdsa.pub") }
  $pub = $chaves | Where-Object { Test-Path $_ } | Select-Object -First 1
  if ($pub) {
    Escreve-Ok "chave SSH pública: $pub"
    Write-Host '        Ela precisa estar cadastrada em https://dashboard.ngrok.com/ssh-keys (cole o conteúdo do arquivo .pub).'
  } else {
    Escreve-Falta 'chave SSH. Crie uma com:  ssh-keygen -t ed25519'
    Write-Host '        Depois cadastre o conteúdo de %USERPROFILE%\.ssh\id_ed25519.pub em https://dashboard.ngrok.com/ssh-keys'
    $pronto = $false
  }
} else {
  $ngrok = Get-Command ngrok -ErrorAction SilentlyContinue
  if ($ngrok) { Escreve-Ok "ngrok: $($ngrok.Source)" } else { Escreve-Falta 'ngrok (winget install ngrok.ngrok)'; $pronto = $false }
  if ($ngrok) {
    # locais padrão do arquivo de configuração do ngrok v3 (e o antigo, da v2)
    $candidatos = @((Join-Path $env:LOCALAPPDATA 'ngrok\ngrok.yml'), (Join-Path $env:APPDATA 'ngrok\ngrok.yml'), (Join-Path $env:USERPROFILE '.ngrok2\ngrok.yml'))
    $arq = $candidatos | Where-Object { (Test-Path $_) -and (Select-String -Path $_ -Pattern '^\s*authtoken\s*:\s*\S+' -Quiet) } | Select-Object -First 1
    if ($env:NGROK_AUTHTOKEN) { Escreve-Ok 'authtoken configurado (arquivo .env ou variável NGROK_AUTHTOKEN)' }
    elseif ($arq) { Escreve-Ok "authtoken configurado ($arq)" }
    else {
      Escreve-Falta 'authtoken do ngrok. Copie o seu em https://dashboard.ngrok.com/get-started/your-authtoken'
      Write-Host "        e cole depois de NGROK_AUTHTOKEN= no arquivo $arqEnv"
      $pronto = $false
    }
  }
}
if ($Dominio) { Escreve-Ok "endereço público: https://$Dominio" }
if ($Verificar) { if ($pronto) { Write-Host 'Tudo pronto.' -ForegroundColor Green; exit 0 } else { exit 1 } }
if (-not $pronto) { Write-Host 'Resolva os itens acima e rode o script de novo.' -ForegroundColor Red; exit 1 }

# ---------------------------------------------------------------- servidor local
$proc = $null
if (Porta-Ocupada $Porta) {
  Write-Host "Já há um servidor na porta $Porta; o túnel vai usá-lo." -ForegroundColor Cyan
  if ($ComSenha) { Write-Host '  Atenção: a senha só vale se esse servidor tiver sido iniciado com -ComSenha.' -ForegroundColor Yellow }
} else {
  if ($ComSenha) {
    $env:PD_USUARIO = Read-Host 'Usuário para acessar o site'
    $seg = Read-Host 'Senha (mínimo 8 caracteres)' -AsSecureString
    $env:PD_SENHA = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($seg))
    if ($env:PD_SENHA.Length -lt 8) { Write-Host 'Senha muito curta.' -ForegroundColor Red; exit 1 }
  } else {
    Write-Host 'Aviso: sem -ComSenha, qualquer pessoa com o endereço do túnel poderá abrir o site.' -ForegroundColor Yellow
  }
  $log = Join-Path $env:TEMP "paradesporto-servidor-$Porta.log"
  $proc = Start-Process -FilePath $python.Source -ArgumentList @('-P', "`"$(Join-Path $raiz 'servidor\servidor.py')`"", '--porta', $Porta, '--host', '127.0.0.1') `
    -WindowStyle Hidden -PassThru -RedirectStandardError $log
  Remove-Item Env:PD_USUARIO, Env:PD_SENHA -ErrorAction SilentlyContinue
  for ($i = 0; $i -lt 20 -and -not (Porta-Ocupada $Porta); $i++) { Start-Sleep -Milliseconds 250 }
  if (-not (Porta-Ocupada $Porta)) { Write-Host "O servidor não subiu. Veja $log" -ForegroundColor Red; exit 1 }
  Write-Host "Servidor local em http://localhost:$Porta/ (registro em $log)" -ForegroundColor Cyan
}

# ---------------------------------------------------------------- túnel
try {
  if ($Modo -eq 'ssh') {
    $hostNgrok = if ($Regiao) { "connect.$Regiao.ngrok-agent.com" } else { 'connect.ngrok-agent.com' }
    $remoto = if ($Dominio) { "$($Dominio):443:localhost:$Porta" } else { "443:localhost:$Porta" }
    $argsTunel = @('-R', $remoto, '-o', 'ServerAliveInterval=30', '-o', 'ExitOnForwardFailure=yes')
    if ($ChaveSsh) { $argsTunel += @('-i', $ChaveSsh) }
    $argsTunel += @("v2@$hostNgrok", 'http')
    Write-Host "Abrindo túnel SSH: ssh $($argsTunel -join ' ')" -ForegroundColor Cyan
    Write-Host 'Na primeira vez o ssh pergunta se confia no servidor do ngrok: responda yes.'
    Write-Host 'O endereço público (https://....ngrok...) aparece abaixo. Ctrl+C para encerrar.'
    & $ssh.Source @argsTunel
  } else {
    $argsTunel = @('http', "$Porta")
    if ($Dominio) { $argsTunel += @('--url', "https://$Dominio") }
    Write-Host "Abrindo túnel: ngrok $($argsTunel -join ' ')" -ForegroundColor Cyan
    Write-Host 'O endereço público aparece na linha "Forwarding". Painel local: http://127.0.0.1:4040  Ctrl+C para encerrar.'
    # o token vai pela variável de ambiente NGROK_AUTHTOKEN (lida pelo ngrok), sem aparecer na linha de comando
    & $ngrok.Source @argsTunel
  }
} finally {
  if ($proc -and -not $proc.HasExited) {
    Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
    Write-Host 'Servidor local encerrado.' -ForegroundColor Cyan
  }
}
