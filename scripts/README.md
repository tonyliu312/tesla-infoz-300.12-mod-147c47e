# scripts/

本目录是 300.12 移植时使用的离线工具，路径按原工程的 Windows 工作区写成：

```text
D:\肥鱼\infoz-300.12-mod-20261230\
  orig_300_12\            # 9 个 300.12 原厂文件
  patched_300_12\         # 输出
  scripts\
```

## 文件

| 文件 | 作用 |
|---|---|
| `elfkit.py` | ELF 加载、VA/file-offset 映射、`.dynsym` 定位、capstone 反汇编与 stub 解析 |
| `port_300_12.py` | 按导出符号 + 指令签名重定位 103 条补丁，写出 `patched_300_12` 下 4 个 ELF 与 `patches_300_12.json` |
| `verify_300_12.py` | 核对 9 个原厂基线、103 条补丁字节、改动范围、odin 产物、整包 SHA256SUMS |
| `verify_apviz_300_12.py` | 核对 lane-smooth 库（18 处 legacy dd、10 条 route、路口相机、新 RX 段）与 zip（3899 条目、4 个改动 CRC） |
| `lane_smooth_300_12/` | 改过的 upstream 构建源码：`native.py` 的 SHA 改为 300.12 原库 `101d587f…`、zig 路径由 `ZIG` 环境变量覆盖；`smooth.py`、`lane_smooth.c` 保持上游逻辑 |

## 依赖

- Python 3.12 + `pyelftools` + `capstone`（`verify_apviz` 另需 `keystone-engine`）
- lane-smooth 构建：zig 0.13.0（`zig cc -target x86_64-linux-gnu.2.31`）
- 原厂输入：`orig_300_12/libApVizGodot.so.1.0.0`、`orig_300_12/ap_visualization.zip`

## lane-smooth 重建（Windows 注意非 ASCII 路径）

zig 0.13.0 在含中文的路径上会报 `AccessDenied`，本次在 ASCII 路径（如 `C:\infoz30012`）构建：

```sh
set CARRAW_ROOT=C:\infoz30012\work
set CARRAW_VIZ=C:\infoz30012\orig\libApVizGodot.so.1.0.0
python _build_ca.py                    # 18 处 dd + lane_smooth 代码页 + 10 条 route
python junction_camera.py --side-min 2 # 路口鸟瞰
set CARRAW_ROOT=C:\infoz30012\work
python _build_cz.py                    # shader/配色 zip
```

`test_smooth.c` 可用同一 zig 在本地编译运行（8 项 PASS）。

## 说明

`port_300_12.py` 里的 300.12 内部偏移（Boombox、加速档位、TLSSC 位图、AP 限速、USS、smart-summon、
OTA 等）是对 300.12 反汇编后人工确认的结果，逐条见 `patched_300_12/patches_300_12.txt`。
