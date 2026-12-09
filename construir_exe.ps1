$ErrorActionPreference = "Stop"

$root = $PSScriptRoot
Set-Location $root

$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "No se encontró el entorno virtual en $python"
}

Write-Host "[1/5] Preparando configuración y credenciales de origen..."
& $python "scripts\preparar_entorno.py"
if ($LASTEXITCODE -ne 0) {
    throw "Falló la preparación del entorno."
}

Write-Host "[2/5] Generando el paquete portátil cifrado..."
& $python "scripts\generar_paquete_portable.py"
if ($LASTEXITCODE -ne 0) {
    throw "Falló la generación del paquete portátil."
}

Write-Host "[3/5] Compilando con PyInstaller..."
& $python -m PyInstaller --noconfirm --clean "packaging\CBTF.spec"
if ($LASTEXITCODE -ne 0) {
    throw "Falló PyInstaller."
}

$exe = Join-Path $root "dist\CBTF_GestionAcademias.exe"
if (-not (Test-Path $exe)) {
    throw "No se generó el ejecutable esperado: $exe"
}

Write-Host "[4/5] Probando el ejecutable como una instalación nueva..."
$prueba = Join-Path $env:TEMP "CBTF_prueba_portable"
if (Test-Path $prueba) {
    Remove-Item -LiteralPath $prueba -Recurse -Force
}
New-Item -ItemType Directory -Path $prueba -Force | Out-Null

$envAnterior = $env:CBTF_DATA_DIR
try {
    $env:CBTF_DATA_DIR = $prueba
    $proceso = Start-Process -FilePath $exe -ArgumentList "--diagnostico" -Wait -PassThru
    $codigo = $proceso.ExitCode
    $informe = Join-Path $prueba "diagnostico.txt"

    if (Test-Path $informe) {
        Get-Content $informe
    }
    if ($codigo -ne 0) {
        throw "El diagnóstico de la instalación nueva encontró fallos."
    }

    foreach ($archivo in @("config.json", "google_credentials.json", "google_token.json")) {
        $ruta = Join-Path $prueba $archivo
        if (-not (Test-Path $ruta)) {
            throw "La instalación nueva no creó automáticamente $archivo."
        }
    }

    if (-not (Select-String -Path $informe -SimpleMatch "RESULTADO: TODO OK" -Quiet)) {
        throw "La instalación nueva no reportó TODO OK."
    }
    Write-Host "Instalación nueva: archivos creados automáticamente y diagnóstico OK."
}
finally {
    if ([string]::IsNullOrEmpty($envAnterior)) {
        Remove-Item Env:CBTF_DATA_DIR -ErrorAction SilentlyContinue
    }
    else {
        $env:CBTF_DATA_DIR = $envAnterior
    }
    Remove-Item -LiteralPath $prueba -Recurse -Force -ErrorAction SilentlyContinue
}

Write-Host "[5/5] Diagnóstico final y huella SHA-256..."
$procesoFinal = Start-Process -FilePath $exe -ArgumentList "--diagnostico" -Wait -PassThru
if ($procesoFinal.ExitCode -ne 0) {
    $diagnostico = Join-Path $env:LOCALAPPDATA "CBTF\diagnostico.txt"
    if (Test-Path $diagnostico) {
        Get-Content $diagnostico
    }
    throw "El diagnóstico final del ejecutable encontró fallos."
}

$hash = (Get-FileHash -Algorithm SHA256 $exe).Hash.ToLowerInvariant()
$archivoHash = Join-Path $root "dist\CBTF_GestionAcademias.sha256"
"$hash  CBTF_GestionAcademias.exe" | Set-Content -Encoding ASCII $archivoHash

$tamano = [math]::Round((Get-Item $exe).Length / 1MB, 1)
Write-Host ""
Write-Host "Listo: $exe ($tamano MB)"
Write-Host "SHA-256: $hash"
Write-Host "El .exe incluye la configuración cifrada y se prepara solo al abrirlo."
Write-Host "Diagnóstico: $(Join-Path $env:LOCALAPPDATA 'CBTF\diagnostico.txt')"
