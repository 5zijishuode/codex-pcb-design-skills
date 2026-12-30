# 来源与授权

Languages: [English](THIRD_PARTY.en.md) | **[简体中文](THIRD_PARTY.md)**　·　[项目首页](README.md)

[项目许可](LICENSE)为 MIT。保留相应版权声明和许可文本。下列第三方分发包、工具、商标及用户输入模型仍适用各自条件。

## 基础工作流

八个技能的分工与部分 KiCad 脚本沿用并改编自 [hminhphi/kicad-pcb-workflow](https://github.com/hminhphi/kicad-pcb-workflow/tree/7d457ccd2f8246f9cb9e9ef71db79e9de0bae45d)，已保留 [原作者 MIT 声明](licenses/hminhphi-MIT.txt)。历史经验中的 SM3 示例属于上游案例。

本仓库围绕中文任务重写了技能说明和界面文案，加入了层数和布线审查、跨版本连接核验、多层供电计算、双引擎候选、仿真调度、算例与测试。社区版移除了个人安装路径，外部依赖可单独定位。MCP 脚本桥仅使用明确指定的可信服务入口。

## 设计资料

- [IxTechCrypto/kicad-skills](https://github.com/IxTechCrypto/kicad-skills) 和 [Potapovrg/kicad-skill](https://github.com/Potapovrg/kicad-skill) 分别提供了专项审图与建模参考。保留 [IxTechCrypto](licenses/IxTechCrypto-LICENSE.txt) 与 [Potapovrg](licenses/Potapovrg-LICENSE.txt) 许可文本。
- [zhbi98/pcb-layout-design](https://github.com/zhbi98/pcb-layout-design) 用于对照布局设计问题。参考范围与取舍记录在[资料说明](skills/pcb-design-workflow/references/sources-zh.md)，本仓库没有打包该项目源码或手册。
- [KiBot](https://github.com/INTI-CMNB/KiBot)、[InteractiveHtmlBom](https://github.com/openscopeproject/InteractiveHtmlBom)、[KiKit](https://github.com/yaqwsx/KiKit) 和 [PCB 检查表](https://github.com/grosdode/PCB-design) 用于对照版本比较、装配和检查方法。相关本地检查独立实现，未嵌入这些项目的源码。见[采用范围](skills/pcb-design-workflow/references/acceptance-zh.md)与[参考文件标识](skills/pcb-design-workflow/references/github-review.json)。

## 外部软件

本仓库和正式版 ZIP 只分发工作流、安装源码、配置及示例。用户运行安装器时，按[锁文件](installer/dependencies.lock.json)从各上游获取软件，具体版本和调用方式见[安装说明](docs/setup.md)。上游软件、字体及后续下载的依赖保留各自的许可条款。项目 MIT 许可仅涵盖相应的项目内容。未附带模型权重、登录信息、厂商私有模型或 IEC 标准全文。

- [OpenAI Codex](https://github.com/openai/codex)、[KiCad](https://www.kicad.org/download/windows/)、[Python](https://www.python.org/downloads/release/python-31411/)、[Node.js](https://nodejs.org/dist/v24.24.0/)、[KiCad MCP](https://github.com/mixelpixx/KiCAD-MCP-Server/releases/tag/v2.10.0)。Python 包的版本、来源和摘要逐项列在锁文件中。MCP 的 Node 包使用该版本上游的 `package-lock.json`。
- [FastRoute](https://github.com/parisxmas/fastroute/releases/tag/v0.2.0)、[Freerouting](https://github.com/freerouting/freerouting/releases/tag/v2.6.0)、[Eclipse Temurin JRE](https://github.com/adoptium/temurin25-binaries/releases/tag/jdk-25.0.5.1%2B2)。
- [ngspice](https://ngspice.sourceforge.io/)、[7-Zip](https://www.7-zip.org/)、[conda-forge](https://conda-forge.org/)、[openEMS](https://github.com/thliebig/openEMS-Project/releases/tag/v0.0.36)、[FDS 与 Smokeview](https://github.com/firemodels/fds/releases/tag/FDS-6.11.2)。
- [Noto Sans CJK SC 2.004](https://github.com/notofonts/noto-cjk/releases/tag/Sans2.004) 为中文绘图备用字体，下载时一并保存 [SIL 开放字体许可证](https://github.com/notofonts/noto-cjk/blob/Sans2.004/LICENSE)。
