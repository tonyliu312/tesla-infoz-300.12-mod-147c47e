"""Verify the lane-smooth (ApViz + shader pack) 300.12 artifacts."""
import hashlib
import io
import struct
import sys
import zipfile
from pathlib import Path

from elftools.elf.elffile import ELFFile

ROOT = Path(r"D:\肥鱼\infoz-300.12-mod-20261230")
P = ROOT / "patched_300_12"
LIB = P / "libApVizGodot.so.1.0.0"
ZIP = P / "ap_visualization.zip"

ok = True
data = LIB.read_bytes()
elf = ELFFile(io.BytesIO(data))
print("lib size", len(data), "sha256", hashlib.sha256(data).hexdigest())
print("segments", elf.num_segments())


def chk(off, hx, label):
    global ok
    got = data[off:off + len(bytes.fromhex(hx))].hex()
    if got != hx:
        print("MISMATCH", label, hex(off), got, hx)
        ok = False


# legacy dd patches (mirror _build_ca.py)
for off, hx, label in [
    (1439984, "b80000803f660f6ec0c39090", "showBev"),
    (1353217, "b20190", "C1a"), (1353220, "83c801", "C1b"),
    (1670048, "e99e00000090", "C2"), (1473216, "c5f857c090", "laneHealth"),
    (1582881, "9090", "B1"), (2049900, "31c090", "B2"),
    (2049950, "909090909090", "B3"), (1968243, "9090", "B4"),
    (2246032, "9090", "B5"), (2245214, "b8010000009090", "B6"),
    (577496, "6666666666660040", "cam1"), (577600, "9a9999999999f53f", "cam2"),
    (577384, "333333333333fb3f", "cam3"), (1928631, "eb2d", "Y1"),
    (2251260, "909090909090", "truck"),
    (1478682, "9090", "gate1"), (1478749, "9090", "gate2"),
]:
    chk(off, hx, label)

# code page / new RX segment
ph = struct.Struct("<IIQQQQQQ")
segs = [ph.unpack_from(data, elf["e_phoff"] + i * ph.size) for i in range(elf.num_segments())]
rx = [s for s in segs if s[0] == 1 and s[1] == 5]
print("RX new segments:", [(hex(s[2]), hex(s[5])) for s in rx])
# route opcodes should be call/jmp into 0x280300..0x280300+0x1800
for va, label in [(0x14b2f0, "draw_frame"), (0x14b50f, "weights"), (0x14b8df, "side1"),
                  (0x14c29a, "side2"), (0x14c0d4, "ego"), (0x14c11c, "ego_right"),
                  (0x14ca5c, "map_side1"), (0x14cdaf, "map_side2"), (0x1896f0, "gold"),
                  (0x189792, "second")]:
    off = va - 0x1000
    b0 = data[off]
    if b0 not in (0xe8, 0xe9):
        print("ROUTE OPCODE?", label, hex(data[off]), hex(off)); ok = False
        continue
    rel = struct.unpack_from("<i", data, off + 1)[0]
    tgt = va + 5 + rel
    if not (0x280300 <= tgt < 0x280300 + 0x3000):
        print("ROUTE TARGET?", label, hex(tgt)); ok = False
print("routes checked")

# junction camera patches
for va, hx, label in [(0x141b10, "c3", "junction code start"),
                      (0x142992, "e9", "miss jump"),
                      (0x14193b, "e9", "timer jump")]:
    chk(va - 0x1000, hx, label)
chk(0x141b10 - 0x1000 + 1, "41c685621b000000", "junction active=0")

# zip
z = zipfile.ZipFile(io.BytesIO(ZIP.read_bytes()))
if z.testzip() is not None:
    print("ZIP TEST FAILED"); ok = False
want = {
    "shaders/spline_segment.shader": (0xF88C51EC, "slant"),
    "skins/m3_day_colors.tres": (0xE98222CE, "day"),
    "skins/m3_daydark_colors.tres": (0x85359340, "daydark"),
    "skins/m3_night_colors.tres": (0x85359340, "night"),
}
for name, (crc, label) in want.items():
    info = z.getinfo(name)
    if info.CRC != crc:
        print("ZIP CRC MISMATCH", name, hex(info.CRC), hex(crc)); ok = False
print("zip checked; entries", len(z.infolist()))
print("RESULT:", "OK" if ok else "FAILED")
sys.exit(0 if ok else 1)
