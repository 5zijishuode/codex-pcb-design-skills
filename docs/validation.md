# 验证记录与复现

Languages: [English](validation.en.md) | **[简体中文](validation.md)**　·　[项目首页](../README.md)

发布前在 Windows x64、KiCad 10.0.8 的本地环境中执行。以下均为合成样板或独立电路。工具和路径见[环境说明](setup.md)，示例启动命令从仓库根目录运行。

## v1.1.0 双语验证

执行下方三组完整示例后，运行 `.\pcb.cmd python .\tests\check_languages.py`。检查语言选择、HTML 转义、两种语言的表格数值、图表和文件链接，覆盖 16 个任务。`report.html` 为所选语言，`report.zh.html` 与 `report.en.html` 可离线互切。抗扰度回归同时检查两种语言下浪涌正负极性的预期超限。

## v1.0.0 安装验证

- 在 Windows x64 的独立目录测试，强制忽略系统已装工具，使用带中文及空格的路径，验证 KiCad 10.0.8、Python 环境、双布线器、MCP 后端与求解器。另测保留已有 KiCad 和 Node 的 Core 安装、缓存离线安装与重复运行。
- 在隔离的 Codex 会话中通过 `skills/list` 读取目录联接，确认 8/8 被发现并启用，加载错误为 0。测试覆盖桌面环境附带的 CLI 与独立 CLI 0.180.0。
- `doctor` 检测当前安装，`--review` 还会实际启动 MCP Python 后端并运行六层板回归。独立的安装器测试只操作临时目录，覆盖锁文件、缓存校验、解包路径、失败回退、保护已有目录与安装卸载。

```powershell
.\pcb.cmd doctor --review
.\pcb.cmd python .\tests\check_installer.py
```

下面的命令用于通过一键安装配置的环境。手工环境可以将 `.\pcb.cmd python` 换为已配置好的 KiCad Python。

## 不依赖仿真器的检查

```powershell
.\pcb.cmd review
```

1. 对 [六层板的三个修订版](../examples/design-review) 分别在临时副本运行原生 PCB DRC 和独立几何检查。确认读取前后输入板的文件摘要一致。
2. 原版线宽不满足演示目标。第二版加宽后，引入间距违规。第三版调整拐点并补位号，DRC 错误、警告和未连接均为 0。该例只有 PCB，未核对原理图一致性。
3. 对 8 个指定端点执行改版回归。故意把 J1.1 的预期网络改为 POWER，应识别连接不符。另一次指定不存在的 J1.77，应显示待验证。完整功能验证仍需独立设计依据与样机。
4. 输出见[几何记录](../examples/design-review/geometry.md)、[连接检查](../examples/design-review/review.md)与[装配属性](../examples/design-review/assembly.csv)。装配表使用页面坐标，不可直接送贴片机。

## 双引擎布线对照

下例限定 3 个尚未布线的信号网，并保护已有 POWER 线段。安装相应工具后执行。

```powershell
$out = Join-Path $PWD ('reports/route-' + [guid]::NewGuid().ToString('N'))
.\pcb.cmd route .\examples\routing\route6.kicad_pcb --net SIG0 --net SIG1 --net SIG2 --layers 'F.Cu,In2.Cu,In3.Cu' --engine both --passes 8 --timeout 150 --out $out
```

| 本次试布 | 未连接 | 新增线长 | 新增过孔 | DRC 错误 |
|---|---:|---:|---:|---:|
| 输入样板 | 3 | — | — | 0 |
| FastRoute | 0 | 80.48 mm | 6 | 0 |
| Freerouting | 0 | 82.49 mm | 6 | 0 |

统计对象为该次运行的本地候选，结果可能随工具版本和搜索过程变化。候选写入独立目录。选用前仍须核对警告与忽略项、图板一致性、实铜回流和性能要求。请勿将示例网络名称、层或宽度当作产品默认值。

## 16 类分析的复现

先完成所需工具的配置。未装齐依赖时，可在单组命令后追加 `--only` 和下表中的一个任务名，如 `--only transient`。每次运行在 `reports/` 创建独立目录，先看 `report.html`，再核对 `summary.json`、`inputs.json` 和求解日志。

```powershell
.\pcb.cmd sim --demo
.\pcb.cmd sim --config .\examples\demo\advanced.json
.\pcb.cmd sim --config .\examples\immunity\immunity.json
```

| 输入 | 任务 | 发布前结果 |
|---|---|---|
| [基础组](../examples/demo/simulation.json) | `electrothermal`、`transient`、`si`、`cfd3d`、`junction`、`em3d` | 6 项均有结果，退出码 0 |
| [机箱与电磁组](../examples/demo/advanced.json) | `enclosure`、`natural`、`sparams`、`emc`、`conducted` | 5 项均有结果，退出码 0 |
| [抗扰度组](../examples/immunity/immunity.json) | `rs`、`cs`、`esd`、`eft`、`surge` | 5 项均有结果，浪涌按设计触发超限，退出码 1 |

退出码 0 表示已算项目没有已知超限，仍需读警告及未设限项。1 表示存在超限。2 表示有项目未验证或参数错误。不同的算例不能合并为同一块板的结论。

### 从报告看风险

- 基础算例在给定热源和对流条件下，环境温度为 25 °C，计算峰值板温约 72.09 °C。该数值对应电热示例的板温，不能当作芯片结温。
- 两端口算例逐端口激励，2 至 5 GHz 共取 121 个频点。下图展示 S11、S21，采样无源性检查只覆盖已计算的频点。

![openEMS 两端口示例的 S11 与 S21](images/network.png)

- 保护电路采用 ±500 V 组合波、10 Ω 附加串联阻抗。正负极性下后级引脚峰值绝对值约 13.62 V，超出演示限值 8 V 约 5.62 V。下一步应复核器件动态钳位特性和实际回路。测试程序预期看到超限，因此这条回归检查可以通过。

![浪涌正极性示例的引脚电压、钳位电压、保护支路与注入电流](images/surge.png)

### 用数值检查防止回归

```powershell
.\pcb.cmd python .\tests\selftest.py
.\pcb.cmd python .\tests\check_3d.py
.\pcb.cmd python .\tests\check_advanced.py
.\pcb.cmd python .\tests\check_immunity.py
.\pcb.cmd python .\tests\check_immunity_report.py
```

第三、五条分别依赖上面完整的机箱与抗扰度报告。前四个脚本记录了 10、12、18、23 个数值或边界检查项，合计 63 项。第五个脚本另查文件关联、输入摘要、正负极性、实际脉冲覆盖和报告中的预期超限。各组精简记录见[回归基准](reference-results.json)。不同机器上的浮点值可能略有差异，判定以各测试脚本的容差和条件为准。

仿真包含线性小信号、简化温度模型、无源板及端口激励等假设。实际模型适用范围见各专项文档，不能由这些算例推断产品通过 EMC 认证或符合量产要求。
