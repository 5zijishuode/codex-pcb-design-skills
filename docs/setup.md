# 安装、工具与卸载

## 交给 Codex 代办

把下面的话发到你要使用的 Codex 环境里。

> 请检查这个仓库的安装脚本和已有同名技能，在 Windows 上安装 https://github.com/5zijishuode/codex-pcb-design-skills 。保留已有配置，不覆盖重名目录。先验证 8 个技能能被发现。若已有 KiCad 10，再在临时目录运行 tests/check_review.py。只有我需要相应分析时才配置可选工具，告诉我哪些可以直接运行。

## 技能注册

Windows PowerShell 中在仓库根目录运行。目录需保留，移动仓库前先解除链接。

```powershell
.\install.ps1 -WhatIf
.\install.ps1
```

- 默认在 `$HOME\.agents\skills` 为每个技能创建一个目录联接。使用目录联接是为了保留同级技能、分析脚本、示例和仓库之间的相对路径。运行前应先阅读脚本。请遵循本机脚本执行策略。
- 只对一个项目生效时，可用 `.\install.ps1 -SkillsDir '项目绝对路径\.agents\skills'`。不要把联接提交到自己的项目仓库。
- 重复运行会跳过指向本仓库的联接。默认安装发现旧版 `.codex\skills` 或目标目录中有冲突名称时，先核对现有安装。不要直接删除旧工程。
- 若不使用脚本，按 [Codex 官方技能说明](https://developers.openai.com/codex/skills/) 分别将 `skills` 下的八个目录链接到技能发现目录。只复制总入口会丢失其余技能及示例。
- 新开会话输入 `$pcb-design-workflow` 验证。若列表未刷新，重启 Codex 再查看。卸载用 `.\install.ps1 -Uninstall`，自选目录时同时传原来的 `-SkillsDir`。只解除指向本仓库的联接，保留代码、工具和工程。

## KiCad 基础环境

已验证的环境是 Windows x64、[KiCad 10.0.8](https://www.kicad.org/download/windows/)、其随附的 Python 3.11.5 和 Node.js 18 或以上版本。其他系统的指令可以参考，原生求解器和启动脚本需按平台适配。

从仓库根目录执行下列命令。若 KiCad 安装在别处，只需把第二行改成实际 bin 目录。这些变量只作用于当前进程及其子进程。新会话中由 Codex 重新定位路径。`PCB_SKILL_ROOT` 指向完整仓库的根目录。

```powershell
$env:PCB_SKILL_ROOT = (Get-Location).Path
$bin = Join-Path $env:ProgramFiles 'KiCad\10.0\bin'
$env:KICAD_CLI = Join-Path $bin 'kicad-cli.exe'
$env:KICAD_PYTHON = Join-Path $bin 'python.exe'
& $env:KICAD_CLI version
& $env:KICAD_PYTHON -c "import pcbnew, sys; print(pcbnew.GetBuildVersion(), sys.version)"
& $env:KICAD_PYTHON .\tests\check_review.py
```

如果只审板，最后一条自检不需要 MCP、路由引擎或热仿真工具。脚本对示例副本跑 KiCad 规则检查，并核对三版几何与八个端点。若没有 KiCad，仍可从需求、资料或截图做有限范围审查，不能声称已经执行设计规则检查。

## 根据任务准备可选工具

外部软件不随仓库分发。默认工具根为 `<仓库>\tools`，也可以把 `$env:PCB_SKILL_TOOLS` 设为已有依赖目录的**绝对路径**，例如 `$env:PCB_SKILL_TOOLS = 'E:\PCB-Tools'`。下表路径相对该目录。请按相应软件的官方渠道取得匹配版本，保留完整依赖和许可。

|任务|参考环境和路径|
|---|---|
|MCP 交互编辑|[KiCAD-MCP-Server](https://github.com/mixelpixx/KiCAD-MCP-Server)。如已有可用服务，直接复用。需要脚本桥接时，明确传 `--server` 或 `KICAD_MCP_SERVER`，指向可信 dist/index.js。桥接只绑定本机回环接口，使用完关闭进程。|
|几何与渲染|KiCad Python 的 pcbnew、PyMuPDF、Pillow、sexpdata、NumPy。参考层扫描另需 Shapely 2.1+，可用 `--pylib` 指定包路径。|
|自动布线|[FastRoute 0.2.0](https://github.com/parisxmas/fastroute) 的受检程序默认位于 `fastroute-0.2.0/fastroute.exe`，可用 `FASTROUTE_EXE` 指向经验证的同版本二进制。[Freerouting 2.6.0](https://github.com/freerouting/freerouting) 和 Java 25 分别用 `FREEROUTING_JAR`、`FREEROUTING_JAVA` 指向 JAR 和 java.exe。可只装一个引擎并指定 `--engine`。|
|直流与电热|`pcb-dc/` 放 SciPy 1.17.1、PyAMG 5.4.1，搭配主解释器的 NumPy 2.4.6。|
|信号完整性|`rf/` 放 scikit-rf 2.3.0、pandas 2.3.3 和兼容依赖。|
|开关瞬态与抗扰度|[ngspice 41](https://ngspice.sourceforge.io/) 使用 `ngspice/Library/bin/ngspice_con.exe` 及同一发行版的 `share/ngspice`。抗扰度原始数据读取另需 `immunity/` 下的 spicelib 1.6.4 与依赖。|
|风道、几何提取|`cfd/` 含 lbmpy 1.4、pystencils 1.4、Numba 0.64、llvmlite 0.46、Shapely 2.2。可参考 [pystencils 配置示例](pystencils-local.json)，复制到 `cfd/pystencils-local.json`。|
|机箱散热|[FDS 6.11.2](https://github.com/firemodels/fds/releases/tag/FDS-6.11.2) 的 `FDS/firemodels/FDS6/bin/fds_openmp.exe` 和配套 MPI 目录。Smokeview 6.11.3 可选。|
|宽带提取与辐射|[openEMS 0.0.36](https://github.com/thliebig/openEMS-Project/releases/tag/v0.0.36) 放在 `openEMS/openEMS.exe`。`openEMS/py/` 放 CPython 3.11 绑定、CSXCAD 0.6.3、NumPy 1.26.4、SciPy 1.13.1 和 h5py 3.12.1，由专用子进程加载。|

这些版本来自已运行的参考环境，未覆盖所有平台与版本组合。使用与 KiCad Python ABI 一致的包，避免把多个版本的 NumPy 装进同一解释器。不要把这些目录永久加入系统 PATH。中文绘图默认使用 Windows 微软雅黑，仿真绘图函数支持 `PCB_SKILL_FONT` 指向可用的中文字体文件。

## 文件与信任边界

- 在目标板的工程副本工作，保留原图和未提交编辑。`projects/`、`reports/`、`tools/` 和测试输出默认不进 Git。切勿把本机真实项目作为社区示例提交。
- 只对可信工程、器件模型和经过审阅的扁平 SPICE 网表执行脚本。不要运行别人提供的未知服务、项目命令或安装脚本。命令示例中的 `--save`、`--apply`、重填和导出选项可能写文件。
- 错误报告有时包含原始路径、器件数据和网络名称，分享前先脱敏。求解器找不到时，核对实际目录与版本，保留未验证项。
