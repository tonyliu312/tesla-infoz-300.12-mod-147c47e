"""Verify the 300.12 patched artifacts against the stock originals and the plan."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(r"D:\肥鱼\infoz-300.12-mod-20261230")
ORIG = ROOT / "orig_300_12"
PATCHED = ROOT / "patched_300_12"

STOCK = {
    "libQtCarGUI.so.1.0.0": "b7dd5f29b211cd1a5b6996428984a2d79ed0638d262071b5e27aa233699d45f0",
    "libQtCarVAPI.so.1.0.0": "e755633e725083628f274643e3cbda6766b42deff382a56f5368618730864b67",
    "libQtCarUtils.so.1.0.0": "0f23fb29509982e93ddf5154e62deef08fbb36fe612ca1d5972e29c869e6d849",
    "QtCarServer": "b7af1f2618fe22add6447bd462a49f7ef98f124cf73af0fab029dd5ea647164a",
    "libApVizGodot.so.1.0.0": "101d587fafbb410ed6fbe924da815d72eff31f2a24378709fdb97d151fad4f0e",
    "ap_visualization.zip": "c87b77f94d0cb5871e52e81ac01ff29b68f5fd1f41a77a7e33fe004ced9eabf0",
    "ICE_INFO_EXECUTE-SCRIPT.py": "8f874c9a57bb4b0ea7a61079c09f97ee71d653aad8292530223802a4f1f6c3fe",
    "ICE_INFO_SV-COMMAND.py": "4b2d71e0b7d62b762c0ed978e1ff77a2680fd7df389b697a1300fb44fb1a3d8b",
    "CID_EXEC.py": "83e7bcfea1a61fc9f4fc464b680c6088a72a9ee29f2715eac327f0dae2c55871",
}

ok = True


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        while True:
            b = f.read(1 << 20)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


# 1. stock
for name, want in STOCK.items():
    p = ORIG / name
    got = sha(p)
    if got != want:
        print("STOCK MISMATCH", name, got)
        ok = False
print("stock originals verified:", len(STOCK))

# 2. plan
plan = json.loads((PATCHED / "patches_300_12.json").read_text(encoding="utf-8"))
for p in plan["patches"]:
    d = (PATCHED / p["file"]).read_bytes()
    got = d[p["off"]: p["off"] + len(bytes.fromhex(p["new"]))].hex()
    if got != p["new"]:
        print("PATCH BYTE MISMATCH", p["file"], p["label"], got, p["new"])
        ok = False
print("patch plan verified:", len(plan["patches"]))

# 3. file hashes from the plan's file table
for name, meta in plan["files"].items():
    p = PATCHED / name
    if p.stat().st_size != meta["size"] or sha(p) != meta["sha256"]:
        print("OUT HASH MISMATCH", name)
        ok = False
print("outputs verified:", len(plan["files"]))

# 4. entire patched file should equal original except plan ranges
for name in plan["files"]:
    o = (ORIG / name).read_bytes()
    n = (PATCHED / name).read_bytes()
    if len(o) != len(n):
        print("SIZE DIFF", name)
        ok = False
        continue
    covered = set()
    for p in plan["patches"]:
        if p["file"] == name:
            covered.update(range(p["off"], p["off"] + len(bytes.fromhex(p["new"]))))
    extra = [i for i in range(len(o)) if o[i] != n[i] and i not in covered]
    if extra:
        print("UNPLANNED DIFF", name, extra[:10])
        ok = False
print("diff scope verified")

# 5. odin files
for fn, tok in [("ICE_INFO_EXECUTE-SCRIPT.py", "inputScriptX.value"),
                ("ICE_INFO_SV-COMMAND.py", "inputActionX.value"),
                ("CID_EXEC.py", "pathX.value")]:
    t = (PATCHED / "odin" / fn).read_text(encoding="utf-8")
    if t.count(tok) != 1:
        print("ODIN TOKEN MISMATCH", fn)
        ok = False
print("odin verified")

# 6. SHA256SUMS manifest over the full delivery
sums = PATCHED / "SHA256SUMS.txt"
if sums.exists():
    for line in sums.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        want, rel = line.split("  ", 1)
        q = PATCHED / rel
        if not q.exists() or sha(q) != want:
            print("MANIFEST MISMATCH", rel)
            ok = False
    print("manifest verified")
else:
    print("manifest missing")
    ok = False
print("RESULT:", "OK" if ok else "FAILED")
sys.exit(0 if ok else 1)
