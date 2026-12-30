# 设计规则的来源与适用边界

本版保留已有 8 个技能名及其脚本，按工程阶段重新编写中文指令。下列链接固定到整合时下载的 GitHub 源码快照。以下三个仓库用于对照设计规则。本项目独立配置工具和板厂参数。

| 参考项目 | 采纳内容 | 实施位置 |
|---|---|---|
| [IxTechCrypto/kicad-skills](https://github.com/IxTechCrypto/kicad-skills/tree/f187be5cc48ae8f5fcb48d21591500f1bf2a4046/skills) | kicad-core 与 kicad-10-workflow 的设计类型、图面回读、分角度审查，kicad-newpart 的封装复核，highcurrent、highspeed、rf-lowpower 和 routing-best-practices 的关键回路和专项检查 | 工作流、MCP、原理图、布局、布线、载流、验证、制造及[专项表](interfaces-zh.md) |
| [zhbi98/pcb-layout-design](https://github.com/zhbi98/pcb-layout-design/tree/f316a68016443b4a43d8813d4ab1062eeff29243/references) | 设计基线、机械装配、叠层和供电、差分与总线、ESD 入口、层间耦合、走线几何、规则回读和验收 | [共同约束](constraints-zh.md)、布局、布线、验证与制造 |
| [Potapovrg/kicad-skill](https://github.com/Potapovrg/kicad-skill/tree/1ee8b9ea520dd658ad9ba80d19d636a9ee10eb50/references) | schematic-layout、schematic-generation 的模块布图与分层网表，design-rules、trace-width-table、layer-reference、gotchas 的参数依据和读写校核 | 原理图、MCP、工作流、载流、布线和验证 |

## 已处理的冲突

- 原有生成流程按脚放标签。新图优先在功能块内部画短线，边界用端口或标签。改已有图时保持网络与层次语义。
- 旧案例将固定铜厚、每孔电流、布线角度、线距倍数、钢网比例、层数等写作经验值。本版按适用条件确定，避免把示例变成强制数值。受控阻抗和载流需附依据。
- 同一参考域的回流连续性和设计指定的隔离边界分别检查。接地检查工具不能自行决定并地。可视化只补充原生检查。
- 采用电气、版图、制造三类复核，不要求调用额外模型。没有独立人员、外部测试或仿真证据时不声称已完成相应验证。

[KiCad 10 命令行手册](https://docs.kicad.org/10.0/en/cli/cli.html) · [PCB 编辑器手册](https://docs.kicad.org/10.0/en/pcbnew/pcbnew.html) · [原理图编辑器手册](https://docs.kicad.org/10.0/en/eeschema/eeschema.html)

随附 [IxTechCrypto 许可声明](../../../licenses/IxTechCrypto-LICENSE.txt)和 [Potapovrg 许可声明](../../../licenses/Potapovrg-LICENSE.txt)。zhbi98 快照未见单独 LICENSE，本版使用自行撰写的规则说明，不分发该仓库原文。

## 基础工作流与后续改动

英文基础脚本来自 [hminhphi/kicad-pcb-workflow](https://github.com/hminhphi/kicad-pcb-workflow/tree/7d457ccd2f8246f9cb9e9ef71db79e9de0bae45d)。见[来源及许可](../../../THIRD_PARTY.md)。后续对照项目和采用范围见[功能验收](acceptance-zh.md)。
