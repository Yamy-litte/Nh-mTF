$ErrorActionPreference = 'Stop'

$script:ProjectRoot = (Resolve-Path -LiteralPath $PSScriptRoot).Path
$script:PowerShellExe = (Get-Process -Id $PID).Path
$script:DemoPorts = @(8000, 8080, 3000, 4200, 8081)
$script:DemoTerminalIds = [System.Collections.Generic.List[int]]::new()

function Write-Section {
    param([string]$Text)

    Write-Host ''
    Write-Host ('=' * 70) -ForegroundColor DarkCyan
    Write-Host $Text -ForegroundColor Cyan
    Write-Host ('=' * 70) -ForegroundColor DarkCyan
}

function Start-DemoTerminal {
    param(
        [Parameter(Mandatory = $true)][string]$Title,
        [Parameter(Mandatory = $true)][string]$Command
    )

    $root = $script:ProjectRoot.Replace("'", "''")
    $terminalCommand = "`$Host.UI.RawUI.WindowTitle = '$Title'; Set-Location -LiteralPath '$root'; $Command"
    $arguments = @(
        '-NoExit',
        '-NoProfile',
        '-ExecutionPolicy',
        'Bypass',
        '-Command',
        ('"' + $terminalCommand + '"')
    )

    $terminal = Start-Process -FilePath $script:PowerShellExe `
        -ArgumentList $arguments `
        -WorkingDirectory $script:ProjectRoot `
        -PassThru
    $script:DemoTerminalIds.Add($terminal.Id)
}

function Test-DemoPort {
    param([Parameter(Mandatory = $true)][int]$Port)

    $listeners = @(Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue)
    return ($listeners.Count -gt 0)
}

function Stop-DemoTerminals {
    foreach ($processId in @($script:DemoTerminalIds)) {
        $process = Get-Process -Id $processId -ErrorAction SilentlyContinue
        if (-not $process) {
            continue
        }

        & taskkill.exe /PID $processId /T /F | Out-Null
        if ($LASTEXITCODE -ne 0) {
            Write-Host "Could not close demo terminal PID $processId." -ForegroundColor Yellow
        }
        else {
            Write-Host "Closed demo terminal and its child processes (PID $processId)." -ForegroundColor Green
        }
    }
    $script:DemoTerminalIds.Clear()
}

function Start-JuiceShop {
    $state = docker container ls --all `
        --filter 'name=^/ai-waf-juice-shop$' `
        --format '{{.State}}'
    if ($LASTEXITCODE -ne 0) {
        throw 'Could not query Docker for the Juice Shop container.'
    }

    if ($state -eq 'running') {
        Write-Host 'OWASP Juice Shop is already running on 127.0.0.1:8081.' -ForegroundColor Green
        return
    }
    elseif ($state) {
        docker start ai-waf-juice-shop | Out-Null
        if ($LASTEXITCODE -ne 0) { throw 'Could not start the existing Juice Shop container.' }
    }
    else {
        docker run --detach --name ai-waf-juice-shop `
            --publish 127.0.0.1:8081:3000 `
            --restart unless-stopped `
            bkimminich/juice-shop:v20.5.0 | Out-Null
    }
    if ($LASTEXITCODE -ne 0) { throw 'Could not start the isolated Juice Shop container.' }
    $juiceShopReady = $false
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        try {
            Invoke-WebRequest -Uri 'http://127.0.0.1:8081' -TimeoutSec 2 | Out-Null
            $juiceShopReady = $true
            break
        }
        catch {
            Start-Sleep -Seconds 2
        }
    }
    if (-not $juiceShopReady) { throw 'Juice Shop did not respond on 127.0.0.1:8081 within 60 seconds.' }
    Write-Host 'OWASP Juice Shop is available at http://127.0.0.1:8081.' -ForegroundColor Green
}

function Start-DevMode {
    Write-Section 'Starting AI-WAF + OWASP Juice Shop (DEV)'
    Start-JuiceShop
    Start-DemoTerminal -Title 'Terminal 1 - ML Service :8000' `
        -Command 'python -m uvicorn src.ml_service.app:app --host 127.0.0.1 --port 8000'
    Start-DemoTerminal -Title 'Terminal 2 - WAF Proxy :8080' `
        -Command 'python -m uvicorn src.waf_proxy.app:app --host 127.0.0.1 --port 8080'
    Start-DemoTerminal -Title 'Terminal 3 - Node.js Dashboard :3000' `
        -Command 'node node-api/server.mjs'
    Start-DemoTerminal -Title 'Terminal 4 - Angular Dev :4200' `
        -Command "Set-Location -LiteralPath '$(Join-Path $script:ProjectRoot 'storefront')'; npm start"
    Write-Host 'Four service terminals have been opened; Juice Shop runs in Docker.' -ForegroundColor Green
}

function Show-SystemHealth {
    Write-Section 'System Health'

    try {
        $health = Invoke-RestMethod -Uri 'http://127.0.0.1:8000/health' -Method Get -TimeoutSec 3
        Write-Host 'ML Service GET /health: OK' -ForegroundColor Green
        Write-Host ($health | ConvertTo-Json -Depth 5) -ForegroundColor Gray
    }
    catch {
        Write-Host "ML Service GET /health: FAILED - $($_.Exception.Message)" -ForegroundColor Red
    }

    foreach ($port in $script:DemoPorts) {
        if (Test-DemoPort -Port $port) {
            Write-Host ("Port {0,-5} OPEN" -f $port) -ForegroundColor Green
        }
        else {
            Write-Host ("Port {0,-5} CLOSED" -f $port) -ForegroundColor Yellow
        }
    }
}

function Show-Menu {
    Clear-Host
    Write-Host '============================================================' -ForegroundColor DarkCyan
    Write-Host '       AI-WAF + OWASP JUICE SHOP DEMO CONTROL' -ForegroundColor Cyan
    Write-Host '============================================================' -ForegroundColor DarkCyan
    Write-Host ''
    Write-Host ' [1] Khoi tao demo (AI-WAF + Juice Shop)' -ForegroundColor Green
    Write-Host ' [2] Kiem tra trang thai cac dich vu' -ForegroundColor White
    Write-Host ' [3] Mo web nan nhan qua AI-WAF :8080' -ForegroundColor White
    Write-Host ' [4] Mo dashboard AI-WAF :4200' -ForegroundColor White
    Write-Host ' [5] Mo web tan cong / Attack Lab :4200/attack-lab.html' -ForegroundColor Yellow
    Write-Host ' [6] Ngung demo va dong terminal demo' -ForegroundColor Red
    Write-Host ''
}

$exitMenu = $false
while (-not $exitMenu) {
    Show-Menu
    $selection = Read-Host 'Choose an option'

    try {
        switch ($selection) {
            '1' { Start-DevMode }
            '2' { Show-SystemHealth }
            '3' {
                if (-not (Test-DemoPort -Port 8080)) {
                    throw 'AI-WAF is not running on port 8080. Choose 1 first.'
                }
                Start-Process 'http://127.0.0.1:8080'
            }
            '4' {
                if (-not (Test-DemoPort -Port 4200)) {
                    throw 'Dashboard is not running on port 4200. Choose 1 first.'
                }
                Start-Process 'http://localhost:4200'
            }
            '5' {
                if (-not (Test-DemoPort -Port 4200)) {
                    throw 'Dashboard and Attack Lab are not running on port 4200. Choose 1 first.'
                }
                Start-Process 'http://localhost:4200/attack-lab.html'
            }
            '6' {
                Write-Section 'Stopping AI-WAF + Juice Shop demo'
                Stop-DemoTerminals
                $container = docker container ls --all `
                    --filter 'name=^/ai-waf-juice-shop$' `
                    --format '{{.State}}'
                if ($LASTEXITCODE -ne 0) { throw 'Could not query Docker for the Juice Shop container.' }
                if ($container -eq 'running') {
                    docker stop ai-waf-juice-shop | Out-Null
                    if ($LASTEXITCODE -ne 0) { throw 'Could not stop the Juice Shop container.' }
                    Write-Host 'Stopped only the AI-WAF Juice Shop container.' -ForegroundColor Green
                }
                $exitMenu = $true
            }
            default { Write-Host 'Hay chon mot muc tu 1 den 6.' -ForegroundColor Yellow }
        }
    }
    catch {
        Write-Host "Action failed: $($_.Exception.Message)" -ForegroundColor Red
    }

    if (-not $exitMenu) {
        Write-Host ''
        Read-Host 'Press Enter to return to the menu' | Out-Null
    }
}
