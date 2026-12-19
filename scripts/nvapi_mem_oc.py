"""
Software-Only GDDR5 Memory Clock Boost for Stock NVIDIA GRID K2 via NVAPI Pstates20.
On stock GRID K2 vBIOS (80.04.F5.00.01/.02), core clock offset is hardware-locked to 0..0 kHz,
while GDDR5 memory clock (domain 4) accepts up to +500 MHz (2500 -> 3000 MHz / 6000 MT/s) without flashing.
"""
import argparse
import ctypes as c
import struct


def set_k2_mem_offset(offset_mhz: int) -> None:
    nv = c.CDLL("nvapi64.dll")
    qi = nv.nvapi_QueryInterface
    qi.argtypes = [c.c_uint32]
    qi.restype = c.c_void_p

    init = c.CFUNCTYPE(c.c_int)(qi(0x0150E828))
    enumg = c.CFUNCTYPE(c.c_int, c.c_void_p, c.POINTER(c.c_uint32))(qi(0xE5AC921F))
    getbus = c.CFUNCTYPE(c.c_int, c.c_void_p, c.POINTER(c.c_uint32))(qi(0x1BE0B8E5))
    getpci = c.CFUNCTYPE(
        c.c_int, c.c_void_p,
        c.POINTER(c.c_uint32), c.POINTER(c.c_uint32), c.POINTER(c.c_uint32), c.POINTER(c.c_uint32),
    )(qi(0x2DDFB66E))
    setps20 = c.CFUNCTYPE(c.c_int, c.c_void_p, c.c_void_p)(qi(0x0F4DAE6B))
    getps20 = c.CFUNCTYPE(c.c_int, c.c_void_p, c.c_void_p)(qi(0x6FF81213))

    assert init() == 0, "NvAPI_Initialize failed"
    hs = (c.c_void_p * 64)()
    cnt = c.c_uint32()
    assert enumg(hs, c.byref(cnt)) == 0

    delta_khz = int(offset_mhz) * 1000
    for i in range(cnt.value):
        did = c.c_uint32()
        sub = c.c_uint32()
        rev = c.c_uint32()
        ext = c.c_uint32()
        bus = c.c_uint32()
        getpci(hs[i], c.byref(did), c.byref(sub), c.byref(rev), c.byref(ext))
        getbus(hs[i], c.byref(bus))
        if (did.value >> 16) != 0x11BF:
            continue

        # NV_GPU_PERF_PSTATES20_INFO_V1 (7316 B): header(20B) + 16 * pstate(456B)
        buf = bytearray(7316)
        struct.pack_into("<IIIII", buf, 0, 7316 | (1 << 16), 0, 1, 1, 0)
        struct.pack_into("<II", buf, 20, 0, 0)
        struct.pack_into("<IIIiii", buf, 28, 4, 0, 0, delta_khz, 0, 0)

        cbuf = c.create_string_buffer(bytes(buf), 7316)
        rc = setps20(hs[i], cbuf)

        rbuf = c.create_string_buffer(7316)
        c.cast(rbuf, c.POINTER(c.c_uint32))[0] = 7316 | (1 << 16)
        getps20(hs[i], rbuf)
        _, _, _, dcur, _, _ = struct.unpack_from("<IIIiii", rbuf.raw, 20 + 8 + 44)
        base_khz = struct.unpack_from("<I", rbuf.raw, 20 + 8 + 44 + 24)[0]
        print(
            f"GRID K2 bus=0x{bus.value:02X}: SetPstates20(mem {offset_mhz:+d} MHz) rc={rc} | "
            f"P0 Mem={base_khz/1000:.0f} + {dcur/1000:+.0f} = {(base_khz+dcur)/1000:.0f} MHz "
            f"({(base_khz+dcur)/500:.0f} MT/s)"
        )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--offset-mhz", type=int, default=500, help="Memory offset in MHz (+500 = 3000 MHz / 6000 MT/s)")
    set_k2_mem_offset(ap.parse_args().offset_mhz)
