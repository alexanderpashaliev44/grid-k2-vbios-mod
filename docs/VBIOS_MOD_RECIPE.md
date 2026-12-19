# NVIDIA GRID K2 vBIOS Modification Recipe (`745/2500 MHz` → `954/3004 MHz`)

> **Hard Safety Warning:** **NEVER** flash a GeForce GTX 690 `.rom` onto an NVIDIA GRID K2.
> A GTX 690 uses a `2× 8-pin` (`300 W`) VRM, `2× 2 GB` GDDR5 straps, and physical display outputs, whereas the GRID K2 uses a `1× 8-pin` (`225 W`) board, `2× 4 GB` GDDR5 straps, and headless PCI `10DE:11BF` EEPROMs.
> **Always** back up your own card's stock ROMs and edit each die's ROM independently.

---

## 1. Critical Architectural Findings

### A. Master / Slave Dual-ROM Asymmetry (`18,641` Bytes Different)
On a dual-GK104 GRID K2 (`P2055 SKU 0550`), the two SPI EEPROMs are **not** interchangeable:
- **Die 0 (`04:00.0`, Master):** VBIOS `80.04.F5.00.01`, `241,152` bytes, Stock Rail 3 = `66 W Def / 75 W Max`
- **Die 1 (`05:00.0`, Slave):** VBIOS `80.04.F5.00.02`, `241,152` bytes, Stock Rail 3 = `72.5 W Def / 87 W Max`
- Binary diff between stock Die 0 and stock Die 1: **`18,641` bytes**. Never cross-flash Die 0 onto Die 1.

### B. The `P16, P16` Global Voltage Ceiling Lock (Key Discovery)
In **Kepler BIOS Tweaker v1.27**, `Voltage Table` Row 1 (`P16, P16`, offset `0x7A60`) and Row 2 (`0x7A82`) act as the **global Vcore ceiling** (`1050.0 mV` stock):
- If you raise `CLK 02` (`1087.5 mV`) and `CLK 03` (`1125.0 mV`) above `1050.0 mV` **without** also raising `P16, P16`, Row 2, and `P00 Max` to `1150.0 mV`, Kepler's voltage arbiter rejects both upper bins and **hard-clamps both dies to `CLK 01 = 575 MHz`** with `clocks_throttle_reasons = 0x4 (SW Power Cap)` / NVAPI `PerfDecreaseInfo = 0x2` even at `45 W` and `30°C`.
- Raising `P16, P16`, Row 2, `P00 Max`, and the two limit rails (`0x8328`, `0x834A`) to `1150.0 mV` immediately unlocks full **`954 MHz / 3004 MHz`** with `clocks_throttle_reasons = 0x0`.

---

## 2. Kepler BIOS Tweaker v1.27 Tab-by-Tab Settings (Apply to Both ROMs Independently)

### `Common` Tab
| Field | Stock (`80.04.F5.00.01/.02`) | Modded (`954 MHz`) |
| :--- | :---: | :---: |
| TDP Base Clock (`Entry #2`) | `745.0 MHz` | **`954.0 MHz`** |
| 3D Base Clock (`Entry #0`) | `745.0 MHz` | **`954.0 MHz`** |
| Boost Clock (`Entry #1`) | `745.0 MHz` | **`954.0 MHz`** |
| Memory Clock | `2500 MHz` (`5000 MT/s`) | **`3004 MHz` (`6008 MT/s`)** |

### `Boost Table` Tab
| Field | Stock | Modded |
| :--- | :---: | :---: |
| Max Table Clock | `745.0 MHz` | **`954.0 MHz`** |
| Bin `00` / `01` | `324.0` / `575.0 MHz` | `324.0` / `575.0 MHz` *(unchanged)* |
| Bin `02` / `03` | `732.0` / `745.0 MHz` | **`941.0` / `954.0 MHz`** |

### `Boost States` & `Clock States` Tabs
| Field (`P00 - Profile`) | Stock | Modded |
| :--- | :---: | :---: |
| GPC Max | `745.0 MHz` | **`954.0 MHz`** |
| XBAR Max | `745.0 MHz` | **`954.0 MHz`** |
| L2C Max | `784.0 MHz` | **`1006.0 MHz`** |
| SYS Max | `836.5 MHz` | **`1071.5 MHz`** |
| `Clock States` `P00 DDR` | `2500 MHz` | **`3004 MHz`** |

### `Voltage Table` Tab
| Row | Stock | Modded |
| :--- | :---: | :---: |
| `P16, P16` (Global Ceiling 1) | `1050.0 - 1050.0 mV` | **`1150.0 - 1150.0 mV`** |
| Row 2 (Global Ceiling 2) | `1050.0 - 1050.0 mV` | **`1150.0 - 1150.0 mV`** |
| `P00` | `900.0 - 900.0 mV` | **`900.0 - 1150.0 mV`** |
| `P08` / `CLK 01` | `900.0 - 900.0 mV` | `900.0 - 900.0 mV` *(unchanged)* |
| `CLK 02` (`941 MHz`) | `950.0 - 950.0 mV` | **`1087.5 - 1087.5 mV`** |
| `CLK 03` (`954 MHz`) | `987.5 - 987.5 mV` | **`1125.0 - 1125.0 mV`** |
| Voltage Limit Rail A | `837.5 - 1000.0 mV` | **`837.5 - 1150.0 mV`** |
| Voltage Limit Rail B | `887.5 - 1025.0 mV` | **`887.5 - 1150.0 mV`** |

### `Power Table` Tab (Stays Inside `1× 8-Pin + PCIe = 225–250 W` Envelope)
| Rail | Stock Def / Max | Modded Def / Max |
| :--- | :---: | :---: |
| Rail 1 (Input Cap) | `140.0 W / 140.0 W` | `140.0 W / 140.0 W` *(unchanged)* |
| Rail 2 (PCIe Slot) | `60.0 W / 70.0 W` | `60.0 W / 70.0 W` *(unchanged)* |
| Rail 3 (Board Rail) | Die 0: `66.0 / 75.0 W` · Die 1: `72.5 / 87.0 W` | **`75.0 W / 85.0 W`** |
| Rail 4 (NVVDD) | `68.75 W / 81.0 W` | **`85.0 W / 95.0 W`** |
| Rail 5 (Per-Die TDP) | `117.5 W / 125.0 W` | **`125.0 W / 135.0 W`** |

---

## 3. Forensic 67-Byte ROM Diff Map (Verified on Live EEPROMs)

Both modified ROMs change **exactly 67 out of 241,152 bytes** (`0x72DB..0xF9FF`):

| ROM Offset | Bytes | Stock (Little-Endian) | Modded (Little-Endian) | Decoded Field |
| :--- | :-: | :--- | :--- | :--- |
| `0x72DB..0x72DC` | 2 | `C4 49` (`2500 MHz`) | `BC 4B` (`3004 MHz`) | `P00` GDDR5 Memory Clock (`+504 MHz` = `6008 MT/s`) |
| `0x73A5..0x73A6` | 2 | `D2 05` (`745.0 MHz`) | `74 07` (`954.0 MHz`) | `P00` Boost State `GPC Max` (`val / 2`) |
| `0x73AB..0x73AC` | 2 | `D2 05` (`745.0 MHz`) | `74 07` (`954.0 MHz`) | `P00` Boost State `XBAR Max` (`val / 2`) |
| `0x73B1..0x73B2` | 2 | `20 06` (`784.0 MHz`) | `DC 07` (`1006.0 MHz`) | `P00` Boost State `L2C Max` (`val / 2`) |
| `0x73B7..0x73B8` | 2 | `89 06` (`836.5 MHz`) | `5F 08` (`1071.5 MHz`) | `P00` Boost State `SYS Max` (`val / 2`) |
| `0x741A..0x7420` | 4 | `4F 05 ... D2 05` | `5A 07 ... 74 07` | Boost Table Bins `02` (`941.0 MHz`) & `03` (`954.0 MHz`) |
| `0x7535..0x7544` | 6 | `D2 05` (×3) | `74 07` (×3) | Common Clocks: 3D Base, Boost, TDP Base (`954.0 MHz`) |
| `0x7A60..0x7A66` | 6 | `90 05 10` (×2, `1050.0 mV`) | `30 8C 11` (×2, `1150.0 mV`) | `P16, P16` Global Voltage Ceiling (min/max, µV) |
| `0x7A82..0x7A88` | 6 | `90 05 10` (×2, `1050.0 mV`) | `30 8C 11` (×2, `1150.0 mV`) | Voltage Table Row 2 Ceiling (min/max, µV) |
| `0x7AEC..0x7AEE` | 3 | `A0 BB 0D` (`900.0 mV`) | `30 8C 11` (`1150.0 mV`) | `P00` Max Voltage (µV) |
| `0x7B92..0x7B98` | 6 | `F0 7E 0E` (×2, `950.0 mV`) | `0C 98 10` (×2, `1087.5 mV`) | `CLK 02` Voltage (min/max, µV) |
| `0x7BB4..0x7BBA` | 6 | `6C 11 0F` (×2, `987.5 mV`) | `88 2A 11` (×2, `1125.0 mV`) | `CLK 03` Voltage (min/max, µV) |
| `0x8328..0x832A` | 3 | `40 42 0F` (`1000.0 mV`) | `30 8C 11` (`1150.0 mV`) | Voltage Limit Rail A Max (µV) |
| `0x834A..0x834C` | 3 | `E8 A3 0F` (`1025.0 mV`) | `30 8C 11` (`1150.0 mV`) | Voltage Limit Rail B Max (µV) |
| `0x8512..0x8517` | 4 | Die 0: `66/75 W` · Die 1: `72.5/87 W` | `F8 24 01 ... 08 4C` (`75/85 W`) | Power Table Rail 3 Def/Max (mW) |
| `0x8535..0x853A` | 4 | `8E 0C 01 ... 68 3C` (`68.75/81 W`) | `08 4C 01 ... 18 73` (`85/95 W`) | Power Table Rail 4 NVVDD Def/Max (mW) |
| `0x8558..0x855E` | 5 | `FC CA 01 ... 48 E8 01` (`117.5/125 W`) | `48 E8 01 ... 58 0F 02` (`125/135 W`) | Power Table Rail 5 Per-Die TDP Def/Max (mW) |
| `0xF9FF` | 1 | Die 0: `B8` · Die 1: `29` | Die 0: `2C` · Die 1: `2A` | 8-Bit Legacy Option ROM Checksum Byte |

---

## 4. Verified ROM SHA-256 Fingerprints (Reference Board `P2055 SKU 0550`)

| ROM File | VBIOS Version | Size | Checksum | SHA-256 |
| :--- | :---: | :---: | :---: | :--- |
| `k2_gpu0_stock.rom` | `80.04.F5.00.01` | `241,152 B` | `0x00` | `4d5e72ddebc59e7316ead22f7916a9a4bda2657890ae72bc4e62bb801f504b4d` |
| `k2_gpu0_954mhz.rom` | `80.04.F5.00.01` | `241,152 B` | `0x00` | `681a79e64f113b1381809d7839a077b3e55b61369209049fb7427cbb6e3e219d` |
| `k2_gpu1_stock.rom` | `80.04.F5.00.02` | `241,152 B` | `0x00` | `70a4a6c4d1a6865840c375b6c203e2d6967ffd9bb0f4814c9c3ad1369e73fdb3` |
| `k2_gpu1_954mhz.rom` | `80.04.F5.00.02` | `241,152 B` | `0x00` | `5f89c937adc73ad7daeb58925dd1381645384157e8d9edd48f16306d5d8abacb` |

---

## 5. Step-by-Step Procedure

1. Download **NVIDIA NVFlash (`nvflash64.exe`)** and **Kepler BIOS Tweaker v1.27** from TechPowerUp; place `nvflash64.exe` into `.\bin\nvflash64.exe`.
2. Run `.\scripts\backup_vbios.ps1` as Administrator to dump `vbios\stock\k2_gpu0_stock.rom` and `k2_gpu1_stock.rom` (and archive offline copies).
3. Copy both stock ROMs into `vbios\modded\k2_gpu0_954mhz.rom` and `k2_gpu1_954mhz.rom`, apply the Section 2 settings independently in Kepler BIOS Tweaker v1.27, and verify green checksums on both files.
4. Run `.\scripts\flash_vbios.ps1` as Administrator (executes `tools\k2_vbios_inspector.py` safety gates before invoking `nvflash64 --protectoff` and `-6`).
5. Reboot cleanly and confirm via `nvidia-smi`:
   ```text
   0, GRID K2, 0000:04:00.0, 80.04.F5.00.01, ..., 954 MHz, ..., 3004 MHz, ..., 125.00 W
   1, GRID K2, 0000:05:00.0, 80.04.F5.00.02, ..., 954 MHz, ..., 3004 MHz, ..., 125.00 W
   ```
