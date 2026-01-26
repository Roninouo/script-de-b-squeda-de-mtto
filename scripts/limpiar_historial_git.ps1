# Script para limpiar datos sensibles del historial de Git
# IMPORTANTE: Ejecutar ANTES de subir a un repositorio público
# Este script reescribe el historial - todos los colaboradores deberán re-clonar

Write-Host "======================================" -ForegroundColor Cyan
Write-Host "Limpieza de datos sensibles de Git" -ForegroundColor Cyan
Write-Host "======================================" -ForegroundColor Cyan
Write-Host ""

# Verificar que estamos en el directorio correcto
if (-not (Test-Path ".git")) {
    Write-Host "Error: No se encontró repositorio Git en el directorio actual" -ForegroundColor Red
    exit 1
}

# Crear backup
Write-Host "[1/5] Creando backup del repositorio..." -ForegroundColor Yellow
$backupPath = "..\backup_repo_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
Copy-Item -Path "." -Destination $backupPath -Recurse -Force
Write-Host "      Backup creado en: $backupPath" -ForegroundColor Green

# Archivos a eliminar del historial
$filesToRemove = @(
    ".env",
    ".env.example",
    "data/ofertas.db",
    "data/exports/ofertas_mantenimiento.csv",
    "exports/ofertas_mantenimiento.csv"
)

Write-Host ""
Write-Host "[2/5] Eliminando archivos sensibles del historial..." -ForegroundColor Yellow

foreach ($file in $filesToRemove) {
    Write-Host "      Procesando: $file" -ForegroundColor Gray
    git filter-branch --force --index-filter "git rm --cached --ignore-unmatch '$file'" --prune-empty --tag-name-filter cat -- --all 2>$null
}

Write-Host ""
Write-Host "[3/5] Limpiando referencias antiguas..." -ForegroundColor Yellow
git for-each-ref --format="delete %(refname)" refs/original | git update-ref --stdin 2>$null
git reflog expire --expire=now --all
git gc --prune=now --aggressive

Write-Host ""
Write-Host "[4/5] Verificando que los archivos fueron eliminados..." -ForegroundColor Yellow
$remaining = git log --all --full-history -- ".env" 2>$null
if ($remaining) {
    Write-Host "      ADVERTENCIA: Aún hay referencias a .env en el historial" -ForegroundColor Red
} else {
    Write-Host "      OK: No se encontraron referencias a archivos sensibles" -ForegroundColor Green
}

Write-Host ""
Write-Host "[5/5] Estado final" -ForegroundColor Yellow
Write-Host "======================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "IMPORTANTE:" -ForegroundColor Red
Write-Host "1. El historial ha sido reescrito" -ForegroundColor White
Write-Host "2. Debes hacer 'git push --force' al remoto" -ForegroundColor White
Write-Host "3. Todos los colaboradores deben re-clonar el repositorio" -ForegroundColor White
Write-Host "4. Cambia TODAS las credenciales que estaban en .env" -ForegroundColor Yellow
Write-Host "   - Contraseña de aplicación de Gmail" -ForegroundColor Yellow
Write-Host "   - PIN de la API" -ForegroundColor Yellow
Write-Host ""
Write-Host "Para subir al repositorio remoto:" -ForegroundColor Cyan
Write-Host "  git push origin --force --all" -ForegroundColor White
Write-Host "  git push origin --force --tags" -ForegroundColor White
Write-Host ""
