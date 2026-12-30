# 更新记录

Languages: [English](CHANGELOG.en.md) | **[简体中文](CHANGELOG.md)**　·　[项目首页](README.md)

## [v1.1.1](https://github.com/5zijishuode/codex-pcb-design-skills/releases/tag/v1.1.1) · 2026-12-30

安装器优先读取 Windows 界面语言替代设置和首选语言列表，缺失时采用系统安装语言。修复中文桌面下 PowerShell 使用英文资源导致安装开头显示英文的问题。

## [v1.1.0](https://github.com/5zijishuode/codex-pcb-design-skills/releases/tag/v1.1.0) · 2026-12-30

- 8 个技能提供中英文描述、菜单和执行说明，原调用名保持不变。
- Windows 安装器及诊断工具自动识别界面语言。详见[语言设置与升级](docs/setup.md)。
- 16 类仿真一次计算即可输出中英文 HTML 页面及图表，支持离线切换。新增[双语回归检查](docs/validation.md)，工具版本及求解判据保持不变。

## [v1.0.0](https://github.com/5zijishuode/codex-pcb-design-skills/releases/tag/v1.0.0) · 2026-12-30

首个正式版，面向 Windows x64 和 KiCad 10。开发环境使用 Codex 与 GPT-6.3 Astra（`gpt-6.3-astra`）。

### 安装与运行

- 提供单文件下载器和完整项目 ZIP。既可以双击完成安装，也能按项目注册或只安装设计部分。
- 自动检测 Codex CLI、KiCad、Python、Node、MCP、双引擎布线、Java 和仿真工具。默认通过缓存、本地工具路径和独立 Python 环境管理依赖。
- 首次安装会自检工具、启动 MCP 后端并检查六层示例板。支持缓存重用、离线安装、按组件修复、同名保护和只解除本项目目录联接。
- 提供 `pcb.cmd` 统一调用工具。更新 8 个技能的环境说明和两个仿真入口。可将项目文件夹拖到 `启动Codex.cmd`。

### 设计与验证

- 保留从原理图、布局、走线、载流到制造资料的 8 个中文技能，以 `$pcb-design-workflow` 为入口。
- 集成 FastRoute 和 Freerouting 候选对比，提供六层板改版证据与引脚回归。
- 完整安装包含 16 类可配置分析，覆盖电热、瞬态、信号完整性、三维流体与结温、空间电磁、宽带 S 参数、发射和抗扰度。
- 提供[安装说明](docs/setup.md)、[中文口令](docs/prompts.md)、[回归验证](docs/validation.md)和[来源与授权](THIRD_PARTY.md)。

当前安装器只支持 Windows x64。本版使用独立安装目录和合成案例验证，未覆盖全部 Windows 镜像、组织策略、网络条件与厂商私有模型。数值分析用于工程预评估，量产和正式合规仍需相应的样机测试。
