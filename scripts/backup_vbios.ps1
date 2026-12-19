#Requires -Version 5.1
<#
.SYNOPSIS
    Safety-Gated Dual-EEPROM Stock vBIOS Backup for NVIDIA GRID K2 (PCI 10DE:11BF)
.DESCRIPTION
    Place official nvflash64.exe (from TechPowerUp) inside .\bin\nvflash64.exe.
    Lists adapter indices first so you confirm GPU 0 & GPU 1 are GRID K2 (10DE:11BF)
    and never touch your display adapter, then dumps both stock ROMs with SHA256 hashes.
#>

$ErrorActionPreference = "Stop"

$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    Start-Process powershell.exe -Verb RunAs -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`""
    exit 0
}

$repoRoot  = Split-Path -Parent $PSScriptRoot
$nvflash   = Join-Path $repoRoot "bin\nvflash64.exe"
$backupDir = Join-Path $repoRoot "vbios\stock"
New-Item -ItemType Directory -Force -Path $backupDir | Out-Null

if (-not (Test-Path $nvflash)) {
    Write-Host "[ERROR] nvflash64.exe not found at: $nvflash" -ForegroundColor Red
    Write-Host "Download official NVIDIA NVFlash from TechPowerUp and extract nvflash64.exe into .\bin\" -ForegroundColor Yellow
    Pause
    exit 1
}

Write-Host "=== ADAPTER LIST (CONFIRM GRID K2 10DE:11BF INDICES ONLY) ===" -ForegroundColor Cyan
& $nvflash --list

$idx0 = Read-Host "Enter NVFlash index for GRID K2 Die 0 (Bus 04 / 80.04.F5.00.01)"
$idx1 = Read-Host "Enter NVFlash index for GRID K2 Die 1 (Bus 05 / 80.04.F5.00.02)"

$rom0 = Join-Path $backupDir "k2_gpu0_stock.rom"
$rom1 = Join-Path $backupDir "k2_gpu1_stock.rom"

Write-Host "[*] Backing up Die 0 (index=$idx0) -> $rom0 ..." -ForegroundColor Green
& $nvflash --index=$idx0 --save "$rom0"
Write-Host "[*] Backing up Die 1 (index=$idx1) -> $rom1 ..." -ForegroundColor Green
& $nvflash --index=$idx1 --save "$rom1"

Write-Host "`n=== BACKUP VERIFICATION ===" -ForegroundColor Cyan
Get-Item $rom0, $rom1 | ForEach-Object {
    $h = (Get-FileHash -Algorithm SHA256 $_.FullName).Hash
    Write-Host ("  {0} | {1} bytes | SHA256: {2}" -f $_.Name, $_.Length, $h)
}
Write-Host "[IMPORTANT] Store read-only copies of BOTH stock ROMs offline before editing!" -ForegroundColor Yellow
Pause
