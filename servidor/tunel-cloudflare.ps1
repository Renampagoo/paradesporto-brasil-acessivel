# Túnel público gratuito do Cloudflare (sem limite apertado de dados, ao contrário do ngrok gratuito).
# Publica o servidor local http://127.0.0.1:8765. O endereço (…trycloudflare.com) muda a cada reinício.
# O endereço atual fica gravado em servidor\endereco-publico.txt.
$exe = "C:\Program Files (x86)\cloudflared\cloudflared.exe"
$log = Join-Path $PSScriptRoot "cloudflared.log"
$txt = Join-Path $PSScriptRoot "endereco-publico.txt"
$Host.UI.RawUI.WindowTitle = "Túnel Cloudflare - site Paradesporto (não feche)"
while ($true) {
    Remove-Item $log -ErrorAction SilentlyContinue
    $p = Start-Process -FilePath $exe -ArgumentList "tunnel","--no-autoupdate","--url","http://127.0.0.1:8765","--logfile",$log -NoNewWindow -PassThru
    $url = $null
    for ($i = 0; $i -lt 60 -and -not $url; $i++) {
        Start-Sleep -Seconds 1
        if (Test-Path $log) { $m = Select-String -Path $log -Pattern "https://[a-z0-9-]+\.trycloudflare\.com" | Select-Object -First 1; if ($m) { $url = $m.Matches[0].Value } }
    }
    if ($url) { Set-Content -Path $txt -Value $url -Encoding utf8; Write-Host "`nEndereço público: $url`n" -ForegroundColor Green }
    $p.WaitForExit()
    Write-Host "Túnel caiu; reabrindo em 5 s..." -ForegroundColor Yellow
    Start-Sleep -Seconds 5
}
