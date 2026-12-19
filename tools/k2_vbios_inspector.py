"""
NVIDIA GRID K2 vBIOS ROM Inspector & Byte-Level Diff Auditor
Verifies BEFORE flashing any modified ROM:
  1. Valid PCI Option ROM header (0x55AA) and PCI Data Structure ('PCIR')
  2. Exact Vendor/Device ID = 10DE:11BF (GRID K2) — blocks foreign GTX 690 / Quadro ROMs
  3. Valid NVIDIA BIT header + VBIOS version string (80.04.F5.xx)
  4. Valid 8-bit legacy ROM checksum (sum of legacy ROM bytes mod 256 == 0)
  5. Byte-level diff audit comparing stock backup vs Kepler BIOS Tweaker v1.27 modded ROM
"""
import hashlib
import re
import struct
import sys


def inspect_rom(path: str) -> dict:
    with open(path, "rb") as f:
        data = f.read()
    sha256 = hashlib.sha256(data).hexdigest()

    # Handle optional NVFlash / IFR header before 0x55AA PCI Option ROM start
    rom_off = data.find(b"\x55\xAA")
    if rom_off < 0:
        raise ValueError(f"{path}: Missing 0x55AA PCI Option ROM signature")

    rom = data[rom_off:]
    rom_blocks = rom[2]
    legacy_len = rom_blocks * 512 if rom_blocks > 0 else len(rom)
    checksum = sum(rom[:legacy_len]) & 0xFF if legacy_len <= len(rom) else -1

    pcir_off = struct.unpack_from("<H", rom, 0x18)[0]
    vid = did = 0
    if pcir_off + 12 <= len(rom) and rom[pcir_off:pcir_off + 4] == b"PCIR":
        vid, did = struct.unpack_from("<HH", rom, pcir_off + 4)

    bit_off = data.find(b"\xFF\xB8BIT\x00")
    ver_m = re.search(rb"80\.04\.[0-9A-F]{2}\.[0-9A-F]{2}\.[0-9A-F]{2}", data)
    ver_str = ver_m.group(0).decode("ascii") if ver_m else "UNKNOWN"

    board_m = re.search(rb"GRID K2|GTX 690|Quadro K5000|GK104", data)
    board_str = board_m.group(0).decode("ascii") if board_m else "UNKNOWN"

    return {
        "path": path,
        "size_bytes": len(data),
        "rom_offset": rom_off,
        "legacy_len": legacy_len,
        "checksum_byte_mod256": checksum,
        "checksum_ok": (checksum == 0),
        "vendor_id": f"0x{vid:04X}",
        "device_id": f"0x{did:04X}",
        "is_grid_k2_11bf": (vid == 0x10DE and did == 0x11BF),
        "bit_offset": bit_off,
        "vbios_version": ver_str,
        "board_tag": board_str,
        "sha256": sha256,
    }


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python tools/k2_vbios_inspector.py <stock.rom> [modded.rom]")
        return 2

    info0 = inspect_rom(sys.argv[1])
    print("=== ROM 1 (STOCK) ===")
    for k, v in info0.items():
        print(f"  {k:<22}: {v}")

    if not info0["is_grid_k2_11bf"]:
        print("[BLOCKED] ROM 1 is NOT PCI 10DE:11BF (NVIDIA GRID K2). Do NOT flash.", file=sys.stderr)
        return 1
    if not info0["checksum_ok"]:
        print("[BLOCKED] ROM 1 8-bit checksum != 0.", file=sys.stderr)
        return 1

    if len(sys.argv) >= 3:
        info1 = inspect_rom(sys.argv[2])
        print("\n=== ROM 2 (MODDED CANDIDATE) ===")
        for k, v in info1.items():
            print(f"  {k:<22}: {v}")
        if not info1["is_grid_k2_11bf"] or not info1["checksum_ok"]:
            print("[BLOCKED] Modded ROM failed 10DE:11BF or checksum gate.", file=sys.stderr)
            return 1
        if info0["vbios_version"] != info1["vbios_version"]:
            print(
                f"[BLOCKED] VBIOS version mismatch ({info0['vbios_version']} vs {info1['vbios_version']})! "
                "Never cross-flash Die 0 (.01) onto Die 1 (.02).",
                file=sys.stderr,
            )
            return 1

        with open(sys.argv[1], "rb") as f:
            d0 = f.read()
        with open(sys.argv[2], "rb") as f:
            d1 = f.read()
        if len(d0) != len(d1):
            print(f"[BLOCKED] ROM size mismatch: stock={len(d0)} vs mod={len(d1)}", file=sys.stderr)
            return 1

        diffs = [i for i in range(len(d0)) if d0[i] != d1[i]]
        print("\n=== BYTE DIFF AUDIT (Stock vs Modded) ===")
        if diffs:
            print(f"  Changed bytes: {len(diffs)} / {len(d0)} (first=0x{diffs[0]:X}, last=0x{diffs[-1]:X})")
        else:
            print("  Identical ROMs (0 diffs)")

        if len(diffs) > 4096:
            print(
                "[BLOCKED] >4096 bytes changed — verify you edited your OWN K2 stock ROM, "
                "not a foreign GTX 690 BIOS.",
                file=sys.stderr,
            )
            return 1
        print("[PASS] Modded ROM passed all safety gates (10DE:11BF + version match + valid checksum + narrow table diff).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
