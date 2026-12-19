<h1><img src="./assets/icon.png" alt="grid-k2-vbios-mod icon" width="40" align="absmiddle" /> <code>grid-k2-vbios-mod</code> — NVIDIA GRID K2 vBIOS Unlock &amp; GTX 690 Benchmarks</h1>

**Safe Dual-EEPROM vBIOS Clock, Voltage &amp; Power Unlock (`745/2500 MHz` → `954/3004 MHz`) for the Dual-GK104 NVIDIA GRID K2, Benchmarked Against Stock GRID K2 &amp; GeForce GTX 690**

The **NVIDIA GRID K2** packs the exact same dual **28 nm GK104** silicon (`3,072` CUDA cores, `2× 256-bit` GDDR5, PLX PEX8747 PCIe 3.0 x16 bridge) as the flagship **GeForce GTX 690**, with **double the VRAM (`8 GB` vs. `4 GB`)** — but ships hard-locked in vBIOS to `745 MHz` core (`0..0 MHz` NVAPI delta), `2500 MHz` (`5000 MT/s`) memory, and `1050 mV` Vcore.

This repository documents the exact **67-byte per-EEPROM vBIOS modification** that unlocks both GRID K2 dies (`80.04.F5.00.01` &amp; `80.04.F5.00.02`) to **`954 MHz` core / `3004 MHz` (`6008 MT/s`) GDDR5 / `125 W` per die** within the card's `1× 8-pin` power envelope, along with safety-gated inspection/flashing scripts and **100% official third-party benchmarks** (`clpeak`, `Blender Cycles`, `Hashcat`, `LuxMark`).

---

## What Was Modified on the GPU

Every change was edited independently on each die's own backed-up stock ROM in **Kepler BIOS Tweaker v1.27** (`67 / 241,152` bytes modified per EEPROM; zero foreign GTX 690 BIOS flashing):

| Parameter | Stock GRID K2 (`80.04.F5.00.01/.02`) | Modded GRID K2 (This Repo) | GeForce GTX 690 (Reference) |
| :--- | :---: | :---: | :---: |
| **Silicon** | `2× GK104` (`3,072` cores) | `2× GK104` (`3,072` cores) | `2× GK104` (`3,072` cores) |
| **Core Clock (Base / Boost)** | `745 / 745 MHz` *(locked)* | **`954 / 954 MHz`** (`+28.1%`) | `915 / 1,019 MHz` |
| **GDDR5 Clock (Effective)** | `2500 MHz` (`5000 MT/s`) | **`3004 MHz` (`6008 MT/s`, `+20.2%`)** | `3004 MHz` (`6008 MT/s`) |
| **L2C / SYS Boost Max** | `784.0 / 836.5 MHz` | **`1006.0 / 1071.5 MHz`** | — |
| **VRAM Capacity / Bandwidth** | `8 GB` (`2× 4 GB`) · `320.0 GB/s` | **`8 GB` (`2× 4 GB`) · `384.5 GB/s`** | `4 GB` (`2× 2 GB`) · `384.5 GB/s` |
| **Theoretical FP32 (2× Dies)** | `4.58 TFLOPS` | **`5.86 TFLOPS`** | `5.62` (base) – `6.26` (boost) `TFLOPS` |
| **Vcore Ceiling (`P16, P16` &amp; Row 2)** | `1050.0 mV` *(global lock)* | **`1150.0 mV`** *(unlocks `CLK 02/03`)* | `~1175.0 mV` |
| **Active Bin Voltages (`CLK 02 / 03`)** | `950.0 / 987.5 mV` | **`1087.5 / 1125.0 mV`** | — |
| **Per-Die Power Limit (Rail 5 TDP)** | `117.5 W` (`125 W` max) | **`125.0 W` (`135 W` max)** | `~150 W` (`300 W` card TDP) |
| **Physical Power Connector** | `1× 8-pin` + PCIe (`225 W`) | `1× 8-pin` + PCIe (`~235 W` measured) | `2× 8-pin` + PCIe (`300 W`) |

### Two Critical Hardware Traps Solved
1. **Master/Slave Dual-ROM Asymmetry (`18,641` Bytes Different):** Die 0 (`80.04.F5.00.01`, Rail 3 `66/75 W`) and Die 1 (`80.04.F5.00.02`, Rail 3 `72.5/87 W`) carry distinct board/power tables. Never cross-flash Die 0 onto Die 1; `tools/k2_vbios_inspector.py` blocks mismatched versions automatically.
2. **The `P16, P16` Global Voltage Ceiling Lock:** Raising `CLK 02`/`CLK 03` above `1050 mV` without raising `Voltage Table` `P16, P16` (`0x7A60`), Row 2 (`0x7A82`), and `P00 Max` (`0x7AEC`) to `1150 mV` causes Kepler's arbiter to reject both upper bins and hard-clamp both dies to **`575 MHz`** (`SW Power Cap = 0x4`) even at `45 W / 30°C`.

> Full KBT v1.27 tab settings, forensic 67-byte hex diff map, and ROM SHA-256 fingerprints: **[`docs/VBIOS_MOD_RECIPE.md`](./docs/VBIOS_MOD_RECIPE.md)**

---

## Official Industry Benchmarks (Stock GRID K2 vs. Modded GRID K2 vs. GTX 690)

All numbers below are parsed directly from archived raw logs in [`benchmarks/logs/`](./benchmarks/logs/) and [`benchmarks/official_results.json`](./benchmarks/official_results.json).
**Testbed:** Intel Xeon E5-2698 v3 (16C/32T), MSI X99A SLI PLUS, 64 GB DDR4, Windows 10 22H2, NVIDIA Driver `369.49 WHQL` (CUDA `8.0` / OpenCL `1.2`), Quadro 2000 display-only adapter (excluded from all GPU runs), custom 120 mm fan at 100% PWM.

### 1. `clpeak 1.1.0` — Official OpenCL 1.2 Peak Compute &amp; Memory Bandwidth

| Metric (Combined `2× GK104`) | Stock GRID K2 (`745 / 2500 MHz`) | Modded GRID K2 (`954 / 3004 MHz`) | Gain | GTX 690 Reference (`915–1019 / 3004 MHz`) |
| :--- | :---: | :---: | :---: | :---: |
| **FP32 Compute (`float4`)** | `3,904.4 GFLOPS` (`1,951.5 + 1,952.9`) | **`4,919.6 GFLOPS`** (`2,459.5 + 2,460.0`) | **`+26.0%`** | `5,621 GFLOPS` spec base *(~`4.72 TFLOPS` @ 915 MHz OCL eff.)* |
| **Global VRAM Bandwidth (`float4`)** | `250.3 GB/s` (`125.1 + 125.1`) | **`304.7 GB/s`** (`152.4 + 152.3`) | **`+21.8%`** | `384.5 GB/s` spec *(identical `6008 MT/s` bus)* |
| **FP64 Compute (`double`)** | — | **`243.8 GFLOPS`** (`121.9 + 121.9`) | — | `1/24` FP32 Kepler GK104 ratio |
| **INT32 Compute (`int16`)** | — | **`972.7 GIOPS`** (`486.3 + 486.3`) | — | Identical GK104 integer pipeline |
| **PCIe Map Read / Unmap Write** | — | **`10.24 / 12.39 GB/s`** | — | PLX PEX8747 PCIe 3.0 x16 bridge |

### 2. `Hashcat 6.2.6` — Official Multi-GPU Cryptography Benchmark (OpenCL 1.2)

| Hash Mode (`hashcat -b`) | Stock GRID K2 (`745 / 2500 MHz`) | Modded GRID K2 (`954 / 3004 MHz`) | Gain | Dual-Die Scaling | Published GTX 690 Reference |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`-m 2500` WPA / WPA2 (legacy)** | `44.19 kH/s` | **`56.61 kH/s`** (`28.35 + 28.26`) | **`+28.1%`** | **`2.00×`** | `~54.3 kH/s` *(hashcat.net forum — **modded K2 +4.3%**)* |
| **`-m 22000` WPA-PBKDF2 (modern)** | — | **`56.56 kH/s`** (`28.25 + 28.31`) | — | **`2.00×`** | — |
| **`-m 0` MD5** | `3,275.9 MH/s` | **`4,197.0 MH/s`** (`4.20 GH/s`) | **`+28.1%`** | **`2.00×`** | `~3,400–3,500 MH/s` *(oclHashcat — **modded K2 +20%**)* |
| **`-m 1000` NTLM** | `3,010.6 MH/s` | **`3,847.2 MH/s`** (`3.85 GH/s`) | **`+27.8%`** | **`2.00×`** | `~4,800 MH/s` *(legacy oclHashcat-lite)* |
| **`-m 100` SHA1** | — | **`984.2 MH/s`** (`492.1 + 492.1`) | — | **`2.00×`** | `~1,050 MH/s` *(2× GTX 680 reference)* |
| **`-m 1400` SHA256** | — | **`448.2 MH/s`** (`224.1 + 224.1`) | — | **`2.00×`** | `~370 MH/s` *(2× GTX 680 oclHashcat)* |
| **`-m 1800` sha512crypt (`$6$`)** | — | **`28.15 kH/s`** (`14.07 + 14.09`) | — | — | — |

### 3. `Blender 2.93.18 LTS` Cycles `BMW27` — Official CUDA Path Tracing (`256×256` tiles)

| Configuration | Stock GRID K2 (`745 / 2500 MHz`) | Modded GRID K2 (`954 / 3004 MHz`) | Speedup vs. Stock | Notes &amp; Telemetry |
| :--- | :---: | :---: | :---: | :--- |
| **`1× GRID K2` Die (CUDA)** | `347.69 s` | **`275.86 s`** | **`+26.0%`** | Die 0 `954 MHz`, peak `92°C / 121.9 W` |
| **`2× GRID K2` Dies (Cold Start)** | `176.01 s` (`1.98×`) | **`139.67 s`** (**`1.98×`**) | **`+26.0%`** | **Zero thermal throttling** (`Die 0: 88°C / 125.4 W`, `Die 1: 67°C / 109.8 W`) |
| **`2× GRID K2` Dies (Pre-Heated)** | — | `166.32 s` (`1.66×`) | `+5.8%` | Back-to-back after `1×` run; Die 0 entered at `91°C` and hit `92°C` HW Slowdown |
| **Host CPU (16C/32T Xeon E5-2698 v3)** | `194.34 s` | `191.17 s` | — | Modded `2× K2` beats 16-core Xeon by **`1.37×`** |

> **VRAM Advantage Over GTX 690:** Every GTX 690 die is capped at `2 GB` VRAM (frequently hitting CUDA OOM in Blender 2.93+ multi-texture scenes); the modded GRID K2 delivers GTX 690-class throughput with **`4 GB` per die**.

<p align="center">
  <img src="./assets/bmw27_2x_k2_954mhz.png" alt="Blender 2.93.18 Cycles BMW27 rendered on modded 2x GRID K2 in 139.67s" width="520" />
</p>

### 4. `LuxMark v3.1` — Official 120 s Multi-GPU OpenCL 1.2 Path Tracing (`opencl.devices.select = 0101`)

| Scene (`slg4` / LuxMark v3.1, 120 s) | Modded `2× GRID K2` (`954 / 3004 MHz`) | Peak Temps (Die 0 / Die 1) | Peak Power (Die 0 / Die 1) |
| :--- | :---: | :---: | :---: |
| **`LuxBall HDR` (217.5K triangles)** | **`9,340 kSamples/s`** (`9.34M samples/s`, `1,750` samples) | `86°C / 75°C` | `125.4 W / 125.1 W` |
| **`Neumann TLM-102 Microphone` (1.77M triangles)** | **`5,070 kSamples/s`** (`5.07M samples/s`, `950` samples) | `89°C / 72°C` | `131.8 W / 122.5 W` |

> *Honesty Note:* On sustained `125 W` LuxMark load, downstream Die 0 transiently stepped down (`941 / 575 MHz`) at its `125 W` power limit while upstream Die 1 held `941–954 MHz`. Full thermal &amp; airflow analysis: **[`docs/HARDWARE_AND_THERMALS.md`](./docs/HARDWARE_AND_THERMALS.md)**.

---

## Repository Layout

```text
grid-k2-vbios-mod/
├── assets/
│   ├── icon.png                                  # MIT Haiku OS dual-chip PCIe card icon
│   └── bmw27_2x_k2_954mhz.png                    # Cycles BMW27 output (139.67 s @ 954 MHz)
├── docs/
│   ├── VBIOS_MOD_RECIPE.md                       # Complete KBT v1.27 settings + 67-byte hex diff + SHA-256 hashes
│   └── HARDWARE_AND_THERMALS.md                  # GRID K2 vs. GTX 690 specs, power budget & thermal telemetry
├── scripts/
│   ├── backup_vbios.ps1                          # Safety-gated dual-EEPROM backup wrapper for nvflash64
│   ├── flash_vbios.ps1                           # Gate 1 inspector + Gate 2 nvflash64 --list interactive flasher
│   └── nvapi_mem_oc.py                           # Optional software-only GDDR5 boost (+500 MHz via NVAPI)
├── tools/
│   └── k2_vbios_inspector.py                     # PCI 10DE:11BF, version match, 8-bit checksum & byte-diff auditor
└── benchmarks/
    ├── official_results.json                     # Machine-parsed summary across all 4 official suites
    └── logs/                                     # Raw archived clpeak, Hashcat, Blender, LuxMark & nvidia-smi CSV logs
```

---

## Quick Verification Usage (ROM Safety Inspector)

```powershell
# Audit your backed-up stock ROM vs. your Kepler BIOS Tweaker v1.27 modified copy before flashing
python tools/k2_vbios_inspector.py vbios/stock/k2_gpu0_stock.rom vbios/modded/k2_gpu0_954mhz.rom
python tools/k2_vbios_inspector.py vbios/stock/k2_gpu1_stock.rom vbios/modded/k2_gpu1_954mhz.rom
```

*Proprietary binaries (`nvflash64.exe`, `KeplerBiosTweaker.exe`) and raw NVIDIA `.rom` images are intentionally excluded from Git; obtain NVFlash and Kepler BIOS Tweaker v1.27 directly from TechPowerUp and follow [`docs/VBIOS_MOD_RECIPE.md`](./docs/VBIOS_MOD_RECIPE.md) on your own hardware backups.*

---

## License

MIT License — see [`LICENSE`](./LICENSE). Icon (`assets/icon.png`) from [Haiku OS Icons](https://github.com/darealshinji/haiku-icons) (MIT).
