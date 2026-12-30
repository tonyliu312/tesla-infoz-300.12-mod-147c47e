# Tesla INFOZ 2026.26.300.12 mod 包

把 2026.26.200.11 的 INFOZ 车机 mod 移植到 **2026.26.300.12（Intel INFOZ / x86_64 / Godot apviz）**。
所有改动都走 `/var` + `mount --bind`，不改只读根分区，重启即回原厂。

## 仓库内容

| 路径 | 说明 |
|---|---|
| `patched_300_12/` | 成品：4 个 ELF（GUI / VAPI / Utils / QtCarServer）、`libApVizGodot.so.1.0.0`、odin 脚本、服务桩、安装/回退/校验脚本、补丁表、SHA256SUMS |
| `scripts/` | 移植与校验工具：`elfkit.py`、`port_300_12.py`、`verify_300_12.py`、`verify_apviz_300_12.py` |
| `scripts/lane_smooth_300_12/` | lane-smooth 构建源码（300.12 版 SHA 已改，zig 路径可用 `ZIG` 环境变量覆盖） |
| `patched_300_12/README-300.12.md` | 详细说明：定位方式、站点映射、安装、回退、限制 |
| `patched_300_12/patches_300_12.txt` | 103 条二进制补丁审计表（偏移 / 旧字节 / 新字节） |

### 大文件：`ap_visualization.zip`（不在 git 中）

`ap_visualization.zip`（162,966,704 B，SHA-256 `21f48008…`）超过 GitHub 100 MiB 的单文件限制，未提交进仓库。
两种获取方式：

1. 用仓库里的 `scripts/lane_smooth_300_12/_build_cz.py` 从 300.12 原厂 zip（SHA-256 `c87b77f9…`）重建，
   步骤见 `scripts/README.md`；
2. 或直接从你本地已生成的 `patched_300_12/ap_visualization.zip` 复制。

生成后放进 `patched_300_12/`，期望哈希：

```text
sha256: 21f48008967ac11fc1a382b255876edb7f3379e919b12381a275b110e69f9ba1
```

（zlib 版本不同时哈希可能不同，zip 内容校验以 `verify_apviz_300_12.py` 的 CRC 检查为准。）

## 已包含的 300.12 改动

| 组 | 站点 | 内容 |
|---|---|---|
| fsd-control | 24 | FSD 控制权/区域/应用/驻车启动/DAS 等，GUI 12 + VAPI 12 |
| drive-modes-tlssc | 24 | 加速档位、牵引力滑块、TLSSC（GUI+VAPI+CN 位图）、自动换挡、AP 限速、USS 十区 |
| webcam-unlock | 34 | 摄像头/自拍/远程拍照/哨兵预览/记录仪；GUI 12 + VAPI 11 + QtCarServer 11 |
| theater-video | 12 | 剧场全档视频、挡内全屏、Boombox 9 处 |
| ota-hide | 4 | `canUpdate` 恒 0 + 更新图标/弹窗 |
| smart-summon-utils | 3 | 召唤距离 1000m + 配置变化不重启 |
| vent-intro | 2 | 副驾出风关闭、欢迎动画 |
| no-elon-odin | 20 | 17 个服务 run 桩 + 3 个 odin 脚本改名 |
| lane-smooth | 库 + zip | SR 显示增强（车道平滑、灰底、双黄线、200m 衰减、Type4 横线、路口鸟瞰）+ shader/配色 |

不包含 CarPlay；不包含 roadster-mod（AMD Ryzen + UE5，本机不适用）。

## 安装（车端 root）

把本仓库的 `patched_300_12/` 传到车机（含从 Releases 下载的 `ap_visualization.zip`），然后：

```sh
cd /var/car-menu/stage-30012     # 你上传的目录
bash install_300_12.sh           # 原厂哈希校验 → 停服务 → 布文件 → bind → 重启 → 复核
bash revert_300_12.sh            # 回退（或直接重启车机）
bash verify_car_300_12.sh        # 安装后全量核对
```

安装脚本会先核对 300.12 版本、原厂文件 SHA-256 与目标挂载状态；不满足即停。
完整操作与审计见 `patched_300_12/README-300.12.md`。

## 校验

PC 侧：

```sh
python scripts/verify_300_12.py        # 9 个原厂基线 + 103 条补丁 + 整包 MANIFEST
python scripts/verify_apviz_300_12.py  # 18 处 dd + 10 条 route + 路口相机 + zip CRC
```

整包 MANIFEST 是 `patched_300_12/SHA256SUMS.txt`（含 `ap_visualization.zip`，需先重建/放入后再核对）。
`scripts/README.md` 说明工具依赖（Python 3、pyelftools、capstone、keystone-engine、zig 0.13.0）与构建步骤。

## 说明

- **未实车验证**：全部为离线构建 + 字节/符号/反汇编校验；上游 `test_smooth.c` 8 项函数级测试 PASS。
- 入口类补丁按 300.12 `.dynsym` mangled 符号定位并核对 200.11 入口字节；函数内补丁逐条反汇编重定位，
  映射表见 `patched_300_12/README-300.12.md` 第 3 节。
- 300.12 的 `libApVizGodot.so.1.0.0` 与 200.11 原版哈希不同，但全部 18 个 dd 站点、10 个 route 站点、
  路口相机代码哈希与 11 个链接函数地址逐字节一致；其余差异来源未确定，是剩余风险点。
- 全部 bind 与 `/tmp/dashcam` 状态文件在重启后消失，车辆回到原厂状态。

## 上游参考

- 2026.26.200.11 补丁来源：`ZZctines` 的 `lane-smooth-tesla`、`tesla-infoz-drive-modes-tlssc`、
  `tesla-infoz-fsd-control`、`tesla-infoz-webcam-unlock`、`tesla-infoz-theater-video`、
  `tesla-infoz-ota-hide`、`tesla-infoz-smart-summon-utils`、`tesla-infoz-vent-intro`、`tesla-infoz-no-elon-odin`
- 3D 车模参考：`bzmaii/roadster-mod`（AMD / UE5）
