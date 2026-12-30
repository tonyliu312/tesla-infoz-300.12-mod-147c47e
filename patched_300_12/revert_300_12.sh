#!/bin/sh
# Remove the 300.12 mod bind mounts and restart services. Run as root on the car.
set -u
[ "$(id -u)" = "0" ] || { echo "STOP: run as root"; exit 1; }
PATH=/bin:/usr/bin:/sbin:/usr/sbin:/usr/local/bin:$PATH
CMD=$(command -v sv || echo /sbin/sv)

G=/usr/tesla/UI/lib/libQtCarGUI.so.1.0.0
V=/usr/tesla/UI/lib/libQtCarVAPI.so.1.0.0
U=/usr/tesla/UI/lib/libQtCarUtils.so.1.0.0
S=/usr/tesla/UI/bin/QtCarServer
A=/usr/tesla/UI/lib/libApVizGodot.so.1.0.0
Z=/usr/tesla/UI/assets/ap_visualization.zip
L1=/opt/odin/odin_bundle/odin_bundle/networks/Common/lib/ICE_INFO_EXECUTE-SCRIPT.py
L2=/opt/odin/odin_bundle/odin_bundle/networks/Common/lib/ICE_INFO_SV-COMMAND.py
L3=/opt/odin/odin_bundle/odin_bundle/networks/Gen3/lib/CID_EXEC.py
SV="hermes-teleforce service-shell screenshare hermes-grablogs hermes-eventlogs hermes-historylogs hermes-livestream hermes-dynamic-triggers data-upload-manager canlogs urgent-canlogs gtw-logger drmlognotify paniclognotify crashlognotify shell-history-monitor bwlogger"

for s in qtcar qtcar-vehicle qtcar-carserver apviz odin-engine; do "$CMD" stop "$s" 2>/dev/null || true; done
for s in $SV; do "$CMD" stop "$s" 2>/dev/null || true; done
sleep 2

unbind() {
  t=$1
  for i in 1 2 3 4; do
    if awk -v t="$t" '$5==t{found=1} END{exit found?0:1}' /proc/self/mountinfo; then
      umount "$t" || { echo "umount failed: $t"; return 1; }
    else
      return 0
    fi
  done
  echo "too many layers: $t"
  return 1
}

RC=0
for t in "$G" "$V" "$U" "$S" "$A" "$Z" "$L1" "$L2" "$L3"; do unbind "$t" || RC=1; done
for s in $SV; do
  [ -f "/etc/sv/$s/run" ] && { unbind "/etc/sv/$s/run" || RC=1; }
done

for s in $SV; do "$CMD" start "$s" 2>/dev/null || true; done
"$CMD" start apviz 2>/dev/null || true
"$CMD" start odin-engine 2>/dev/null || true
"$CMD" start qtcar 2>/dev/null || true
"$CMD" start qtcar-vehicle 2>/dev/null || true
"$CMD" start qtcar-carserver 2>/dev/null || true
sleep 3

if [ "$RC" = "0" ]; then
  echo "revert done"
else
  echo "revert had failures; check /proc/self/mountinfo"
fi
exit "$RC"
