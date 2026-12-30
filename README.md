# Codex PCB 设计与验证工具集

Languages: [English](README.en.md) | **[简体中文](README.md)**

**[下载 v1.1.1 正式版](https://github.com/5zijishuode/codex-pcb-design-skills/releases/tag/v1.1.1)**　·　[Windows 单文件安装器](https://github.com/5zijishuode/codex-pcb-design-skills/releases/download/v1.1.1/Install-Codex-PCB-v1.1.1.cmd)　·　[完整项目 ZIP](https://github.com/5zijishuode/codex-pcb-design-skills/releases/download/v1.1.1/Codex-PCB-v1.1.1-windows-x64.zip)　·　[更新记录](CHANGELOG.md)

用中文把硬件需求交给 Codex，围绕 **KiCad 10** 完成原理图、PCB 布局布线、工程审查、仿真与制造资料准备。8 个技能共用一个入口 `$pcb-design-workflow`，可以从零设计，也可以接手已有工程的某一步。

**开发环境模型**　GPT-6.3 Astra（Codex 配置标识 `gpt-6.3-astra`）

**验证环境**　Windows x64 · KiCad 10.0.8 · KiCad Python 3.11 · MIT

[安装和依赖](docs/setup.md) · [直接复制口令](docs/prompts.md) · [六层板案例](examples/design-review/案例说明.md) · [仿真与测试记录](docs/validation.md) · [来源与授权](THIRD_PARTY.md)

**中英文自动识别**　8 个技能跟随任务语言。安装和仿真默认检测 Windows 界面语言。新版 HTML 报告顶部可离线切换中英文，无需重算。[语言设置与升级](docs/setup.md)

## 第一次怎么用

**Windows 10/11 x64，任选一种方式即可。** 首次完整安装需要联网。从空环境起步约下载 1.9 GB，建议预留 12 GB 本地空间。已有兼容工具会优先复用。

| 想怎么装 | 操作 |
|---|---|
| 双击安装 | 下载 [Install-Codex-PCB-v1.1.1.cmd](https://github.com/5zijishuode/codex-pcb-design-skills/releases/download/v1.1.1/Install-Codex-PCB-v1.1.1.cmd)，核对[校验值](https://github.com/5zijishuode/codex-pcb-design-skills/releases/download/v1.1.1/SHA256SUMS.txt)，双击。程序放在 `%LOCALAPPDATA%\CodexPCB\Codex-PCB-v1.1.1`。 |
| 指定盘符 | 下载[完整项目 ZIP](https://github.com/5zijishuode/codex-pcb-design-skills/releases/download/v1.1.1/Codex-PCB-v1.1.1-windows-x64.zip)，**先全部解压**到长期保留的目录，再双击 `一键安装.cmd` 或 `setup.cmd`。 |
| 已经克隆仓库 | 更新到正式版本后，在仓库根目录运行 `.\setup.cmd`。按需使用 `.\setup.cmd -Profile Core` 只装设计工具。 |

安装器检查同名技能，按需配置 Codex CLI、KiCad 10、Python、Node.js、KiCad MCP、两套布线引擎和仿真工具。自检还会用示例板验证 DRC 和引脚连接。看到 **Codex Skills 8/8** 和 **安装就绪**（英文为 **Ready**） 后，新开 Codex 对话。如果电脑上没有桌面应用，可把工程目录拖到 `启动Codex.cmd` 上使用命令行。首次登录由本人完成。

> 安装器和 ZIP 都不包含第三方软件。安装时从上游获取锁定版本，工具和下载缓存保存在本地。已有同名技能会在下载工具前提示冲突。不要在首次安装后移动或删除安装目录。遇到网络、权限或版本问题，请查看[安装与排障](docs/setup.md)。

### 直接让 AI 开始设计

打开目标工程或附上工程路径。把下列任务发给 Codex。

```text
$pcb-design-workflow 请根据当前原理图完成 PCB，保留板框、安装孔和锁定接口。
先解释层数、供电、回流和关键器件的位置，再在副本里完成布局布线和铺铜。
检查正反面丝印、极性、装配空间及制造约束，运行 ERC、DRC 和图板一致性检查。
按风险选择仿真，修正后复查。交付可编辑工程、预览图、中文报告和需要样机确认的项目。
```

只想审查时说“**只读审板，按风险排序，不改原件**”。只想仿真时直接描述现象，例如“继电器动作时控制板重启，先检查电源和复位线”。只有截图时，先做可见部分审查，精确测量需要源工程。

## 为什么要把设计和验证放在一起

一块六层示例板的原生 DRC 没有错误，但 `SIG0` 仍低于项目约定的最小线宽。单纯加宽又挤占了邻网间距。工作流把项目要求、实际铜面、改版差异和原生规则分别核对，能看出两次判断为什么不同。

| 六层测试板 | SIG0 最小线宽 | DRC 错误 | 复核结果 |
|---|---:|---:|---|
| 原始版本 | 0.20 mm | 0 | 低于本例 0.25 mm 目标 |
| 只加宽 | 0.25 mm | 1 | 到 SIG2 过孔的间距缩到 0.1857 mm，低于 0.20 mm |
| 调整内层拐点、补齐丝印 | 0.25 mm | 0 | 未连接为 0，保留 2 个过孔，线长增加约 0.085 mm |

[三个可编辑版本与检查记录](examples/design-review) · [一条命令复现](docs/validation.md)

| KiCad 正面预览 | 六层电热示例 |
|:---:|:---:|
| ![走线测试板的正面预览](examples/design-review/top.png) | ![独立六层电源板的分层温度场](docs/images/temperature.png) |

这两幅图来自不同的合成算例。示例尺寸不应直接套用到产品。

## 设计时重点检查什么

- **功能有依据。** 对照需求和器件资料，由原理图追到封装焊盘与实际网络，逐项核对电源、启动、复位、调试、通信和保护。把缺资料、超限和待实测分开。
- **布局与走线能解释。** 比较层数、参考面和供电分配，检查去耦回路、换层回流、内层缩颈、铜损及压降。允许试布的网络可分别交给 FastRoute 和 Freerouting，再比较候选。
- **图面便于装配。** 逐页检查原理图，逐层查看实铜和走线，复查多余折返、泪滴实填、位号归属、方向、极性与遮挡。电气和机械要求优先于对齐。
- **改版可以回查。** 将源工程留在原处，按版次保存副本。记录输入摘要、实际测量值、检查结果和受影响的网络。导出时比对装配变体、BOM、贴片坐标和制造层。

## 8 个技能的分工

| 技能 | 主要任务 |
|---|---|
| [pcb-design-workflow](skills/pcb-design-workflow/instructions.en.md) | 总入口。判断设计、续画、审查、改版、仿真或生产资料范围 |
| [kicad-mcp](skills/kicad-mcp/instructions.en.md) | 工具检测、项目读写、编辑冲突处理和保存后回读 |
| [pcb-schematic](skills/pcb-schematic/instructions.en.md) | 选型、原理图、引脚与封装映射、网表检查 |
| [pcb-placement](skills/pcb-placement/instructions.en.md) | 机械边界、功能分区、器件布局、热源和散热路径 |
| [pcb-routing](skills/pcb-routing/instructions.en.md) | 多层布线、参考面、实铜、差分、高速通道及自动布线候选 |
| [pcb-current-check](skills/pcb-current-check/instructions.en.md) | 供电和回流、过孔、压降、电热、结温和保护器件余量 |
| [pcb-verify](skills/pcb-verify/instructions.en.md) | ERC、DRC、图板一致性、几何和装配差异、仿真证据 |
| [pcb-fab-export](skills/pcb-fab-export/instructions.en.md) | Gerber、钻孔、BOM、贴片坐标和制造交付复核 |

## 16 类可选分析

| 场景 | 能计算的项目 | 配置与方法 |
|---|---|---|
| 电路及信号 | 电热耦合、开关瞬态、信号完整性与眼图 | [电路和电热](skills/pcb-design-workflow/references/simulation-zh.md) |
| 三维与热 | 三维风冷与稳态结温、瞬态结温、PCB 三维电磁模型提取 | [三维模型](skills/pcb-design-workflow/references/3d-zh.md) |
| 机箱与电磁 | 机箱湍流与强迫通风、自然对流、宽带 S 参数、辐射发射、传导发射频谱 | [机箱和发射](skills/pcb-design-workflow/references/enclosure-emc-zh.md) |
| 抗扰度 | 射频辐射、射频传导、ESD 静电放电、EFT 脉冲群、组合波浪涌 | [抗扰度与保护](skills/pcb-design-workflow/references/immunity-zh.md) |

模型负责理解需求、安排工具、解释证据。数值来自 KiCad、本地分析脚本及 ngspice、openEMS、FDS 等求解器。仓库不捆绑模型权重、账号、密钥或第三方软件，也不会替你切换模型。实际使用的模型以当前 Codex 会话为准。

> **验证边界**　提交的案例用于演示和代码回归。只有 PCB 时不能确认图板一致性。仿真只能覆盖已建模条件，样机启动、固件行为、实际线束与整机 EMC 仍需实测。生产交付需要核实板厂工艺和未关闭风险。

## 许可与贡献

项目按 [MIT](LICENSE) 发布，保留[基础工作流及参考项目的来源声明](THIRD_PARTY.md)。欢迎用脱敏的最小工程、工具版本、预期与实际结果报告问题。请勿提交客户图纸、受限模型、密钥或未经清理的日志。
