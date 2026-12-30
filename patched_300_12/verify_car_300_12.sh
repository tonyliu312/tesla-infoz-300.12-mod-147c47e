#!/bin/sh
# Post-install check on the car: hashes of all bound targets + stub markers.
set -u
PATH=/bin:/usr/bin:/sbin:/usr/sbin:/usr/local/bin:$PATH
G=/usr/tesla/UI/lib/libQtCarGUI.so.1.0.0
V=/usr/tesla/UI/lib/libQtCarVAPI.so.1.0.0
U=/usr/tesla/UI/lib/libQtCarUtils.so.1.0.0
S=/usr/tesla/UI/bin/QtCarServer
A=/usr/tesla/UI/lib/libApVizGodot.so.1.0.0
Z=/usr/tesla/UI/assets/ap_visualization.zip
L1=/opt/odin/odin_bundle/odin_bundle/networks/Common/lib/ICE_INFO_EXECUTE-SCRIPT.py
L2=/opt/odin/odin_bundle/odin_bundle/networks/Common/lib/ICE_INFO_SV-COMMAND.py
L3=/opt/odin/odin_bundle/odin_bundle/networks/Gen3/lib/CID_EXEC.py
NE=/var/lib/mcu-root-utils/no_elon/disabled.run
SV="hermes-teleforce service-shell screenshare hermes-grablogs hermes-eventlogs hermes-historylogs hermes-livestream hermes-dynamic-triggers data-upload-manager canlogs urgent-canlogs gtw-logger drmlognotify paniclognotify crashlognotify shell-history-monitor bwlogger"

sha256sum -c - <<EOF
f71a422457af6ca6bdd65929c5cbb8eeb72d656dc893617b815f810ce9c6cee7  $G
e69d98d35dbd3737297c43848bd4f034d1d4e526d9f90687966c86a3e213d66c  $V
6a7ec8270694378a2006ba78865a8d14be081228cbbb01fdba325bb3830f64ab  $U
2dc26f79d095cf770f61012e18d5f558a5f1e6026040ccf9511b8d30d28d2a3a  $S
820a9e9dc8b2c81d06233ed3dd3daa870710f2ba9d4c57c95b1da154129c40c8  $A
21f48008967ac11fc1a382b255876edb7f3379e919b12381a275b110e69f9ba1  $Z
c9baccbfbe8ee220cc96c5009fc596f02ba60ecf7ddcbb134392ba5248c809de  $L1
599efc654930c6c61996252b31c92a286b5d2929d9f4a4ddb36f63d45bde0596  $L2
45aa0628ebac48b6448495a756f9fed5bdda071b6215e9d39153c67fb4822e1d  $L3
c31743299991f140c04d9e09e1a60f562f35a6a6c05615e8538c2297512d97a0  $NE
EOF
RC=$?
n=$(grep -l '#__no_elon_stub__' /etc/sv/*/run 2>/dev/null | wc -l)
echo "stub services: $n (expect 17)"
[ "$n" = "17" ] || RC=1
echo "mounts:"
awk '$5=="/usr/tesla/UI/lib/libQtCarGUI.so.1.0.0"||$5=="/usr/tesla/UI/lib/libQtCarVAPI.so.1.0.0"||$5=="/usr/tesla/UI/lib/libQtCarUtils.so.1.0.0"||$5=="/usr/tesla/UI/bin/QtCarServer"||$5=="/usr/tesla/UI/lib/libApVizGodot.so.1.0.0"||$5=="/usr/tesla/UI/assets/ap_visualization.zip"{print $5, "root="$4}' /proc/self/mountinfo
[ "$RC" = 0 ] && echo "CAR VERIFY OK" || echo "CAR VERIFY FAILED"
exit "$RC"
