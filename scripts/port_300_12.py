"""Port the 2026.26.200.11 INFOZ mods to 2026.26.300.12 (offline byte patches).

Sources (all in upstream/): fsd-control, drive-modes-tlssc, webcam-unlock,
theater-video, ota-hide, smart-summon-utils, vent-intro.  Every 200.11 offset
is re-located in the 300.12 binaries by exported symbol + instruction
signature.  The script builds patched copies under patched_300_12/.
"""
from __future__ import annotations

import hashlib
import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from elfkit import Bin, ORIG, OUT, ROOT

GUI = "libQtCarGUI.so.1.0.0"
VAPI = "libQtCarVAPI.so.1.0.0"
UTILS = "libQtCarUtils.so.1.0.0"
QCS = "QtCarServer"

BINS = {n: Bin(n) for n in (GUI, VAPI, UTILS, QCS)}

PATCHES: list[dict] = []


def add(file: str, off: int, old: str, new: str, group: str, label: str, sym: str = ""):
    b = BINS[file]
    exp = bytes.fromhex(old)
    got = bytes(b.data[off: off + len(exp)])
    if got != exp:
        raise AssertionError(f"{file} {label} @0x{off:x}: got {got.hex()} expected {exp.hex()}")
    PATCHES.append({
        "file": file, "off": off, "old": old, "new": new,
        "group": group, "label": label, "symbol": sym,
    })


def add_entry(group: str, file: str, sym: str, old_prefix: str, new: str, pad_to: int | None = None):
    """Find a function entry by exact mangled symbol and patch its prologue."""
    b = BINS[file]
    hits = [s for s in b.syms if s[0] == sym]
    if len(hits) != 1:
        raise AssertionError(f"{group} {file}: symbol {sym} hits={len(hits)}")
    name, va, size, off = hits[0]
    exp = bytes.fromhex(old_prefix)
    got = bytes(b.data[off: off + len(exp)])
    if got != exp:
        raise AssertionError(f"{file} {name} @0x{off:x}: entry {got.hex()} != 200.11 prefix {old_prefix}")
    newb = bytes.fromhex(new)
    if pad_to and len(newb) < pad_to:
        newb = newb.ljust(pad_to, b"\x90")
    PATCHES.append({
        "file": file, "off": off, "old": got.hex(), "new": newb.hex(),
        "group": group, "label": name, "symbol": name,
    })


# ---------------------------------------------------------------- entry patches
TRUE5 = "b001c39090"
FSD_FUNCS = [
    ("_ZN12VehicleUtils13hasFSDControlEv", "4157415641554154"),
    ("_ZN12VehicleUtils33isCarLocalizedToFsdApprovedRegionEv", "4155415455534883"),
    ("_ZN12VehicleUtils9hasFsdAppEv", "415455534883ec20"),
    ("_ZN12VehicleUtils15allowFSDControlEv", "4883ec08e8"),
    ("_ZN12VehicleUtils18allowAutoEnableFsdEv", "415455534883ec20"),
    ("_ZN12VehicleUtils19hasStartFsdFromParkEv", "415455534883ec20"),
    ("_ZN12VehicleUtils27startFsdFromFsdPanelEnabledEv", "415455534883ec20"),
    ("_ZN12VehicleUtils32enableStartFsdFromParkPreferenceEv", "4156534883ec2864"),
    ("_ZN12VehicleUtils25hasFsdDestinationBehaviorEv", "4155415455534883"),
    ("_ZN8DasUtils23startFsdFromParkEnabledEv", "4155415455534883"),
    ("_ZN8DasUtils18hasFullSelfDrivingEv", "55534883ec286448"),
    ("_ZN8DasUtils22fullSelfDrivingEnabledEv", "55534883ec286448"),
]
for file in (GUI, VAPI):
    for sym, old in FSD_FUNCS:
        add_entry("fsd-control", file, sym, old, TRUE5)

# vent / intro
add_entry("vent-intro", GUI, "_ZN12VehicleUtils19supportsVentShutoffEv", "e9", TRUE5)
add_entry("vent-intro", GUI, "_ZN12VehicleUtils20supportsVehicleIntroEv", "55534883", TRUE5, pad_to=4)

# theater / video
add_entry("theater-video", GUI, "_ZN14TheaterManager14theaterAllowedEi",
          "415455534883ec2064488b", "b001c3", pad_to=14)
add_entry("theater-video", GUI, "_ZN12VideoManager28allowVideoPlaybackInAllGearsEv",
          "4156534883ec", "b801000000c3")
add_entry("theater-video", GUI, "_ZN12VehicleUtils27fullscreenAppsInGearAllowedEv",
          "4156534883ec28", "b001c3909090")

# OTA hide
add_entry("ota-hide", GUI, "_ZN20SoftwareInstallPopup9canUpdateEv", "41564155", "31c0c390")
add_entry("ota-hide", GUI, "_ZN21SoftwareUpdateManager11gearChangedEv", "41554154", "c3909090")
add("libQtCarGUI.so.1.0.0", 40703063, "0f95c2", "31d290", "ota-hide",
    "ScheduleStatusBarItem::updateAvailableChanged setne->0")
add("libQtCarGUI.so.1.0.0", 55241593, "400f9fc6", "31f69090", "ota-hide",
    "SoftwareUpdateStatusItem::updateIcon setg->0")

# webcam (34 entries: 12 GUI, 11 VAPI, 11 QtCarServer)
WEBCAM_COMMON = [
    ("_ZN12VehicleUtils21hasWebcamCapabilitiesEv", "55534883ec", "true"),
    ("_ZN12VehicleUtils16hasWebcamFeatureEv", "4156534883", "true"),
    ("_ZN12VehicleUtils22hasMobileDashcamViewerEv", "55534883ec", "true"),
    ("_ZN12VehicleUtils26mobileDashcamViewerEnabledEv", "55534883ec", "true"),
    ("_ZN12VehicleUtils20webcamSupportsSummonEv", "55534883ec", "true"),
    ("_ZN12VehicleUtils22webcamInteriorOnlyModeEv", "4154554531", "false"),
    ("_ZN12VehicleUtils24hasSentryPreviewsFeatureEv", "4883ec08e8", "true"),
    ("_ZN12VehicleUtils24hasSentryPreviewsEnabledEv", "4883ec08e8", "true"),
    ("_ZN12VehicleUtils20webcamSupportsSelfieEv", "e9", "true"),
    ("_ZN12VehicleUtils20isCabinCameraEnabledEv", "e9", "true"),
    ("_ZN12VehicleUtils23remotePhotoboothEnabledEv", "e9", "true"),
]
WEBCAM_QCS = [
    ("_ZN12VehicleUtils21hasWebcamCapabilitiesEv", "55534883ec", "true"),
    ("_ZN12VehicleUtils16hasWebcamFeatureEv", "4154555348", "true"),
    ("_ZN12VehicleUtils22hasMobileDashcamViewerEv", "55534883ec", "true"),
    ("_ZN12VehicleUtils26mobileDashcamViewerEnabledEv", "5553488d35", "true"),
    ("_ZN12VehicleUtils20webcamSupportsSummonEv", "55534883ec", "true"),
    ("_ZN12VehicleUtils22webcamInteriorOnlyModeEv", "5553488d35", "false"),
    ("_ZN12VehicleUtils24hasSentryPreviewsFeatureEv", "4154555348", "true"),
    ("_ZN12VehicleUtils24hasSentryPreviewsEnabledEv", "55534883ec", "true"),
    ("_ZN12VehicleUtils20webcamSupportsSelfieEv", "4154555348", "true"),
    ("_ZN12VehicleUtils20isCabinCameraEnabledEv", "4154555348", "true"),
    ("_ZN12VehicleUtils23remotePhotoboothEnabledEv", "4154555348", "true"),
]
for file, table in ((GUI, [("_ZN14WebCamSettings11isAvailableEv", "4883ec08e8", "true")] + WEBCAM_COMMON),
                    (VAPI, WEBCAM_COMMON),
                    (QCS, WEBCAM_QCS)):
    for sym, old_prefix, mode in table:
        b = BINS[file]
        hits = [s for s in b.syms if s[0] == sym]
        if len(hits) != 1:
            raise AssertionError(f"webcam {file} {sym} hits={len(hits)}")
        n, va, size, off = hits[0]
        entry = bytes(b.data[off:off + len(old_prefix) // 2]).hex()
        if entry != old_prefix:
            raise AssertionError(f"webcam {file} {sym}: entry {entry} != {old_prefix}")
        newb = "b000c39090" if mode == "false" else TRUE5
        PATCHES.append({
            "file": file, "off": off, "old": entry, "new": newb,
            "group": "webcam-unlock", "label": sym, "symbol": sym,
        })

# TLSSC entry patches (+ country bitmap)
for file, syms in (
    (GUI, [
        ("_ZN12VehicleUtils18hasFSDStopsControlEv", "55534883ec28", 6),
        ("_ZN12VehicleUtils23hasFSDFollowCipvOnGreenEv", "415455534883ec20", 8),
        ("_ZN12VehicleUtils24isFSDStopsControlAllowedEv", "4883ec08", 4),
        ("_ZN12VehicleUtils15hasFSDStopsMapsEv", "55534883ec28", 6),
    ]),
    (VAPI, [
        ("_ZN12VehicleUtils18hasFSDStopsControlEv", "55534883ec28", 6),
        ("_ZN12VehicleUtils23hasFSDFollowCipvOnGreenEv", "415455534883ec20", 8),
        ("_ZN12VehicleUtils24isFSDStopsControlAllowedEv", "4883ec08", 4),
        ("_ZN12VehicleUtils15hasFSDStopsMapsEv", "55534883ec28", 6),
        ("_ZN12VehicleUtils23isStopsLocationApprovedEv", "4883ec08", 4),
    ]),
):
    for sym, old, n in syms:
        add_entry("drive-modes-tlssc", file, sym, old, "b001c3", pad_to=n)
add("libQtCarGUI.so.1.0.0", 64081547, "48", "68", "drive-modes-tlssc",
    "TLSSC country bitmap (CN bit)")

# auto shift
for file in (GUI, VAPI):
    add_entry("drive-modes-tlssc", file, "_ZN12VehicleUtils19isSmartShiftAllowedEv", "4883ec08", "b001c390")
    add_entry("drive-modes-tlssc", file, "_ZN12VehicleUtils30isAutoshiftDriveReverseAllowedEv", "55534883", "b001c390")

# AP speed limit (VAPI)
add(VAPI, 7901637, "83e07f", "83c880", "drive-modes-tlssc", "AP speed limit bit -> 1")
add(VAPI, 7933774, "83e001", "31c090", "drive-modes-tlssc", "AP speed limit bit -> 0")

# USS 10-zone (VAPI)
add(VAPI, 10068871, "0f85e3000000", "909090909090", "drive-modes-tlssc",
    "ParkDataValue::updateValue jne -> nop")
add(VAPI, 10070931, "f9f23e00", "011e3f00", "drive-modes-tlssc",
    "ParkSensorManager: PARK_USS_status -> PARK_AP_RUBBERBAND_status")

# Acceleration modes (GUI)
add(GUI, 66724381, "0f85bd000000", "909090909090", "drive-modes-tlssc",
    "AccelerationSwitch::switchLabels jne -> nop")
add(GUI, 66724453, "e8c6503bfe", "e9e9020000", "drive-modes-tlssc",
    "AccelerationSwitch::switchLabels skip Sport branch")
add(GUI, 66630330, "be03000000", "be02000000", "drive-modes-tlssc",
    "AccelerationSwitch::updatePosition mov esi,3 -> 2")
add(GUI, 66630384, "400fb6f68d4602c3", "b8020000009090c3", "drive-modes-tlssc",
    "AccelerationSwitch::requestToSwitchPosition -> return 2")

# Traction slider (GUI) -- two call sites in DrivingControlsPanel::setupControls
add(GUI, 68896799, "e8dc3a1afe", "b801000000", "drive-modes-tlssc",
    "setupControls hasTractionControlSlider call -> 1")
add(GUI, 68900002, "e8592e1afe", "b801000000", "drive-modes-tlssc",
    "setupControls hasTractionControlSlider call -> 1")

# Smart summon (GUI + Utils)
add(GUI, 47448929, "c5f857c06685c90f85b2010000c5fa114318",
    "c7431800007a44" + "90" * 11, "smart-summon-utils",
    "readDasSmartSummonMessage leash travel 1000.0f")
add(GUI, 47448961, "c5f857c06685c90f8582010000c5fa11431c",
    "c7431c00007a44" + "90" * 11, "smart-summon-utils",
    "readDasSmartSummonMessage leash proximity 1000.0f")
add(UTILS, 4706215, "e8a474e3ff", "b801000000", "smart-summon-utils",
    "CarConfigChangeProcessRestarter::restartProcess call -> 1")

# Boombox (GUI)
for off in (48190834, 48190971, 48190993, 48191269, 48192264):
    add(GUI, off, bytes(BINS[GUI].data[off:off + 5]).hex(), "b801000000",
        "theater-video", "Boombox isCarParkedEbb call -> 1")
add(GUI, 48046378, "e8913d58ff", "31c0909090", "theater-video",
    "ExternalSoundDropdown::updateActiveState inDrivingGear call -> 0")
add(GUI, 48046941, "e85e3b58ff", "31c0909090", "theater-video",
    "ExternalSoundDropdown::updateButtonAvailabilty inDrivingGear call -> 0")
add(GUI, 48046949, "7504", "eb59", "theater-video",
    "ExternalSoundDropdown::updateButtonAvailabilty jne -> jmp")
# site 9: retarget customPedestrianWarningSoundAllowed(true) to boomboxAllowed()
_off = 48192517
_site_va = BINS[GUI].off_to_va(_off)
_rel = 0x23580C0 - (_site_va + 5)
_call = b"\xe8" + struct.pack("<i", _rel)
add(GUI, _off, bytes(BINS[GUI].data[_off:_off + 5]).hex(), _call.hex(),
    "theater-video", "ExternalSpeakerSettings: call boomboxAllowed()")

# ---------------------------------------------------------------- apply + write
OUT.mkdir(parents=True, exist_ok=True)
patched: dict[str, bytearray] = {n: bytearray(BINS[n].data) for n in BINS}
for p in PATCHES:
    data = patched[p["file"]]
    data[p["off"]: p["off"] + len(bytes.fromhex(p["new"]))] = bytes.fromhex(p["new"])

by_file: dict[str, list[dict]] = {}
for p in PATCHES:
    by_file.setdefault(p["file"], []).append(p)

report = []
for name, data in patched.items():
    out = OUT / name
    out.write_bytes(data)
    h = hashlib.sha256(data).hexdigest()
    report.append((name, len(data), h, len(by_file.get(name, []))))

(OUT / "patches_300_12.json").write_text(
    json.dumps({"files": {k: {"size": len(v), "sha256": hashlib.sha256(v).hexdigest()}
                          for k, v in patched.items()},
                "patches": PATCHES}, ensure_ascii=False, indent=1), encoding="utf-8")

print("PATCHES:", len(PATCHES))
from collections import Counter
print("BY GROUP:", dict(Counter(p["group"] for p in PATCHES)))
for name, size, h, n in report:
    print(f"OUT {name} size={size} sha256={h} patches={n}")
