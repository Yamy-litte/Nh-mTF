$ErrorActionPreference = 'Stop'

$script:ProjectRoot = (Resolve-Path -LiteralPath $PSScriptRoot).Path
$script:PowerShellExe = (Get-Process -Id $PID).Path
$script:DemoPorts = @(8000, 8080, 3000, 4200, 8081)
$script:PythonServices = @{
    8000 = 'src.ml_service.app'
    8080 = 'src.waf_proxy.app'
}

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

    Start-Process -FilePath $script:PowerShellExe `
        -ArgumentList $arguments `
        -WorkingDirectory $script:ProjectRoot
}

function Test-DemoPort {
    param([Parameter(Mandatory = $true)][int]$Port)

    $listeners = @(Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue)
    return ($listeners.Count -gt 0)
}

function Get-DemoPortProcessIds {
    param([Parameter(Mandatory = $true)][int]$Port)

    $listeners = @(Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue)
    return @($listeners | Select-Object -ExpandProperty OwningProcess -Unique)
}

function Test-IsDemoProcess {
    param(
        [Parameter(Mandatory = $true)][int]$Port,
        [Parameter(Mandatory = $true)][string]$CommandLine
    )

    if ($Port -eq 3000) {
        return ($CommandLine -match '(?i)node-api[\\/]+server\.mjs')
    }

    if ($script:PythonServices.ContainsKey($Port)) {
        $module = [regex]::Escape($script:PythonServices[$Port])
        $portArgument = "(?i)--port\s+$Port(?:\s|$)"
        return (
            $CommandLine -match '(?i)uvicorn' -and
            $CommandLine -match $module -and
            $CommandLine -match $portArgument
        )
    }

    return $false
}

function Stop-DemoServices {
    param([Parameter(Mandatory = $true)][int[]]$Ports)

    foreach ($port in $Ports) {
        $processIds = @(Get-DemoPortProcessIds -Port $port)
        if ($processIds.Count -eq 0) {
            Write-Host "Port $port is already stopped." -ForegroundColor DarkGray
            continue
        }

        foreach ($processId in $processIds) {
            $process = Get-CimInstance -ClassName Win32_Process `
                -Filter "ProcessId = $processId" -ErrorAction SilentlyContinue
            $commandLine = [string]$process.CommandLine

            if (-not (Test-IsDemoProcess -Port $port -CommandLine $commandLine)) {
                Write-Host "Leaving PID $processId on port $port untouched (not a recognized demo service)." -ForegroundColor Yellow
                continue
            }

            Stop-Process -Id $processId -Force -ErrorAction Stop
            Write-Host "Stopped demo process PID $processId on port $port." -ForegroundColor Green
        }
    }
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

function Start-ProductionPreview {
    Write-Section 'Starting AI-WAF + OWASP Juice Shop Preview'
    Start-JuiceShop
    $storefront = (Join-Path $script:ProjectRoot 'storefront').Replace("'", "''")
    $buildAndRun = "Set-Location -LiteralPath '$storefront'; npm run build; if (`$LASTEXITCODE -ne 0) { throw 'Angular production build failed; Node server was not started.' }; Set-Location -LiteralPath '$($script:ProjectRoot.Replace("'", "''"))'; node node-api/server.mjs"

    Start-DemoTerminal -Title 'Preview - Angular Build + Node :3000' -Command $buildAndRun
    Start-DemoTerminal -Title 'Preview - ML Service :8000' `
        -Command 'python -m uvicorn src.ml_service.app:app --host 127.0.0.1 --port 8000'
    Start-DemoTerminal -Title 'Preview - WAF Proxy :8080' `
        -Command 'python -m uvicorn src.waf_proxy.app:app --host 127.0.0.1 --port 8080'
    Write-Host 'Preview terminals have been opened. Juice Shop runs in Docker.' -ForegroundColor Green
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

function Stop-MlServiceForFallback {
    Write-Section 'Fallback Demo - stopping only the ML Service on :8000'
    Stop-DemoServices -Ports @(8000)
}

function Start-MlService {
    Write-Section 'Restarting ML Service :8000'
    if (Test-DemoPort -Port 8000) {
        Write-Host 'Port 8000 is already open; no duplicate ML Service was started.' -ForegroundColor Yellow
        return
    }

    Start-DemoTerminal -Title 'ML Service :8000 (Restarted)' `
        -Command 'python -m uvicorn src.ml_service.app:app --host 127.0.0.1 --port 8000'
    Write-Host 'ML Service terminal has been opened.' -ForegroundColor Green
}

function Start-DemoTests {
    Write-Section 'Running the 12 demo fixtures'
    Start-DemoTerminal -Title 'AI-WAF Demo Fixtures' `
        -Command 'python tests/run_demo_v1.py'
    Write-Host 'Test terminal has been opened.' -ForegroundColor Green
}

function Start-AuditLogViewer {
    Write-Section 'Opening the live WAF audit log'
    $auditLog = (Join-Path $script:ProjectRoot 'logs\waf_audit.jsonl').Replace("'", "''")
    $auditDirectory = Split-Path -Parent $auditLog
    if (-not (Test-Path -LiteralPath $auditDirectory)) {
        New-Item -ItemType Directory -Path $auditDirectory -Force | Out-Null
    }
    if (-not (Test-Path -LiteralPath $auditLog)) {
        New-Item -ItemType File -Path $auditLog | Out-Null
    }
    Start-DemoTerminal -Title 'AI-WAF Audit Log (live)' `
        -Command "Get-Content -LiteralPath '$auditLog' -Tail 15 -Wait"
    Write-Host 'Audit log terminal has been opened.' -ForegroundColor Green
}

function Open-Storefront {
    Write-Section 'Open AI-WAF Dashboard'
    Write-Host '[1] Angular Dev  - http://localhost:4200' -ForegroundColor White
    Write-Host '[2] Production   - http://127.0.0.1:3000' -ForegroundColor White
    $choice = Read-Host 'Select storefront (1 or 2)'

    switch ($choice) {
        '1' { Start-Process 'http://localhost:4200' }
        '2' { Start-Process 'http://127.0.0.1:3000' }
        default { Write-Host 'Invalid selection; browser was not opened.' -ForegroundColor Yellow }
    }
}

function Show-Menu {
    Clear-Host
    Write-Host '============================================================' -ForegroundColor DarkCyan
    Write-Host '       AI-WAF + OWASP JUICE SHOP DEMO CONTROL' -ForegroundColor Cyan
    Write-Host '============================================================' -ForegroundColor DarkCyan
    Write-Host ''
    Write-Host ' [1] Start full DEV mode (4 terminals + Juice Shop)' -ForegroundColor Green
    Write-Host ' [2] Start PRODUCTION PREVIEW (Angular build + 3 services + Juice Shop)' -ForegroundColor Green
    Write-Host ' [3] Check system health and service ports' -ForegroundColor White
    Write-Host ' [4] Simulate FALLBACK_RULE (stop ML Service :8000)' -ForegroundColor Yellow
    Write-Host ' [5] Restart ML Service :8000' -ForegroundColor White
    Write-Host ' [6] Run the 12 WAF decision fixtures' -ForegroundColor White
    Write-Host ' [7] Open live WAF Audit Log' -ForegroundColor White
    Write-Host ' [8] Open AI-WAF Dashboard in browser' -ForegroundColor White
    Write-Host '[9] Stop recognized demo services and Juice Shop' -ForegroundColor Red
    Write-Host ' [0] Exit' -ForegroundColor Gray
    Write-Host ''
}

$exitMenu = $false
while (-not $exitMenu) {
    Show-Menu
    $selection = Read-Host 'Choose an option'

    try {
        switch ($selection) {
            '1' { Start-DevMode }
            '2' { Start-ProductionPreview }
            '3' { Show-SystemHealth }
            '4' { Stop-MlServiceForFallback }
            '5' { Start-MlService }
            '6' { Start-DemoTests }
            '7' { Start-AuditLogViewer }
            '8' { Open-Storefront }
            '9' {
                Write-Section 'Stopping recognized AI-WAF + Juice Shop demo services'
                Stop-DemoServices -Ports $script:DemoPorts
                $container = docker container ls --all `
                    --filter 'name=^/ai-waf-juice-shop$' `
                    --format '{{.State}}'
                if ($LASTEXITCODE -ne 0) { throw 'Could not query Docker for the Juice Shop container.' }
                if ($container -eq 'running') {
                    docker stop ai-waf-juice-shop | Out-Null
                    if ($LASTEXITCODE -ne 0) { throw 'Could not stop the Juice Shop container.' }
                    Write-Host 'Stopped only the AI-WAF Juice Shop container.' -ForegroundColor Green
                }
            }
            '0' { $exitMenu = $true }
            default { Write-Host 'Please choose one of the listed options.' -ForegroundColor Yellow }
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
