# Script de búsqueda automática de ofertas de trabajo
# Este script se ejecuta diariamente vía Task Scheduler
# Autor: Buscador de Ofertas de Mantenimiento

param(
    [switch]$EnviarCorreo = $false,
    [string]$ConfigPath = "config/default_config.yaml"
)

$ErrorActionPreference = "Stop"

# Obtener directorio del proyecto
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectDir = Split-Path -Parent $ScriptDir

# Cambiar al directorio del proyecto
Set-Location $ProjectDir

# Configurar logging
$LogDir = Join-Path $ProjectDir "logs"
if (-not (Test-Path $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
}
$LogFile = Join-Path $LogDir "busqueda_$(Get-Date -Format 'yyyy-MM-dd_HH-mm').log"

function Write-Log {
    param([string]$Message)
    $Timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $LogMessage = "[$Timestamp] $Message"
    Write-Host $LogMessage
    Add-Content -Path $LogFile -Value $LogMessage
}

Write-Log "=========================================="
Write-Log "Iniciando búsqueda automática de ofertas"
Write-Log "Directorio del proyecto: $ProjectDir"
Write-Log "Archivo de configuración: $ConfigPath"
Write-Log "=========================================="

try {
    # Activar entorno virtual
    $VenvPath = Join-Path $ProjectDir ".venv\Scripts\Activate.ps1"
    if (Test-Path $VenvPath) {
        Write-Log "Activando entorno virtual..."
        . $VenvPath
    } else {
        Write-Log "ADVERTENCIA: No se encontró entorno virtual en $VenvPath"
    }

    # Verificar que Python está disponible
    $PythonVersion = python --version 2>&1
    Write-Log "Python: $PythonVersion"

    # Ejecutar búsqueda usando el CLI
    Write-Log "Ejecutando búsqueda de ofertas..."
    
    $CliArgs = @("buscar", "--config", $ConfigPath)
    if ($EnviarCorreo) {
        $CliArgs += "--enviar-correo"
    }
    
    $StartTime = Get-Date
    
    # Ejecutar el comando y capturar salida
    $Output = python -m src.cli @CliArgs 2>&1
    
    $EndTime = Get-Date
    $Duration = $EndTime - $StartTime
    
    # Registrar salida
    foreach ($line in $Output) {
        Write-Log $line
    }
    
    Write-Log "=========================================="
    Write-Log "Búsqueda completada en $($Duration.TotalSeconds.ToString('F1')) segundos"
    Write-Log "=========================================="
    
    # Verificar si hubo errores
    if ($LASTEXITCODE -ne 0) {
        Write-Log "ERROR: El script terminó con código de error $LASTEXITCODE"
        exit $LASTEXITCODE
    }

} catch {
    Write-Log "ERROR CRÍTICO: $_"
    Write-Log $_.ScriptStackTrace
    exit 1
}

Write-Log "Script finalizado exitosamente"
exit 0
