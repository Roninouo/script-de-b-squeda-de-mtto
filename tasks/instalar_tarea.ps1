# Instalador de Tarea Programada para Búsqueda de Ofertas
# Ejecutar como Administrador para registrar la tarea

param(
    [string]$Hora = "10:00",
    [string]$Usuario = $env:USERNAME,
    [switch]$Desinstalar = $false
)

$TaskName = "BusquedaOfertasMantenimiento"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectDir = Split-Path -Parent $ScriptDir
$ScriptPath = Join-Path $ScriptDir "busqueda_automatica.ps1"

Write-Host "=========================================="
Write-Host "Configuración de Tarea Programada"
Write-Host "=========================================="
Write-Host "Nombre de tarea: $TaskName"
Write-Host "Directorio del proyecto: $ProjectDir"
Write-Host "Script: $ScriptPath"
Write-Host ""

if ($Desinstalar) {
    Write-Host "Desinstalando tarea programada..."
    try {
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
        Write-Host "✓ Tarea '$TaskName' eliminada correctamente"
    } catch {
        Write-Host "✗ Error al eliminar tarea: $_"
    }
    exit 0
}

# Verificar que el script existe
if (-not (Test-Path $ScriptPath)) {
    Write-Host "ERROR: No se encontró el script en $ScriptPath"
    exit 1
}

# Crear la acción de la tarea
$Action = New-ScheduledTaskAction `
    -Execute "powershell.exe" `
    -Argument "-ExecutionPolicy Bypass -WindowStyle Hidden -File `"$ScriptPath`"" `
    -WorkingDirectory $ProjectDir

# Crear el trigger (diario a la hora especificada)
$TriggerTime = [DateTime]::Parse($Hora)
$Trigger = New-ScheduledTaskTrigger -Daily -At $TriggerTime

# Configuración de la tarea
$Settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 30) `
    -MultipleInstances IgnoreNew

# Principal (ejecutar como el usuario actual)
$Principal = New-ScheduledTaskPrincipal -UserId $Usuario -LogonType Interactive -RunLevel Limited

# Registrar la tarea
try {
    # Intentar desregistrar si ya existe
    $existingTask = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($existingTask) {
        Write-Host "Actualizando tarea existente..."
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
    }
    
    Register-ScheduledTask `
        -TaskName $TaskName `
        -Action $Action `
        -Trigger $Trigger `
        -Settings $Settings `
        -Principal $Principal `
        -Description "Busca ofertas de trabajo de mantenimiento diariamente y actualiza la base de datos."
    
    Write-Host ""
    Write-Host "=========================================="
    Write-Host "✓ Tarea programada creada exitosamente"
    Write-Host "=========================================="
    Write-Host ""
    Write-Host "Configuración:"
    Write-Host "  - Nombre: $TaskName"
    Write-Host "  - Hora de ejecución: $Hora"
    Write-Host "  - Usuario: $Usuario"
    Write-Host "  - Frecuencia: Diaria"
    Write-Host ""
    Write-Host "Para verificar: Get-ScheduledTask -TaskName '$TaskName'"
    Write-Host "Para ejecutar ahora: Start-ScheduledTask -TaskName '$TaskName'"
    Write-Host "Para desinstalar: .\instalar_tarea.ps1 -Desinstalar"
    Write-Host ""
    
} catch {
    Write-Host "ERROR al registrar tarea: $_"
    Write-Host ""
    Write-Host "Si el error es de permisos, ejecuta este script como Administrador"
    exit 1
}
