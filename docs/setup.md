# Windows 一键安装与使用

Languages: [English](setup.en.md) | **[简体中文](setup.md)**　·　[项目首页](../README.md)

适用于 Windows 10/11 x64、本地 NTFS 目录和 Windows PowerShell 5.1。首次从空环境安装约下载 1.9 GB，含第三方程序、Python 包、MCP 构建缓存及 KiCad 模型库，建议预留 12 GB。已有兼容工具会降低下载量。系统没有 Python、Node.js、Java、Git 或 winget 也能开始安装。

## 语言设置与升级

- 安装器和报告入口默认识别 Windows 界面语言，中文环境使用简体中文，其他环境使用英文。8 个技能优先遵循明确的语言要求，再根据任务语言回答。调用名不变，Codex 菜单同时显示中英文。
- 单次安装可用 `.\setup.cmd -Language zh` 或 `.\setup.cmd -Language en`。使用单文件下载器时把 `-Language zh` 或 `-Language en` 放在最前面。仿真可用 `.\pcb.cmd sim --demo --lang zh` 或 `--lang en` 指定首页。参数优先于当前终端的 `$env:PCB_SKILL_LANG = 'zh'` 或 `'en'`，设为 `'auto'` 恢复自动检测。不改系统全局设置。
- 打开 `report.html`，点击顶部 **English** 或 **简体中文**。两种语言的页面和图表来自同一次计算，离线查看请保留整个报告目录。程序字段、原始求解日志及用户数据保留原文。部分技术参考资料和工程审查脚本仍使用中文。
- **从 v1.0.0 或 v1.1.0 升级**　先备份工程。在旧安装目录运行 `.\setup.cmd -Uninstall` 解除旧技能联接，再把 v1.1.1 安装到单独的目录。项目级安装需沿用对应的 `-SkillsDir`。安装器会保护无关的同名技能。要同时保留旧版联接，可另外指定项目级技能目录。

## 选一个入口

### 双击安装到当前用户目录

1. 打开 [v1.1.1 正式版](https://github.com/5zijishuode/codex-pcb-design-skills/releases/tag/v1.1.1)，下载 `Install-Codex-PCB-v1.1.1.cmd`。仅运行可信来源的安装器。可以对照发布页的 `SHA256SUMS.txt` 检查下载文件。
2. 双击安装器。它会下载并校验对应版本的 ZIP，安装到 `%LOCALAPPDATA%\CodexPCB\Codex-PCB-v1.1.1`。再次运行会对照压缩包核对已有源文件，发现手工修改时保留原文件并停止。
3. 等到出现 `Codex Skills 8/8` 和 `安装就绪`（英文为 `Ready`）。新开一个 Codex 对话，输入 `$pcb-design-workflow`。没有桌面应用时，可以将工程文件夹拖到安装目录中的 `启动Codex.cmd`。首次使用需要本人登录具备相应权限的账号。

### 安装到指定盘符

下载同一发布页的 `Codex-PCB-v1.1.1-windows-x64.zip`，先**全部解压**到长期保留的本地目录，例如 `D:\PCB`。打开含 `README.md` 的那一层，双击 `一键安装.cmd`。也可以直接运行同目录的 `setup.cmd`。安装后要保留目录，因为技能通过目录联接引用脚本和示例。

选择上述任意一种即可。ZIP 包含本项目的脚本、规则和示例，首次安装仍需下载外部工具。首次启动时可按所在组织的策略审阅脚本。安装器没有代码签名，不需要关闭安全软件或永久修改脚本执行策略。

## 安装完成后直接对 Codex 说

> $pcb-design-workflow 先运行工具自检，再在副本里审查我的 KiCad 工程。请核对原理图、布局、板层、供电、回流和走线，指出影响功能和装配的风险。先提供改进方案，保留原始文件。

[从零设计、续画和仿真口令](prompts.md) · [用六层板检查安装与复现仿真](validation.md)

Codex 负责组织工具、读回工程和解释证据。开发环境使用 GPT-6.3 Astra（`gpt-6.3-astra`）。安装器不包含账号或模型，不会改动模型设置、代为登录或购买服务。实际可用模型取决于所在的 Codex 会话。

## 安装器具体做什么

1. 检查 8 个技能的源文件、默认 `$HOME\.agents\skills` 和旧版 `$HOME\.codex\skills` 中的同名项目。已有非本目录的技能会阻止注册。按项目指定 `-SkillsDir` 时只检查该目标。单文件入口会先取得本项目 ZIP，再运行这一步。
2. 通过官方 Python 嵌入包启动独立安装环境，检测已装 CLI、环境变量、注册表和工具目录。兼容的 KiCad 需要 10.0.x、64 位 CPython 3.11、pcbnew 和 pip。缺失时解出独立 KiCad 和库文件，已有系统安装保持不变。
3. 从[版本锁文件](../installer/dependencies.lock.json)指定的上游地址下载。先核对长度与 SHA-256，再解压或交给 pip 进行本地安装。MCP 使用固定源码包内的 npm 锁文件，检查 HTTPS 来源和 SHA-512 完整性字段，禁用安装生命周期脚本。各工具在临时目录完成构建，再移入目标位置。
4. 检查命令行、Python 模块、字体、路由程序、MCP 后端与对应求解器，运行六层示例板 DRC 和引脚回归。通过后再建立 8 个目录联接，并逐一核实目标。已有有效联接会复用。注册失败时回退本轮已创建的联接。
5. 运行工具时，`pcb.cmd` 只给当前子进程提供所需路径。安装器不改写系统 PATH、系统 Python、全局 npm 包、Codex 配置或其他工程。不默认启动常驻 HTTP 服务。需要交互编辑时，可按技能说明使用 `pcb.cmd mcp` 或仅限本机的 `pcb.cmd bridge`，使用完关闭。

## 默认安装哪些工具

| 功能 | Core 和 Full 都包含 |
|---|---|
| Codex 与安装环境 | 优先复用 Codex CLI，缺失时安装独立版 0.180.0。安装脚本使用 Python 3.14.11 和按需取得的 7-Zip 26.06。 |
| 原理图、PCB 和制造资料 | KiCad 10.0.8、kicad-cli、符号、封装和三维模型库。已装兼容 KiCad 时沿用它提供的库，自定义库需随工程提供。 |
| 编程和交互 | 基于 KiCad Python 的独立环境、Node.js 24.24.0、KiCad MCP 2.10.0。兼容的现有 Node.js 22、24、26 需带 npm。 |
| 几何和多层载流 | NumPy 2.4.6、Shapely 2.2.0、PyMuPDF、Pillow、SciPy 1.17.1、PyAMG 5.4.1 等。没有可用中文字体时下载 Noto Sans CJK SC 2.004 供本工具使用。 |
| 自动布线 | FastRoute 0.2.0、Freerouting 2.6.0 和 Java 25。每份候选仍需回读、检查未连接和 DRC。 |

| 功能 | Full 增加的工具 |
|---|---|
| 电热、信号完整性、瞬态及抗扰度 | scikit-rf、pandas、ngspice 41、spicelib、Matplotlib 等 |
| 三维风道、结温和机箱散热 | lbmpy、pystencils、Numba、FDS 6.11.2、Smokeview 6.11.3 等 |
| 模型提取、宽带 S 参数与电磁仿真 | openEMS 0.0.36、CSXCAD 0.6.3，独立子进程使用 NumPy 1.26.4、SciPy 1.13.1 及 h5py |

安装依赖和运行示例不能确认真实产品功能或认证结果。用户仍需提供项目的器件数据、约束、模型、工况及需要验收的指标。见[使用范围](validation.md)和[上游来源](../THIRD_PARTY.md)。

## 常用命令

下列命令从安装目录的 PowerShell 执行，按需选择一条。已安装的用户也可以让 Codex 代为执行。

| 命令 | 用途 |
|---|---|
| `.\setup.cmd -WhatIf` | 预览范围并检查技能冲突，不下载、不写入 |
| `.\setup.cmd -Profile Core` | 只配置设计、审板、双引擎布线和多层供电分析 |
| `.\setup.cmd -Profile Full` | 完整安装，或在 Core 基础上补齐仿真。双击的默认值 |
| `.\setup.cmd -SkillsOnly` | 只注册 8 个技能，沿用已有手工配置 |
| `.\setup.cmd -Check` 或 `.\pcb.cmd doctor` | 查看当前安装的工具和技能状态 |
| `.\pcb.cmd doctor --review` | 附加 MCP 后端启动与六层板回归 |
| `.\pcb.cmd codex` | 进入 Codex CLI，首次使用按提示登录 |
| `.\pcb.cmd review` | 在临时目录复现示例板检查 |
| `.\pcb.cmd sim --demo` | 运行基础仿真，输出到 `reports` |
| `.\pcb.cmd --help` | 查看布线、工程脚本、MCP 等调用方式 |
| `.\setup.cmd -Offline -Repair ngspice` | 仅从已有缓存重建受管理的 ngspice，并重新验证整个环境 |
| `.\setup.cmd -Uninstall` | 仅移除此安装目录对应的技能联接 |

### 自定义和离线安装

```powershell
.\setup.cmd -SkillsDir 'E:\Board\.agents\skills' -ToolsDir 'E:\PCBTools' -CacheDir 'E:\PCBCache'
```

- `-SkillsDir` 仅对指定目录注册，适合已有同名全局技能的用户。之后重新安装、修复或卸载时传入相同的 `-SkillsDir`。不要将联接提交到工程仓库。
- `-ToolsDir` 指定独立工具目录。首次运行时也可通过 `PCB_SKILL_TOOLS` 指向兼容目录，否则使用本仓库 `tools`。成功安装后保存实际路径。`-CacheDir` 默认是 `.pcb\cache`。改用其他缓存后，每次需要时传入相同路径。
- 安装器识别 `KICAD_CLI`、`KICAD_PYTHON`、`KICAD_MCP_SERVER`、`FASTROUTE_EXE`、`FREEROUTING_JAVA`、`FREEROUTING_JAR` 和 `PCB_SKILL_FONT` 等明确配置。只指定可信路径。运行 `.\pcb.cmd env` 可查看实际使用的位置。
- 离线准备时，请在联网电脑的全新解压目录运行 `.\setup.cmd -Isolated -CacheDir 'E:\PCBCache' -SkillsDir 'E:\Staging\.agents\skills'`。`-Isolated` 优先使用本工具目录，忽略外部 KiCad、Node、Java、Codex CLI 和字体。全新目录有助于缓存全部依赖。将本项目 ZIP 和整个缓存目录一起复制到同架构的目标机，包含 `npm` 子目录。目标机解压后运行 `.\setup.cmd -Offline -Isolated -CacheDir 'E:\PCBCache'`。离线安装只解决工具配置，使用在线模型仍需网络及账号。
- 不要直接复制已有 `.pcb\runtime.json` 或虚拟环境到其他电脑。路径、目录联接和 Python 环境应由目标机重新生成。

## 遇到问题时

| 现象 | 处理办法 |
|---|---|
| 发现同名技能 | 先检查提示中的路径。保留已有版本可使用项目级 `-SkillsDir`。从旧版迁移时先在旧目录运行 `.\install.ps1 -Uninstall` 解除对应联接，再安装新版。独立目录和手工定制内容请自行备份。 |
| 下载中断或校验失败 | 检查网络和磁盘空间，再运行相同入口。已校验缓存可复用，支持分段请求的服务器允许续传。校验失败不会执行该文件。若上游重新打包导致校验值变化，先检查正式版更新。 |
| 安装窗口报错 | 查看 `.pcb\install.log` 和 `.pcb\health.json`。引导阶段出错可能仅显示在窗口中。路径过长时，选用较短的本地目录重新解压。受组织策略限制时遵循管理员要求。 |
| 工具目录冲突或损坏 | 非本安装器管理的目录不会被覆盖。可换用空的 `-ToolsDir`。受管理的组件可用 `-Repair` 和对应目录名重建，例如 `python`、`kicad-mcp-2.10.0`、`openEMS`。旧副本保留成带 `.previous-` 的目录。 |
| 新会话找不到技能 | 运行 `.\pcb.cmd doctor` 检查 8 个联接。确认在正确的用户或项目下启动 Codex。若仍未发现，重启 Codex。 |
| 仿真报告有超限 | 退出码 1 表示命中输入的限值，2 表示验证未完成或输入错误。抗扰度示例特意安排了浪涌超限。详见[验证记录](validation.md)。 |

卸载联接后可以保留工具供下次使用。如要回收空间，先备份自己的工程、配置和报告，核对工具与缓存目录是否由其他项目共享。安装器不会自动删除这些数据。仅使用可信的工程、SPICE 网表、器件模型和脚本。日志及报告可能包含本机目录与器件信息，分享前请脱敏。
