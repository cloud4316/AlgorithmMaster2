# Боевой запуск AlgorithmMaster в локальной сети: без DEBUG, через waitress.
# Запуск: powershell -ExecutionPolicy Bypass -File start_prod.ps1
Set-Location $PSScriptRoot

# Все IPv4 этого ПК (Ethernet, Wi-Fi, VPN) — по любому из них сайт должен открываться.
$ips = @(Get-NetIPAddress -AddressFamily IPv4 |
         Where-Object { $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.*' } |
         Select-Object -ExpandProperty IPAddress)
# Для подсказки берём адрес локальной сети, а не VPN.
$ip = ($ips | Where-Object { $_ -like '192.168.*' } | Select-Object -First 1)
if (-not $ip) { $ip = $ips | Select-Object -First 1 }

$env:DEBUG = '0'
$env:DJANGO_ALLOWED_HOSTS = (@($ips) + @($env:COMPUTERNAME, 'localhost', '127.0.0.1') + @($env:EXTRA_HOSTS -split ',' | Where-Object { $_ })) -join ','
$env:DJANGO_CSRF_ORIGINS  = (@($ips | ForEach-Object { "http://${_}:8000" })) -join ','
# Если сайт отдаётся через HTTPS-прокси, раскомментируйте:
# $env:USE_HTTPS = '1'

Write-Host "Подготовка: миграции, статика, очистка ПДн по сроку..." -ForegroundColor Cyan
python manage.py migrate --noinput
python manage.py collectstatic --noinput | Select-Object -Last 1
python manage.py purge_personal_data

Write-Host ""
Write-Host "Сайт: http://${ip}:8000   (остановка — Ctrl+C)" -ForegroundColor Green
python -m waitress --listen=0.0.0.0:8000 --threads=8 algorithm_site.wsgi:application
