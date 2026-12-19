#Requires -Version 5.1
<#
.SYNOPSIS
    Safety-Gated Dual-EEPROM Flasher for NVIDIA GRID K2 (745/2500 MHz -> 954/3004 MHz)
.DESCRIPTION
    STRICT SAFETY GATES:
      1. Requires your own stock backups in .\vbios\stock\ and edited ROMs in .\vbios\modded\
      2. Runs tools\k2_vbios_inspector.py to verify PCI 10DE:11BF + exact version match + valid checksum + narrow diff
      3. Displays nvflash64 --list so you confirm Die 0 & Die 1 indices interactively
#>

$ErrorActionPreference = "Stop"

$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    Start-Process powershell.exe -Verb RunAs -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`""
    exit 0
}

$repoRoot  = Split-Path -Parent $PSScriptRoot
$nvflash   = Join-Path $repoRoot "bin\nvflash64.exe"
$inspector = Join-Path $repoRoot "tools\k2_vbios_inspector.py"

$s0 = Join-Path $repoRoot "vbios\stock\k2_gpu0_stock.rom"
$s1 = Join-Path $repoRoot "vbios\stock\k2_gpu1_stock.rom"
$m0 = Join-Path $repoRoot "vbios\modded\k2_gpu0_954mhz.rom"
$m1 = Join-Path $repoRoot "vbios\modded\k2_gpu1_954mhz.rom"

foreach ($f in @($nvflash, $s0, $s1, $m0, $m1)) {
    if (-not (Test-Path $f)) {
        Write-Host "[BLOCKED] Missing required file: $f" -ForegroundColor Red
        Write-Host "See docs\VBIOS_MOD_RECIPE.md before flashing." -ForegroundColor Yellow
        Pause
        exit 1
    }
}

Write-Host "=== GATE 1: ROM INTEGRITY, VERSION MATCH & DIFF AUDIT ===" -ForegroundColor Cyan
python $inspector $s0 $m0
if ($LASTEXITCODE -ne 0) { Write-Host "[ABORTED] Die 0 ROM failed safety gate." -ForegroundColor Red; Pause; exit 1 }
python $inspector $s1 $m1
if ($LASTEXITCODE -ne 0) { Write-Host "[ABORTED] Die 1 ROM failed safety gate." -ForegroundColor Red; Pause; exit 1 }

Write-Host "`n=== GATE 2: CONFIRM NVFLASH ADAPTER INDICES (10DE:11BF ONLY!) ===" -ForegroundColor Cyan
& $nvflash --list
$idx0 = Read-Host "Enter NVFlash index for GRID K2 Die 0 (matching 80.04.F5.00.01)"
$idx1 = Read-Host "Enter NVFlash index for GRID K2 Die 1 (matching 80.04.F5.00.02)"
$confirm = Read-Host "Type FLASH to write modded ROMs to indices $idx0 and $idx1 (anything else aborts)"
if ($confirm -ne "FLASH") {
    Write-Host "[CANCELLED] Zero changes written." -ForegroundColor Yellow
    Pause
    exit 0
}

Write-Host "[*] Flashing Die 0 (index=$idx0)..." -ForegroundColor Green
& $nvflash --index=$idx0 --protectoff
& $nvflash --index=$idx0 -6 "$m0"

Write-Host "[*] Flashing Die 1 (index=$idx1)..." -ForegroundColor Green
& $nvflash --index=$idx1 --protectoff
& $nvflash --index=$idx1 -6 "$m1"

Write-Host "`n[DONE] Reboot to activate new clocks, then verify via nvidia-smi." -ForegroundColor Green
Write-Host "Rollback: nvflash64 --index=$idx0 -6 `"$s0`" ; nvflash64 --index=$idx1 -6 `"$s1`"" -ForegroundColor DarkGray
Pause
