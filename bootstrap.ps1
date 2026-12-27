param([ValidateSet('install','update')][string]$Mode)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new()
$env:PYTHONUTF8='1'
$env:PYTHONNOUSERSITE='1'
Remove-Item Env:PYTHONHOME,Env:PYTHONPATH -ErrorAction SilentlyContinue
$python=Join-Path $PSScriptRoot '.runtime\python\python.exe'
$archive=Join-Path $PSScriptRoot '.setup-cache\python-3.13.18.tar.gz'
$expected='B2BEEB6595D743546592A04C476F80B0F840073C04F281993B07499F7C80FA9E'
$url='https://github.com/astral-sh/python-build-standalone/releases/download/20261211/cpython-3.13.18%2B20261211-x86_64-pc-windows-msvc-install_only.tar.gz'
try {
    if (-not [Environment]::Is64BitOperatingSystem -or $env:PROCESSOR_ARCHITECTURE -eq 'ARM64') { throw 'Поддерживается Windows x64.' }
    if (-not (Test-Path -LiteralPath $python)) {
        if ($Mode -eq 'update') { throw 'Портабельный Python не установлен. Сначала запустите _Install.bat.' }
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $archive) | Out-Null
        if ((-not (Test-Path -LiteralPath $archive)) -or (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ne $expected) {
            Write-Host 'Загрузка переносимого Python 3.13 (около 49 МБ) в папку сборки...'
            [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12
            $ProgressPreference='SilentlyContinue'
            Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $archive
        }
        if ((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ne $expected) { throw 'Контрольная сумма Python не совпадает. Удалите файл из .setup-cache и повторите.' }
        $runtime=Join-Path $PSScriptRoot '.runtime'
        New-Item -ItemType Directory -Force -Path $runtime | Out-Null
        & tar.exe -xzf $archive -C $runtime
        if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $python)) { throw 'Не удалось распаковать Python. Проверьте tar.exe и свободное место.' }
    }
    $gpu=Get-Command nvidia-smi.exe -ErrorAction SilentlyContinue
    if ($gpu) { & $gpu.Source --query-gpu=name,driver_version,compute_cap,memory.total --format=csv }
    else { Write-Host 'ВНИМАНИЕ: не найден драйвер NVIDIA. Для работы модели нужен совместимый GPU Blackwell и драйвер.' }
    & $python "$PSScriptRoot\basalt_manager.py" $Mode
    if ($LASTEXITCODE -ne 0) { throw 'Установка или обновление завершилось с ошибкой.' }
} catch { Write-Host "ОШИБКА: $_" -ForegroundColor Red; exit 1 }
