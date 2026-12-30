---
name: pcb-fab-export
description: 核对 DFM、装配和测试要求，按需生成并回读 Gerber、钻孔、BOM、贴片与版本资料。 Verify Gerbers, drills, BOM and placement files.
---

[English](instructions.en.md) | [简体中文](SKILL.md)

**Language / 语言**　Honor the user's explicit language, then the language of their task. For a language-neutral request or the bilingual starter, use `PCB_SKILL_LANG` or the Windows UI language (Chinese → zh, otherwise en). Read [English operating instructions](instructions.en.md) for English tasks. Apply the same detailed constraints below, including linked technical references, in either language. Use the selected language for explanations, findings and deliverables. Pass `--lang en` or `--lang zh` to `pcb.cmd sim`. Keep identifiers, paths, units and raw evidence unchanged.

优先按用户指定语言，其次按任务语言作答。只有技能名或双语预设时依次参考 `PCB_SKILL_LANG` 和系统界面语言。中文环境用简体中文，其他环境用英文。以下中文规则及专项资料对两种语言同样生效，资料中的中文交付要求随本次语言选择调整。仿真时传入相应的 `--lang` 参数。

# 制造与装配交付

先解析本技能目录联接的真实目标，取 `skills` 的上级目录作为工具仓库。若仓库下已有 `.pcb/runtime.json`，优先用该仓库的 `pcb.cmd` 调用工具。将示例中的 Python、Node 和 kicad-cli 分别替换为 `pcb.cmd python`、`pcb.cmd node`、`pcb.cmd cli`，保留参数和工程工作目录。首次使用或工具异常时运行 `pcb.cmd doctor`。需要布线、仿真或本地桥接时用 `pcb.cmd route`、`pcb.cmd sim`、`pcb.cmd bridge`。只执行可信安装目录的命令。手工安装、缺项或升级见[环境说明](../../docs/setup.md)，缺少依赖时先完成可验证的范围。

**设计与复核**　先判断可制造、可装配和可测试性。仅审查则列出风险，不主动下单。需要生产资料时核对制造版本、工艺、装配变体和测试点，并回读已导出的文件。 按[设计与合理性复核](../pcb-design-workflow/references/design-review-zh.md)执行相关部分。由 Codex 操作工具，用户只需说明目标。

**功能与图面验收**　装配版本按位号交叉核对 DNP、BOM、贴片坐标和装配图。核对不对称件朝向、底面和坐标原点，不直接使用审查 CSV 投产。 见[验收步骤与 GitHub 依据](../pcb-design-workflow/references/acceptance-zh.md)。

按用户要求生成指定文件。仅需 BOM 或中间预览时按范围处理，注明资料是否完整。未通过[验证](../pcb-verify/SKILL.md)的资料必须标记草稿并与正式包分开。生成文件不包含上传或下单授权。

## 生产前核对

1. 将[项目约束](../pcb-design-workflow/references/constraints-zh.md)与实际订单逐项对照，核实版本、厂商工艺档、层序、介质、板厚、成品铜厚、表面处理、颜色、阻抗服务及公差。叠层变化先复算载流和阻抗。不要按单一电流阈值自动改铜重。
2. 核实最小线宽线距、铜到边、孔径、环宽、槽、铣边、V 割及拼板要求。区分 PTH、NPTH、盲埋孔、背钻、塞孔盖帽、阻焊开窗与帐篷孔。按器件和装配商要求核对裸露焊盘钢网分窗、阻焊桥、基准点、工艺边、治具和探针空间。
3. 核实最终实际填铜、ERC、DRC、未连接、图板一致性、警告与批准例外。修改坐标原点、规则或叠层后必须重跑关联检查。记录对应源版本。输出使用干净的新目录，旧版本不混入。

## 本机工具

从[工作流 scripts](../pcb-design-workflow/scripts/README.md)使用 KiCad Python 运行 `export_fab.py --project P`。在完整的工程副本中执行，输出 fab 子目录。仅在确认需要调整辅助原点时加 --set-origin，它会写板。set_stackup.mjs 仅用于根据已确认的叠层更新工程，先核对实际适用范围。导出脚本遇到 DRC 错误、未连线或任何图板差异会中止，不能通过关闭检查绕过。其余工程审查另做。

## 回读和封包

- 解包到干净目录，用 GerbView 或等效工具叠看所有铜层、阻焊、钢网、丝印、闭合的 Edge.Cuts、内开槽及 Excellon。核对实际内层数、层名/极性、单位、原点、钻孔套准、镀孔与非镀孔分类。复核最细处、热连接、板边、天线净空、隔离、Pin 1 与极性丝印。无法回读则明确写未复核。
- 对照原理图变体、PCB 和 BOM。采购清单与全量表分开，核对 MPN、封装、数量、替代料、DNP、非采购机械对象和需另购的插接件。检查默认正则过滤及合并规则，防止实际装配件丢失。供应商编号未经查询请标待核。
- CPL 检查位号唯一、单位、坐标基准、旋转零位、顶底面、底面镜像和 Pin 1。逐面抽查不对称封装与连接器，比较贴装位号集合与实装清单，记录手焊、DNP 和无坐标项。不同厂商的坐标格式按订单转换，不直接套通用 CSV。
- 交付实际要求的制造 ZIP、钻孔表、BOM、CPL、必要的装配图和核验说明。列明订单参数、版本、各文件用途和未闭合风险。禁止把旧包、验证报告、临时源文件混入板厂要求的纯制造数据包。

## 多层放行附加检查

- 把 Gerber Job、实际铜层文件和板厂叠层一一对照。确认 F.Cu、每个 In*.Cu、B.Cu 均存在且层序正确。核实正负片极性、内层净空、热焊盘、反焊盘、最窄铜颈及孤岛。不能只查看外层图。
- 按通孔、盲埋孔、微孔、背钻和非镀孔分列层对、起止层、孔径、填孔工艺与孔铜保证值。逐对检查钻孔图、槽与基准。若导出脚本没有覆盖对应特殊工艺，另行生成并核查，不得将普通 PTH 文件冒作完整层对钻孔。
- 对照最终板哈希、铜厚、孔壁、订单和直流报告。若自动布线后又改铜、换板厂或改镀层，重新计算。将验证证据与 DSN、SES、引擎日志及失选候选保存在工程记录区，不混入生产 ZIP。

## 专项仿真与模型核对

**抗扰度代办**　仿真交付只归档工程版本、模型来源、配置、工具版本、原始波形、报告和未验项。明确示例、推算、实测的区别。标注各端口、等级和待实验室复核工况。未获生产交付要求时不导出制板文件，不把数值仿真写成合格证明。 按[抗扰度建模与验证](../pcb-design-workflow/references/immunity-zh.md)执行。由 Codex 运行，按所选语言交付结果，不要求用户配置工具。

**机箱与电磁兼容**　用输入哈希确认板、叠层、孔铜、端口、机箱和风扇版次。保留 case.smv 的切片同目录依赖、几何、各带激励记录、Touchstone、远场方向图及接收网络。将仿真报告与 Gerber 和装配资料分开，限制传播受许可约束的模型，列出需要样机测试的假设。 参见[仿真输入与验收说明](../pcb-design-workflow/references/enclosure-emc-zh.md)。

**三维分析职责**　核实成品孔径与孔铜、介质与铜厚、受控阻抗、封装高度和装配方向均对应已验证版本。分析目录单独存放几何 XML、配置、日志、VTK、结温表和输入哈希，原厂受限模型仅保留授权引用。不得把 XML、探针数据、板材假设或散热算例混入投板包。 按[三维仿真说明](../pcb-design-workflow/references/3d-zh.md)执行。

投板前核实最终叠层、铜厚、孔镀层、介质和布局与仿真假设一致。发生变化时重新提取并计算受影响项目。报告、模型、网表与脚本单独归档，保留许可边界，不混入生产包。仿真无法替代样机测试或产品安全认证。 操作细节见[仿真工作流](../pcb-design-workflow/references/simulation-zh.md)。
