# Tesla INFOZ 2026.26.300.12 mod 包（从 2026.26.200.11 上游移植）

本目录是 2026.26.200.11 那批 mod 的 300.12 版本：二进制字节补丁按 300.12 的导出符号和指令反汇编重新定位，
**不含 CarPlay，不含 roadster-mod**（后者是 AMD Ryzen / UE5 平台，本机 Intel INFOZ + Godot 不适用）。

## 1. 内容与校验

| 文件 | 大小 | SHA-256 |
|---|---|---|
| `libQtCarGUI.so.1.0.0` | 87,850,936 | `f71a422457af6ca6bdd65929c5cbb8eeb72d656dc893617b815f810ce9c6cee7` |
| `libQtCarVAPI.so.1.0.0` | 14,616,344 | `e69d98d35dbd3737297c43848bd4f034d1d4e526d9f90687966c86a3e213d66c` |
| `libQtCarUtils.so.1.0.0` | 5,438,072 | `6a7ec8270694378a2006ba78865a8d14be081228cbbb01fdba325bb3830f64ab` |
| `QtCarServer` | 22,433,000 | `2dc26f79d095cf770f61012e18d5f558a5f1e6026040ccf9511b8d30d28d2a3a` |
| `libApVizGodot.so.1.0.0` | 2,628,368 | `820a9e9dc8b2c81d06233ed3dd3daa870710f2ba9d4c57c95b1da154129c40c8` |
| `ap_visualization.zip` | 162,966,704 | `21f48008967ac11fc1a382b255876edb7f3379e919b12381a275b110e69f9ba1` |
| `odin/*.py` | — | 见 `SHA256SUMS.txt` |
| `no_elon/disabled.run` | — | 见 `SHA256SUMS.txt` |

`ap_visualization.zip` 超过 GitHub 100 MiB 单文件限制，不随 git 分发；用 `_build_cz.py` 从 300.12 原厂 zip 重建
（见第 3 节“重建”）。整个目录的清单在 `SHA256SUMS.txt`。PC 侧一键复核：`python ..\scripts\verify_300_12.py`
（同时核对 9 个原厂基线和 103 条补丁计划）与 `python ..\scripts\verify_apviz_300_12.py`。

## 2. 包含的功能

| 组 | 来源仓库 | 站点数 | 内容 |
|---|---|---|---|
| fsd-control | tesla-infoz-fsd-control | 24 | FSD 控制权/批准区域/FSD 应用/允许 FSD 控制/自动启用/驻车启动/面板启动/偏好/目的地行为/DAS 三项，GUI 12 + VAPI 12 |
| drive-modes-tlssc | 同名仓库 | 24 | 加速档位 4、牵引力滑块 2、TLSSC GUI 5 + VAPI 5、自动换挡 4、AP 限速 2、USS 十区 2 |
| webcam-unlock | 同名仓库 | 34 | 摄像头/自拍/远程拍照/哨兵预览/记录仪；GUI 12 + VAPI 11 + QtCarServer 11；`webcamInteriorOnlyMode` 恒 false |
| theater-video | 同名仓库 | 12 | 剧场/全档视频/挡内全屏 3 + 个性喇叭 Boombox 9 |
| ota-hide | 同名仓库 | 4 | `canUpdate` 恒 0 + 更新图标/弹窗 3 处 |
| smart-summon-utils | 同名仓库 | 3 | 召唤距离固定 1000m（GUI 2 处 18 字节）+ 配置变化不重启（Utils） |
| vent-intro | 同名仓库 | 2 | 副驾出风关闭、欢迎动画 |
| no-elon-odin | 同名仓库 | 20 | 17 个 `/etc/sv/*/run` 桩 + 3 个 odin 脚本参数改名 |
| lane-smooth | lane-smooth-tesla | 1 库 + 1 zip | SR 显示增强（车道平滑、灰底、双黄线、200m 衰减、Type4 横线修正、路口鸟瞰）+ shader/配色包 |

## 3. 300.12 的定位方式（审计）

200.11 的 FILE 偏移不能直接复用（GUI 200.11 为 87,861,240 B，300.12 为 87,850,936 B；VAPI 14,614,200 → 14,616,344）。
本次移植分三类：

1. **函数入口补丁**：用 300.12 的 `.dynsym` mangled 符号唯一定位，并核对入口字节与 200.11 patches.txt 记录的原字节一致
   （例如 `hasFSDControl` 入口 `4157415641554154`、`webcamInteriorOnlyMode` `4154554531`、`canUpdate` `41564155`）。
   GUI/VAPI/Utils/QCS 的入口补丁全部走这条路。
2. **函数内补丁**：反汇编 300.12 对应函数，按语义/指令签名重定位；每条的 300.12 偏移、旧字节、新字节见
   `patches_300_12.txt`，关键映射如下（200.11 → 300.12）：

| 项目 | 200.11 偏移 → 300.12 偏移 |
|---|---|
| OTA `updateAvailableChanged` setne | 40704503 → 40703063 |
| OTA `updateIcon` setg | 55252345 → 55241593 |
| OTA `gearChanged` 入口 | 44677392 → 44666000 |
| Boombox 5×`isCarParked`→1 | 48202226→48190834，48202363→48190971，48202385→48190993，48202661→48191269，48203656→48192264 |
| Boombox 2×`inDrivingGear`→0 | 48057770→48046378，48058333→48046941 |
| Boombox `jne`→`jmp` | 48058341→48046949 |
| Boombox `customPedestrianWarningSoundAllowed`→`boomboxAllowed` | 48203909→48192517（改为 call 0x23580c0） |
| 加速档位 switchLabels | 66735133→66724381，66735205→66724453 |
| 加速档位 updatePosition/request | 66641082→66630330，66641136→66630384 |
| 牵引力滑块 2 处 | 68907263→68896799，68910466→68900002 |
| TLSSC 国家位图 CN 位（0x48→0x68） | 64092203→64081547（`mov eax,0x3004881` → `0x3006881`） |
| AP 限速 2 处 | 7900101→7901637，7932238→7933774 |
| USS 十区 2 处 | 10066855→10068871，10068915→10070931（`PARK_USS_status` → `PARK_AP_RUBBERBAND_status`） |
| smart-summon 2×18B | 47460321→47448929，47460353→47448961 |
| Utils 配置重启 | 4706215→4706215（原偏移即命中，call→mov eax,1） |

3. **lane-smooth**：300.12 的 `libApVizGodot.so.1.0.0`（2,340,240 B，`101d587f…`）与 200.11 原版
   在全部 18 个 legacy dd 站点、10 个 smooth.py route 站点、路口相机代码哈希（`c632c862…`）、
   以及 lane_smooth.c 链接脚本引用的 11 个函数地址上**逐字节一致**。因此：
   - `libApVizGodot.so.1.0.0` = 300.12 原库 + `_build_ca.py`（18 处 dd + `lane_smooth.c` 代码页 + 10 条 route）
     + `junction_camera.py`（3 处路口鸟瞰补丁，side-min=2）。构建用 zig 0.13.0、x86_64-linux-gnu.2.31。
   - `ap_visualization.zip` = 300.12 原 zip（哈希 `c87b77f9…` 与 200.11 原版相同）+ shader/3 套配色。
   - **构建机 codegen/zlib 版本与上游不同**：库多 512 B（2,628,368 vs 上游 2,627,856），
     zip 哈希为 `21f48008…`（上游参考 `c03c4487…`），不是上游哈希；zip 已通过 `testzip` 与 4 个条目 CRC 校验。

### 重建（可选）

- 二进制式补丁表：`python ..\scripts\port_300_12.py`（读取 `orig_300_12`，重新生成 4 个库 + `patches_300_12.json`）。
- lane-smooth：`scripts\lane_smooth_300_12\` 是改过的上游源码（`native.py` 的 SHA 改为 300.12 原库、zig 路径可用环境变量 `ZIG` 覆盖）。
  在 Windows 上 zig 对非 ASCII 路径会报 `AccessDenied`，本次是在 `C:\infoz30012` 的 ASCII 副本里构建的：
  `CARRAW_ROOT=C:\infoz30012\work CARRAW_VIZ=...\orig_300_12\libApVizGodot.so.1.0.0 python _build_ca.py` →
  `python junction_camera.py --side-min 2`；zip 用 `_build_cz.py`。zig 0.13.0 下载后再编译。
- 上游 `test_smooth.c` 已用同一 zig 编译运行，8 项全部 PASS（离线函数级测试；QEMU/实车未跑）。

## 4. 车端安装

1. 把整个 `patched_300_12` 目录传到车机（例如 `/var/car-menu/stage-30012/`）。
2. `bash install_300_12.sh`（root）。脚本会：
   - 核对 300.12 版本/平台、6+3 个原厂文件哈希、目标路径无既有 bind 层；不满足即停；
   - 停 `qtcar`、`qtcar-vehicle`、`qtcar-carserver`、`apviz`、`odin-engine`；
   - 把补丁文件复制到 `/var/car-menu/`、`/var/car-menu/odin/`、`/var/lib/mcu-root-utils/no_elon/`；
   - `mount --bind` 到原路径（库/可执行文件带 `remount,bind,exec,nosuid,nodev`）；
   - 创建 `/tmp/dashcam/remote_dashcam_enabled`、`remote_photobooth_enabled`；
   - 重启服务和 17 个被 stub 的服务，最后核对 6 个 bind 目标的 SHA-256。
3. 安装完成后核对：`sha256sum $G $V $U $S $A $Z` 与本文件表格一致。

## 5. 回退

- 运行 `bash revert_300_12.sh`（停服务 → 逐层 umount 本包的目标 → 重启服务）；
- 或直接重启车机（所有改动都在 `/var` 与 bind，重启即回原厂）。

## 6. 说明与已知限制

- **未实车验证**：本次全部为离线构建 + 字节/符号/反汇编校验；没有连接车机执行安装，也没有启动过 Godot GUI。
  首次上车建议先确认原厂哈希与本包一致、逐个服务重启后观察，再决定是否长期使用。
- 入口补丁的语义校验依赖符号名唯一性 + 入口字节；函数内补丁（OTA 的 setne、Boombox 调用、加速档位、
  TLSSC 位图、AP 限速、USS、smart-summon）是按 300.12 反汇编逐条确认的，审计表见 `patches_300_12.txt`。
- `no-elon` 的 17 个服务 run 被 bind 成 sleep 桩，只在本会话有效；odin 三个 py 的改名同样只在本会话有效。
- `/tmp/dashcam` 两个状态文件在重启后消失（安装时创建）；重启后需重新安装或重建这两个文件。
- 300.12 的 `libApVizGodot.so.1.0.0` 与 200.11 原版哈希不同，无法解释差异来源（代码锚点全部一致）；
  注意这一风险点。
- 未包含：`carplay-qca-tesla`（用户已明确不需要）、`roadster-mod`（AMD Ryzen + UE5，Intel INFOZ 不可用）。
