# Hardware Architecture, Power Envelope & Thermal Analysis

## 1. GRID K2 vs. GeForce GTX 690 — Silicon & Board Comparison

Both cards mount **two full 28 nm GK104-425 Kepler dies** (`2× 8 SMX = 3,072 CUDA cores`, `2× 256-bit GDDR5`) bridged via an onboard **PLX PEX8747 PCIe 3.0 x16 switch**:

| Specification | Stock NVIDIA GRID K2 | Modded NVIDIA GRID K2 (This Mod) | NVIDIA GeForce GTX 690 (Reference) |
| :--- | :---: | :---: | :---: |
| Silicon | `2× GK104` (`sm_30`, 3,072 cores) | `2× GK104` (`sm_30`, 3,072 cores) | `2× GK104` (`sm_30`, 3,072 cores) |
| Core Base / Boost Clock | `745 / 745 MHz` *(locked)* | **`954 / 954 MHz`** *(fixed P0 bin)* | `915 / 1,019 MHz` *(GPU Boost 1.0)* |
| GDDR5 Clock / Effective Rate | `2500 MHz` (`5000 MT/s`) | **`3004 MHz` (`6008 MT/s`)** | `3004 MHz` (`6008 MT/s`) |
| VRAM Capacity | **`8 GB` (`2× 4 GB`)** | **`8 GB` (`2× 4 GB`)** | `4 GB` (`2× 2 GB`) |
| Theoretical Peak FP32 (2× Dies) | `4.58 TFLOPS` | **`5.86 TFLOPS`** | `5.62 TFLOPS` (base) / `6.26 TFLOPS` (boost) |
| Theoretical VRAM Bandwidth (2×) | `320.0 GB/s` | **`384.5 GB/s`** | `384.5 GB/s` |
| Power Delivery | `1× 8-pin` + PCIe (`225 W` rated) | `1× 8-pin` + PCIe (`250 W` cap) | `2× 8-pin` + PCIe (`300 W` TDP) |
| Per-Die TDP Limit | `117.5 W` (`125 W` max) | **`125.0 W`** (`135 W` max) | `~150 W` per die |
| Cooling Design | Passive server shroud (front-to-back) | Custom 120 mm fan @ 100% PWM | Center-mounted vapor-chamber axial fan |
| Display Outputs | None (headless datacenter card) | None (paired with Quadro 2000 display GPU) | `3× DVI + 1× Mini-DP` |

**Why the Modded GRID K2 Is Unique:**
- At **`954 MHz` sustained core** and **`6008 MT/s` GDDR5**, the modded GRID K2 sits right inside the GTX 690's real-world sustained boost window (`915–1019 MHz`), matches the GTX 690's **`384.5 GB/s`** aggregate memory bus speed, and carries **double the VRAM per die (`4 GB` vs. `2 GB`)** — while staying within `~230–240 W` total draw.

---

## 2. Testbed Configuration

- **CPU**: Intel Xeon E5-2698 v3 (16C / 32T, Haswell-EP)
- **Motherboard**: MSI X99A SLI PLUS (PCIe 3.0 x16 slots)
- **Memory**: 64 GB DDR4
- **Display Adapter**: NVIDIA Quadro 2000 (`06:00.0`, Fermi `GF106`, dual-monitor output, excluded from all GPU benchmarks)
- **Target Compute GPU**: NVIDIA GRID K2 (`04:00.0` Die 0 & `05:00.0` Die 1, PCI `10DE:11BF`)
- **OS & Driver**: Windows 10 22H2 · NVIDIA Enterprise Driver `369.49 WHQL` (CUDA `8.0`, OpenCL `1.2`)
- **Cooling**: Custom 120 mm fan mounted to the passive server heatsink at 100% duty cycle

---

## 3. Empirical Thermal, Power & Driver Findings

1. **Cold-Start Dual-Die Sustained Boost (`telemetry_cold_2x_blender_954mhz.csv`)**:
   - Starting cleanly from `P8` idle (`324 MHz`), both dies ran Blender Cycles `BMW27` in **`139.67 s`** (**`1.98×`** scaling vs. `275.86 s` single-die) with **zero `0x8` hardware thermal throttling**:
     - **Die 0 (`04:00.0`)**: `53°C → 88°C`, `125.35 W` peak (brief 1-bin `941 MHz` power-limit step at `125 W` TDP).
     - **Die 1 (`05:00.0`)**: `37°C → 67°C`, `109.82 W` peak, **100% locked at `954 MHz` (`0x0` throttle)**.
2. **Die 0 vs. Die 1 Thermal Delta (`21–23°C`) Under Back-to-Back Load (`telemetry_sustained_954mhz.csv`)**:
   - Because the GRID K2 uses a linear passive server heatsink built for high-static-pressure 2U rack blowers, an open-case 120 mm fan cools the upstream die (**Die 1**, peak `70°C` / `116.2 W`) far better than the downstream die (**Die 0**).
   - When `2× K2` BMW27 started back-to-back right after `1× K2` BMW27 (with Die 0 already pre-heated at `91°C`), Die 0 hit NVIDIA's `92°C` HW Thermal Slowdown (`0x8` → `476 MHz`), stretching the pre-heated `2×` render from `139.67 s` to `166.32 s`.
   - Under heavy OpenCL path tracing (`LuxMark v3.1`, 120 s sustained), Die 0 reached `86–89°C` / `125.4–131.8 W` and briefly touched its `125 W` power limit (`575/941 MHz` steps), while Die 1 stayed `72–75°C` / `122.5–125.1 W` at `941–954 MHz`.
3. **Driver `369.49` Rapid OpenCL → CUDA Context-Switch Quirk**:
   - Launching a dual-GPU CUDA workload `<1 s` after an OpenCL app exits (before both dies drop back to `P8` idle) can latch Kepler's `SW Power Cap` (`0x4`, `575 MHz`) for the duration of that CUDA context (~`72 W/die`, stretching `2×` BMW27 to `217.62 s`). Allowing a `~5–10 s` `P8` idle drop between OpenCL and CUDA launches eliminates the issue completely.
4. **Mitigation for Permanent Installs**:
   - Repaste Die 0 (`04:00.0`), shroud/duct airflow across both fin stacks (or use a quiet high-static-pressure blower), and optionally test undervolting `CLK 03` (`954 MHz`) from `1125.0 mV` → `1087.5 mV` if silicon allows.
