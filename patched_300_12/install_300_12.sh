#!/bin/sh
# Tesla INFOZ 2026.26.300.12 mods installer (all changes are /var layout + bind).
# Run as root on the car:  bash install_300_12.sh
# The whole patched_300_12 directory must be placed somewhere readable on the car.
set -eu

[ "$(id -u)" = "0" ] || { echo "STOP: run as root"; exit 1; }
[ "$(uname -m)" = "x86_64" ] || { echo "STOP: not x86_64"; exit 1; }
[ "$(cat /etc/customer-version 2>/dev/null)" = "2026.26.300.12" ] || { echo "STOP: not 2026.26.300.12"; exit 1; }
[ "$(cat /etc/product-platform 2>/dev/null)" = "infoz" ] || { echo "STOP: not infoz"; exit 1; }

SRC=$(cd "$(dirname "$0")" && pwd)
PATH=/bin:/usr/bin:/sbin:/usr/sbin:/usr/local/bin:$PATH
CMD=$(command -v sv || echo /sbin/sv)

G=/usr/tesla/UI/lib/libQtCarGUI.so.1.0.0;      CG=/var/car-menu/libGUI.patch
V=/usr/tesla/UI/lib/libQtCarVAPI.so.1.0.0;     CV=/var/car-menu/libVAPI.patch
U=/usr/tesla/UI/lib/libQtCarUtils.so.1.0.0;    CU=/var/car-menu/libUtils.patch
S=/usr/tesla/UI/bin/QtCarServer;               CS=/var/car-menu/QtCarServer.patch
A=/usr/tesla/UI/lib/libApVizGodot.so.1.0.0;    CA=/var/car-menu/libApVizGodot.patch
Z=/usr/tesla/UI/assets/ap_visualization.zip;   CZ=/var/car-menu/ap_visualization.patch
O=/var/car-menu/odin
N=/var/lib/mcu-root-utils/no_elon
NE=$N/disabled.run
SV="hermes-teleforce service-shell screenshare hermes-grablogs hermes-eventlogs hermes-historylogs hermes-livestream hermes-dynamic-triggers data-upload-manager canlogs urgent-canlogs gtw-logger drmlognotify paniclognotify crashlognotify shell-history-monitor bwlogger"
L1=/opt/odin/odin_bundle/odin_bundle/networks/Common/lib/ICE_INFO_EXECUTE-SCRIPT.py
L2=/opt/odin/odin_bundle/odin_bundle/networks/Common/lib/ICE_INFO_SV-COMMAND.py
L3=/opt/odin/odin_bundle/odin_bundle/networks/Gen3/lib/CID_EXEC.py

# --- 0. stock check (also refuses to stack on previous bind layers) ---
mountinfo_hit=$(awk -v a="$G" -v v="$V" -v u="$U" -v s="$S" -v av="$A" -v z="$Z" \
  -v l1="$L1" -v l2="$L2" -v l3="$L3" \
  '$5==a||$5==v||$5==u||$5==s||$5==av||$5==z||$5==l1||$5==l2||$5==l3{print $5}' \
  /proc/self/mountinfo | wc -l)
[ "$mountinfo_hit" = "0" ] || { echo "STOP: target paths already have bind layers; restore stock first"; exit 1; }
for s in $SV; do
  if [ -f "/etc/sv/$s/run" ] && grep -q '#__no_elon_stub__' "/etc/sv/$s/run" 2>/dev/null; then
    echo "STOP: service stub already present: $s"; exit 1
  fi
done

for f in "$L1" "$L2" "$L3"; do [ -f "$f" ] || { echo "STOP: missing $f"; exit 1; }; done
printf '%s  %s\n' b7dd5f29b211cd1a5b6996428984a2d79ed0638d262071b5e27aa233699d45f0 "$G" \
                 e755633e725083628f274643e3cbda6766b42deff382a56f5368618730864b67 "$V" \
                 0f23fb29509982e93ddf5154e62deef08fbb36fe612ca1d5972e29c869e6d849 "$U" \
                 b7af1f2618fe22add6447bd462a49f7ef98f124cf73af0fab029dd5ea647164a "$S" \
                 101d587fafbb410ed6fbe924da815d72eff31f2a24378709fdb97d151fad4f0e "$A" \
                 c87b77f94d0cb5871e52e81ac01ff29b68f5fd1f41a77a7e33fe004ced9eabf0 "$Z" \
                 8f874c9a57bb4b0ea7a61079c09f97ee71d653aad8292530223802a4f1f6c3fe "$L1" \
                 4b2d71e0b7d62b762c0ed978e1ff77a2680fd7df389b697a1300fb44fb1a3d8b "$L2" \
                 83e7bcfea1a61fc9f4fc464b680c6088a72a9ee29f2715eac327f0dae2c55871 "$L3" \
  | sha256sum -c - >/dev/null || { echo "STOP: stock hashes differ (already modified?)"; exit 1; }
echo "stock ok"

# --- 1. stop services ---
for s in qtcar qtcar-vehicle qtcar-carserver apviz odin-engine; do "$CMD" stop "$s" 2>/dev/null || true; done
sleep 2
if grep -l 'libApVizGodot\|ap_visualization' /proc/[0-9]*/maps 2>/dev/null; then
  echo "STOP: renderer library still mapped by a process; restarting stopped services"
  for s in apviz qtcar qtcar-vehicle qtcar-carserver odin-engine; do "$CMD" start "$s" 2>/dev/null || true; done
  exit 1
fi

# --- 2. stage files in /var ---
mkdir -p /var/car-menu "$O" "$N"
cp -f "$SRC/libQtCarGUI.so.1.0.0" "$CG" && chmod 644 "$CG"
cp -f "$SRC/libQtCarVAPI.so.1.0.0" "$CV" && chmod 644 "$CV"
cp -f "$SRC/libQtCarUtils.so.1.0.0" "$CU" && chmod 644 "$CU"
cp -f "$SRC/QtCarServer" "$CS" && chmod 644 "$CS"
cp -f "$SRC/libApVizGodot.so.1.0.0" "$CA" && chmod 644 "$CA"
cp -f "$SRC/ap_visualization.zip" "$CZ" && chmod 644 "$CZ"
cp -f "$SRC/odin/ICE_INFO_EXECUTE-SCRIPT.py" "$O/ICE_INFO_EXECUTE-SCRIPT.py" && chmod 644 "$O/ICE_INFO_EXECUTE-SCRIPT.py"
cp -f "$SRC/odin/ICE_INFO_SV-COMMAND.py" "$O/ICE_INFO_SV-COMMAND.py" && chmod 644 "$O/ICE_INFO_SV-COMMAND.py"
cp -f "$SRC/odin/CID_EXEC.py" "$O/CID_EXEC.py" && chmod 644 "$O/CID_EXEC.py"
cp -f "$SRC/no_elon/disabled.run" "$NE" && chmod 755 "$NE"

# --- 3. bind libraries / data ---
mount --bind "$CG" "$G" && mount -o remount,bind,exec,nosuid,nodev "$G"
mount --bind "$CV" "$V" && mount -o remount,bind,exec,nosuid,nodev "$V"
mount --bind "$CU" "$U" && mount -o remount,bind,exec,nosuid,nodev "$U"
mount --bind "$CS" "$S" && mount -o remount,bind,exec,nosuid,nodev "$S"
mount --bind "$CA" "$A" && mount -o remount,bind,exec,nosuid,nodev "$A"
mount --bind "$CZ" "$Z"

# --- 4. odin py + service run stubs ---
mount --bind "$O/ICE_INFO_EXECUTE-SCRIPT.py" "$L1"
mount --bind "$O/ICE_INFO_SV-COMMAND.py" "$L2"
mount --bind "$O/CID_EXEC.py" "$L3"
for s in $SV; do
  if [ -f "/etc/sv/$s/run" ]; then
    mount --bind "$NE" "/etc/sv/$s/run" && mount -o remount,bind,exec "/etc/sv/$s/run"
  fi
done

# --- 5. webcam dashcam state files (tmpfs, session only) ---
mkdir -p /tmp/dashcam
printf '\n' > /tmp/dashcam/remote_dashcam_enabled
printf '\n' > /tmp/dashcam/remote_photobooth_enabled
chmod 770 /tmp/dashcam/remote_dashcam_enabled /tmp/dashcam/remote_photobooth_enabled
chown tesla:tesla /tmp/dashcam/remote_dashcam_enabled /tmp/dashcam/remote_photobooth_enabled 2>/dev/null || true

# --- 6. restart services ---
for s in $SV; do "$CMD" restart "$s" 2>/dev/null || true; done
"$CMD" restart apviz 2>/dev/null || true
"$CMD" restart odin-engine 2>/dev/null || true
"$CMD" restart qtcar 2>/dev/null || true
"$CMD" restart qtcar-vehicle 2>/dev/null || true
"$CMD" restart qtcar-carserver 2>/dev/null || true
sleep 5

# --- 7. verify ---
echo "== patched hashes =="
printf '%s  %s\n' f71a422457af6ca6bdd65929c5cbb8eeb72d656dc893617b815f810ce9c6cee7 "$G" \
                 e69d98d35dbd3737297c43848bd4f034d1d4e526d9f90687966c86a3e213d66c "$V" \
                 6a7ec8270694378a2006ba78865a8d14be081228cbbb01fdba325bb3830f64ab "$U" \
                 2dc26f79d095cf770f61012e18d5f558a5f1e6026040ccf9511b8d30d28d2a3a "$S" \
                 820a9e9dc8b2c81d06233ed3dd3daa870710f2ba9d4c57c95b1da154129c40c8 "$A" \
                 21f48008967ac11fc1a382b255876edb7f3379e919b12381a275b110e69f9ba1 "$Z" \
  | sha256sum -c - || { echo "VERIFY FAILED"; exit 1; }
echo "install done (binds are session-only; reboot restores stock)"
