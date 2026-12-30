"""ELF toolkit for the 300.12 mod port.

Loads a stock binary from orig_300_12, maps virtual addresses to file
offsets, resolves symbols from .dynsym and annotates disassembly with
symbol / string references.
"""
from __future__ import annotations

import io
import struct
from pathlib import Path

from capstone import Cs, CS_ARCH_X86, CS_MODE_64
from elftools.elf.elffile import ELFFile

ROOT = Path(r"D:\肥鱼\infoz-300.12-mod-20261230")
ORIG = ROOT / "orig_300_12"
OUT = ROOT / "patched_300_12"
MD = Cs(CS_ARCH_X86, CS_MODE_64)
MD.detail = True


class Bin:
    def __init__(self, name: str, data: bytes | None = None):
        self.name = name
        self.raw = (ORIG / name).read_bytes() if data is None else bytes(data)
        self.data = bytearray(self.raw)
        self.elf = ELFFile(io.BytesIO(self.raw))
        self.loads = [
            (s["p_vaddr"], s["p_vaddr"] + s["p_filesz"], s["p_offset"])
            for s in self.elf.iter_segments()
            if s["p_type"] == "PT_LOAD"
        ]
        self.syms: list[tuple[str, int, int, int]] = []  # name, va, size, off
        self._sym_by_va: dict[int, list[str]] = {}
        self._load_syms()
        self.plt: dict[int, str] = {}
        self.got: dict[int, str] = {}
        self._load_plt()
        self._str_cache: dict[int, str] = {}

    # ---------- loading ----------
    def _load_syms(self):
        seen = set()
        dyn = self.elf.get_section_by_name(".dynsym")
        if dyn:
            for s in dyn.iter_symbols():
                va = s["st_value"]
                if not va or s["st_shndx"] == "SHN_UNDEF":
                    continue
                off = self.va_to_off(va)
                if off is None:
                    continue
                t = s["st_info"]["type"]
                if t not in ("STT_FUNC", "STT_GNU_IFUNC", "STT_NOTYPE", "STT_OBJECT"):
                    continue
                key = (s.name, va)
                if key in seen:
                    continue
                seen.add(key)
                self.syms.append((s.name, va, s["st_size"], off))
                self._sym_by_va.setdefault(va, []).append(s.name)

    def _load_plt(self):
        dyn = self.elf.get_section_by_name(".dynsym")
        if not dyn:
            return
        got_to_sym = {}
        for rname in (".rela.plt", ".rela.dyn"):
            rela = self.elf.get_section_by_name(rname)
            if not rela:
                continue
            for rel in rela.iter_relocations():
                idx = rel["r_info_sym"]
                if idx:
                    s = dyn.get_symbol(idx)
                    if s and s.name:
                        got_to_sym[rel["r_offset"]] = s.name
                        self.got[rel["r_offset"]] = s.name
        for sname in (".plt", ".plt.got", ".plt.sec"):
            sec = self.elf.get_section_by_name(sname)
            if not sec:
                continue
            off, va = sec["sh_offset"], sec["sh_addr"]
            for ins in MD.disasm(self.raw[off : off + sec["sh_size"]], va):
                if ins.mnemonic == "jmp" and "rip +" in ins.op_str:
                    try:
                        part = ins.op_str.split("rip + ")[1].split("]")[0]
                        target = ins.address + ins.size + int(part, 16)
                    except Exception:
                        continue
                    if target in got_to_sym:
                        self.plt[ins.address] = got_to_sym[target] + "@plt"

    # ---------- address mapping ----------
    def va_to_off(self, va: int) -> int | None:
        for va0, va1, off in self.loads:
            if va0 <= va < va1:
                return off + (va - va0)
        return None

    def off_to_va(self, off: int) -> int | None:
        for va0, va1, o0 in self.loads:
            if o0 <= off < o0 + (va1 - va0):
                return va0 + (off - o0)
        return None

    # ---------- symbols ----------
    def find(self, *substrs: str, func_only: bool = False) -> list[tuple[str, int, int, int]]:
        out = []
        for name, va, sz, off in self.syms:
            if all(s in name for s in substrs):
                out.append((name, va, sz, off))
        return out

    def sym_at(self, va: int) -> str | None:
        if va in self._sym_by_va:
            return self._sym_by_va[va][0]
        if va in self.plt:
            return self.plt[va]
        if va in self.got:
            return self.got[va]
        return None

    def enclosing(self, off: int):
        va = self.off_to_va(off)
        if va is None:
            return None
        best = None
        for n, sva, sz, soff in self.syms:
            if sva <= va and (0 < sz <= 0 or va < sva + sz):
                if best is None or sva > best[1]:
                    best = (n, sva, sz, soff)
        return best

    # ---------- bytes ----------
    def u32(self, off: int) -> int:
        return struct.unpack_from("<I", self.data, off)[0]

    def verify(self, off: int, expected: bytes | str, label: str = ""):
        exp = bytes.fromhex(expected) if isinstance(expected, str) else expected
        got = bytes(self.data[off : off + len(exp)])
        if got != exp:
            raise AssertionError(
                f"{self.name} {label} @0x{off:x}: got {got.hex()} expected {exp.hex()}"
            )

    def find_bytes(self, pat: bytes, start: int = 0, end: int | None = None) -> list[int]:
        if end is None:
            end = len(self.data)
        hits = []
        pos = start
        while True:
            i = self.data.find(pat, pos, end)
            if i < 0:
                break
            hits.append(i)
            pos = i + 1
        return hits

    # ---------- disassembly ----------
    def string_at_va(self, va: int, maxlen: int = 80) -> str | None:
        off = self.va_to_off(va)
        if off is None:
            return None
        raw = bytes(self.data[off : off + maxlen])
        s = raw.split(b"\0")[0]
        if len(s) >= 3 and all(32 <= c < 127 for c in s):
            try:
                return s.decode()
            except Exception:
                return None
        return None

    def stub_name(self, va: int) -> str | None:
        """Resolve an AutoFunc thunk: mov r11d, idx; jmp [rip+x] -> GOT symbol."""
        off = self.va_to_off(va)
        if off is None:
            return None
        raw = bytes(self.data[off : off + 12])
        if raw[:2] != b"\x41\xbb" or raw[6:8] != b"\xff\x25":
            return None
        idx = struct.unpack_from("<I", raw, 2)[0]
        disp = struct.unpack_from("<i", raw, 8)[0]
        got = va + 12 + disp
        name = self.got.get(got) or self.sym_at(got)
        if name:
            return f"stub[{idx:#x}] {name}"
        return f"stub[{idx:#x}]"

    def annotate(self, ins) -> str:
        ann = ""
        m = ins.mnemonic
        if m in ("call", "jmp") and ins.op_str.startswith("0x"):
            tgt = int(ins.op_str, 16)
            sn = self.sym_at(tgt)
            if sn:
                ann = f"  ; {sn}"
            else:
                st = self.stub_name(tgt)
                if st:
                    ann = f"  ; {st}"
                else:
                    s = self.string_at_va(tgt)
                    if s:
                        ann = f'  ; "{s}"'
        else:
            # rip-relative memory operand
            for op in ins.operands:
                if op.type == 3 and op.mem.base == 41:  # X86_REG_RIP = 41
                    tgt = ins.address + ins.size + op.mem.disp
                    sn = self.sym_at(tgt)
                    if sn:
                        ann = f"  ; &{sn} (0x{tgt:x})"
                    else:
                        s = self.string_at_va(tgt)
                        if s:
                            ann = f'  ; "{s}" (0x{tgt:x})'
                        else:
                            toff = self.va_to_off(tgt)
                            if toff is not None:
                                ann = f"  ; [va=0x{tgt:x} off={toff}]"
                    break
        return ann

    def disasm(self, off: int, size: int):
        va = self.off_to_va(off)
        if va is None:
            return []
        return list(MD.disasm(bytes(self.data[off : off + size]), va))

    def dump(self, off: int, size: int, title: str = "", flt=None):
        va = self.off_to_va(off)
        if title:
            print(f"\n--- {title} (off={off} 0x{off:x} va=0x{(va or 0):x} size={size}) ---")
        for ins in self.disasm(off, size):
            ioff = off + (ins.address - va)
            ann = self.annotate(ins)
            if flt is not None and not flt(ins, ioff, ann):
                continue
            print(
                f"  off={ioff:<9d} va=0x{ins.address:07x} {bytes(ins.bytes).hex():<22} "
                f"{ins.mnemonic:<8} {ins.op_str}{ann}"
            )

    def dump_func(self, func, flt=None, max_size: int | None = None):
        name, va, sz, off = func
        self.dump(off, min(sz or max_size or 0, max_size or 10**9) or (max_size or 0),
                  f"{name}", flt)
