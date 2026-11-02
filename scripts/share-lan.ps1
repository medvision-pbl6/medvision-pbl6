[CmdletBinding()]
param(
    [string]$IpAddress,
    [switch]$OpenFirewall,
    [switch]$LocalOnly
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$OutputEncoding = [Text.UTF8Encoding]::new($false)
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot

function Get-DotEnvValue([string]$Name, [string]$Default) {
    $line = Get-Content -LiteralPath '.env' -ErrorAction Stop |
        Where-Object { $_ -match ('^' + [regex]::Escape($Name) + '=') } |
        Select-Object -First 1
    if (-not $line) { return $Default }
    return (($line -split '=', 2)[1].Trim()).Trim('"').Trim("'")
}

function Find-LanConfiguration([string]$RequestedAddress) {
    $configurations = Get-NetIPConfiguration |
        Where-Object { $_.NetAdapter.Status -eq 'Up' -and $_.IPv4Address -and $_.IPv4DefaultGateway }
    if ($RequestedAddress) {
        $configuration = $configurations | Where-Object { $_.IPv4Address.IPAddress -contains $RequestedAddress } | Select-Object -First 1
        if (-not $configuration) { throw "IPv4 $RequestedAddress không thuộc card mạng LAN đang hoạt động." }
        return $configuration
    }
    $defaultRoutes = Get-NetRoute -DestinationPrefix '0.0.0.0/0' -ErrorAction SilentlyContinue | Sort-Object RouteMetric
    foreach ($route in $defaultRoutes) {
        $configuration = $configurations | Where-Object { $_.InterfaceIndex -eq $route.InterfaceIndex } | Select-Object -First 1
        if ($configuration) { return $configuration }
    }
    throw 'Không tìm thấy IPv4 LAN. Hãy truyền thủ công: -IpAddress 192.168.x.x'
}

function Test-Administrator {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = [Security.Principal.WindowsPrincipal]::new($identity)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

$frontendPort = [int](Get-DotEnvValue 'FRONTEND_PORT' '5173')
$backendPort = [int](Get-DotEnvValue 'BACKEND_PORT' '8000')
$originalCors = Get-DotEnvValue 'CORS_ORIGINS' 'http://localhost:5173'
$interfaceAlias = $null
$networkCategory = $null

if ($LocalOnly) {
    $shareAddress = 'localhost'
    $corsOrigins = 'http://localhost:' + $frontendPort
} else {
    $configuration = Find-LanConfiguration $IpAddress
    $shareAddress = $configuration.IPv4Address.IPAddress | Select-Object -First 1
    $interfaceAlias = $configuration.InterfaceAlias
    $profile = Get-NetConnectionProfile -InterfaceIndex $configuration.InterfaceIndex -ErrorAction SilentlyContinue
    $networkCategory = $profile.NetworkCategory
    $lanOrigin = 'http://' + $shareAddress + ':' + $frontendPort
    $corsList = @($originalCors -split ',' | ForEach-Object { $_.Trim() } | Where-Object { $_ })
    $corsOrigins = (@($corsList + $lanOrigin) | Select-Object -Unique) -join ','
}

if ($OpenFirewall -and -not $LocalOnly) {
    if (-not (Test-Administrator)) { throw 'Tùy chọn -OpenFirewall cần PowerShell Run as administrator.' }
    if ($networkCategory -ne 'Private') {
        throw "Mạng $interfaceAlias đang là $networkCategory. Chỉ mở firewall khi đây là mạng tin cậy và đã đặt NetworkCategory thành Private."
    }
    foreach ($port in @($frontendPort, $backendPort)) {
        $name = "MedVision LAN TCP $port"
        if (-not (Get-NetFirewallRule -DisplayName $name -ErrorAction SilentlyContinue)) {
            New-NetFirewallRule -DisplayName $name -Direction Inbound -Action Allow -Protocol TCP -LocalPort $port -Profile Private -InterfaceAlias $interfaceAlias | Out-Null
        }
    }
}

$previousCors = $env:CORS_ORIGINS
$previousApi = $env:VITE_API_BASE_URL
$previousPublicAppUrl = $env:VITE_PUBLIC_APP_URL
$previousDocsEnabled = $env:DOCS_ENABLED
try {
    $env:CORS_ORIGINS = $corsOrigins
    $env:VITE_API_BASE_URL = 'http://' + $shareAddress + ':' + $backendPort
    $env:VITE_PUBLIC_APP_URL = if ($LocalOnly) { '' } else { 'http://' + $shareAddress + ':' + $frontendPort }
    $env:DOCS_ENABLED = if ($LocalOnly) { 'true' } else { 'false' }
    Write-Host 'Đang cấu hình MedVision...' -ForegroundColor Cyan
    & docker compose up -d --force-recreate --no-deps backend worker frontend
    if ($LASTEXITCODE -ne 0) { throw "docker compose thất bại với exit code $LASTEXITCODE" }
} finally {
    $env:CORS_ORIGINS = $previousCors
    $env:VITE_API_BASE_URL = $previousApi
    $env:VITE_PUBLIC_APP_URL = $previousPublicAppUrl
    $env:DOCS_ENABLED = $previousDocsEnabled
}

if (-not $LocalOnly) {
    $pgadminContainer = & docker ps --filter 'name=^/medvision_pgadmin$' --format '{{.ID}}'
    if ($pgadminContainer) {
        & docker stop medvision_pgadmin | Out-Null
        Write-Host 'Đã dừng pgAdmin trong lúc chia sẻ LAN để không công khai trang quản trị database.' -ForegroundColor DarkYellow
    }
}

$healthUrl = 'http://localhost:' + $backendPort + '/api/v1/health'
$health = $null
$deadline = (Get-Date).AddSeconds(90)
do {
    try {
        $health = Invoke-RestMethod -Uri $healthUrl -TimeoutSec 3
        if ($health.status -eq 'ok') { break }
    } catch {}
    Start-Sleep -Seconds 2
} while ((Get-Date) -lt $deadline)
if (-not $health -or $health.status -ne 'ok') { throw "Backend chưa sẵn sàng tại $healthUrl" }

$webUrl = 'http://' + $shareAddress + ':' + $frontendPort
$apiUrl = 'http://' + $shareAddress + ':' + $backendPort + '/api/v1/health'
Write-Host ''
if ($LocalOnly) {
    Write-Host 'Đã khôi phục API URL và CORS về localhost.' -ForegroundColor Green
} else {
    Write-Host 'MEDVISION LAN SHARE ĐÃ SẴN SÀNG' -ForegroundColor Green
    Write-Host "Card mạng: $interfaceAlias ($networkCategory)"
    Write-Host "Web: $webUrl" -ForegroundColor Yellow
    Write-Host "Patient Login: $webUrl/login" -ForegroundColor Yellow
    Write-Host "Homepage: $webUrl"
    Write-Host "API health: $apiUrl"
    Write-Host 'Mở Web URL trên thiết bị cùng mạng Wi-Fi/LAN.'
    Write-Host 'Mỗi role nên dùng profile hoặc cửa sổ ẩn danh riêng.'
    if ($networkCategory -ne 'Private') {
        Write-Host 'Windows đang đánh dấu mạng này là Public nên có thể chặn thiết bị khác. Không mở firewall trên mạng không tin cậy.' -ForegroundColor Red
        Write-Host 'Nếu đây là Wi-Fi tin cậy, đổi mạng thành Private rồi chạy lại PowerShell quản trị với -OpenFirewall.' -ForegroundColor DarkYellow
    } elseif (-not $OpenFirewall) {
        Write-Host 'Nếu thiết bị khác không kết nối được, chạy lại PowerShell as administrator với -OpenFirewall.' -ForegroundColor DarkYellow
    }
}
