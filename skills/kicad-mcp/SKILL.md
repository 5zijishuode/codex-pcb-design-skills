---
name: kicad-mcp
description: 读取、建立和修改 KiCad 工程，检查 MCP、布线和仿真环境，保存后回读比对。 Read, edit and reopen KiCad projects.
---

[English](instructions.en.md) | [简体中文](SKILL.md)

**Language / 语言**　Honor the user's explicit language, then the language of their task. For a language-neutral request or the bilingual starter, use `PCB_SKILL_LANG` or the Windows UI language (Chinese → zh, otherwise en). Read [English operating instructions](instructions.en.md) for English tasks. Apply the same detailed constraints below, including linked technical references, in either language. Use the selected language for explanations, findings and deliverables. Pass `--lang en` or `--lang zh` to `pcb.cmd sim`. Keep identifiers, paths, units and raw evidence unchanged.

优先按用户指定语言，其次按任务语言作答。只有技能名或双语预设时依次参考 `PCB_SKILL_LANG` 和系统界面语言。中文环境用简体中文，其他环境用英文。以下中文规则及专项资料对两种语言同样生效，资料中的中文交付要求随本次语言选择调整。仿真时传入相应的 `--lang` 参数。

# KiCad 工具与读写约束

先解析本技能目录联接的真实目标，取 `skills` 的上级目录作为工具仓库。若仓库下已有 `.pcb/runtime.json`，优先用该仓库的 `pcb.cmd` 调用工具。将示例中的 Python、Node 和 kicad-cli 分别替换为 `pcb.cmd python`、`pcb.cmd node`、`pcb.cmd cli`，保留参数和工程工作目录。首次使用或工具异常时运行 `pcb.cmd doctor`。需要布线、仿真或本地桥接时用 `pcb.cmd route`、`pcb.cmd sim`、`pcb.cmd bridge`。只执行可信安装目录的命令。手工安装、缺项或升级见[环境说明](../../docs/setup.md)，缺少依赖时先完成可验证的范围。

**设计与复核**　确认活动板、库、层次页和未保存改动。对授权的设计写入后重新打开，核对文件版本、位号、网络、锁定项和实际几何。 按[设计与合理性复核](../pcb-design-workflow/references/design-review-zh.md)执行相关部分。由 Codex 操作工具，用户只需说明目标。

**功能与图面验收**　在副本上建立基线。用 KiCad 回读装配属性、受检引脚和位号，生成双面及逐层预览，打开并核实实际内容。 见[验收步骤与 GitHub 依据](../pcb-design-workflow/references/acceptance-zh.md)。

先查当前会话可用的 KiCad 工具及参数，读取目标 KiCad 版本、工程根、文件版本、变体和锁。已可用时复用现有连接。只审图优先用 CLI 或离线副本，禁止写回原件。遵循[共同约束](../pcb-design-workflow/references/constraints-zh.md)。

## 工具选择

- 手动配置时核实 `$env:KICAD_CLI`、`$env:KICAD_PYTHON` 的 pcbnew 和 Node.js。独立虚拟环境和 CLI 可能位于不同目录。脚本使用 KICAD_CLI、KICAD_PYTHON、KICAD_PROJECT、KICAD_MCP_SERVER 覆盖默认值。检查已注册的 kicad 服务，不自行重装或覆盖 Codex 配置。
- 批量操作在 [scripts](../pcb-design-workflow/scripts/README.md) 所在目录运行。仅在确需桥接时运行 `node mcp_bridge.mjs --server "<已核实的 dist/index.js>"`，默认监听本机 8791。用 `node mcp.mjs schema 工具名` 查参数。设置 KICAD_PROJECT 指向确定的 .kicad_pro，先 open，再用 `node mcp.mjs batch calls.json --open --save` 执行经检查的写入。只读不用 --save。PowerShell 优先传 JSON 文件。
- 保存生成器和本轮独立调用文件。先检查生成器退出状态、输入版本和输出时间。关键写入失败时停止该批次，核实磁盘和服务状态后再恢复，不能直接重放非幂等新增动作。

## 防止数据丢失

1. 核实 GUI 是否有未保存编辑、锁或其他写入者。离线修改和 MCP 保存前保留副本，确保只剩一个写入者。锁仍在时不删锁、不强关用户程序，改在副本上工作。外部写盘后重新 open_project，再继续 MCP。告知用户何时需重新载入。
2. 原理图多单元器件分单元定位和接线，核对隐藏电源脚。使用实际层次网络名，禁止机械地给所有网名加斜杠。查找网络返回空时停止该处写入，防止创建无网铜。避免按最近点删线，按 UUID 或完整端点、层和网络定位。
3. MCP 可能用页面坐标。脚本通常以板框左上为原点，单位 mm，向右和向下为正。转换时核对旋转、镜像、底面及偏移。圆弧或异形板使用真实轮廓。先用已知点核对，再批量写入。部分版本翻到底面时反向旋转，读回后只修正有偏差的器件。
4. 保持文件版本、库表、UUID 和层次关系。新增对象要有稳定且不冲突的标识。脚本写入后先用原生 CLI 解析副本，重新导出网表或运行 DRC，检查位号、数量、网络、朝向与图面。MCP 截断的错误列表不能代替完整报告。需要重填时区分内存检查与保存，`drc.mjs --refill` 会写板。

排错时按需查看[历史故障记录](../pcb-design-workflow/references/lessons.md)。涉及安装时参考 [MCP 上游](https://github.com/mixelpixx/KiCAD-MCP-Server)，按实际版本处理工具差异。

## 多层工具参考环境

使用 PowerShell，`$S = Join-Path $env:PCB_SKILL_ROOT 'skills'`，`$K = $env:KICAD_PYTHON`。从任意目录调用 `& $K "$S/pcb-routing/scripts/route_multilayer.py" --help` 和 `& $K "$S/pcb-current-check/scripts/multilayer_dc.py" --help`。使用 KiCad 10 Python，避免 WindowsApps 的 python 别名。多层脚本走本地 CLI 与 pcbnew，MCP 保持原注册。不要用 MCP 内存旧副本覆盖候选。

- 工程工具目录 $env:PCB_SKILL_ROOT/tools 下的 fastroute-0.2.0/fastroute.exe 是 FastRoute 0.2.0 Windows x64。官方 ZIP 的 SHA-256 为 f39a49621c0c70a1402b8ec82cff8080c4ad961f25e545c159d3bf269414cdaf。导入脚本还检查 exe 哈希。版本变化需重新验证。
- 可选依赖 kicad-mcp-2.10.0/runtime/freerouting.jar 为 Freerouting 2.6.0，复用同目录 Temurin 25 JRE。命令行关闭 GUI、API 和匿名分析。FastRoute 走独立脚本，不能把它当成 JAR 注册。引擎生成的 SES 必须导回副本。
- 多层求解依赖 KiCad Python 的 pcbnew、NumPy、PyMuPDF、Pillow、sexpdata，以及 $env:PCB_SKILL_ROOT/tools/pcb-dc 的 SciPy 1.17.1 与 PyAMG 5.4.1。依赖仅在脚本进程加载。异常时报告具体组件与日志。版本、路径或平台不符先核实，不要擅自替换系统 Python、Java 或改全局 PATH。

## 专项仿真与模型核对

**抗扰度代办**　检查可选工具目录与宿主 Python，瞬态及传导调用 ngspice 并用 spicelib 读取原始波形，辐射抗扰使用 openEMS。只用可信模型。遇到问题先查 solver.log、error.log、输入文件哈希和求解状态。环境自检与用户工程分开。 按[抗扰度建模与验证](../pcb-design-workflow/references/immunity-zh.md)执行。由 Codex 运行，按所选语言交付结果，不要求用户配置工具。

**机箱与电磁兼容**　核对 tools/FDS/firemodels 下 FDS6/bin/fds_openmp.exe、bin/mpi 和 SMV6/smokeview.exe。用 KiCad Python 启动 run.py，仅在子进程设置 MPI 与 OpenMP 路径。保留 openEMS 独立 Python 绑定，检查 solver.log、solve.log 与入射波。复测先跑 advanced.json，再运行 tests/check_advanced.py。 参见[仿真输入与验收说明](../pcb-design-workflow/references/enclosure-emc-zh.md)。

**三维分析职责**　从 $env:PCB_SKILL_ROOT 运行 tests/check_3d.py。核对工具版本、日志、输入哈希和可用内存。用 KiCad 3.11 宿主调用 run.py，CSXCAD 绑定由 csx_worker.py 单独加载。不要将两套 NumPy 混入同一解释器。检查 PCB 保存状态，只读副本、内存重填，禁止把测试板保存到用户工程。 按[三维仿真说明](../pcb-design-workflow/references/3d-zh.md)执行。

在仓库根目录执行测试，用 $env:KICAD_PYTHON 调用 tests/selftest.py。核查 tools/ngspice/Library/bin/ngspice_con.exe -v、tools/rf 的 scikit-rf，以及 tools/pcb-dc 的 SciPy 与 PyAMG。不要切换系统 PATH。外部脚本只读源文件，保存未提交编辑后再读。目录移动需同时更新链接和相对路径。 操作细节见[仿真工作流](../pcb-design-workflow/references/simulation-zh.md)。
