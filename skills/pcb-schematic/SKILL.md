---
name: pcb-schematic
description: 设计原理图和器件选型，核对供电、接口、引脚、封装、电路工作点与保护模型。 Select parts and check KiCad schematics pin by pin.
---

[English](instructions.en.md) | [简体中文](SKILL.md)

**Language / 语言**　Honor the user's explicit language, then the language of their task. For a language-neutral request or the bilingual starter, use `PCB_SKILL_LANG` or the Windows UI language (Chinese → zh, otherwise en). Read [English operating instructions](instructions.en.md) for English tasks. Apply the same detailed constraints below, including linked technical references, in either language. Use the selected language for explanations, findings and deliverables. Pass `--lang en` or `--lang zh` to `pcb.cmd sim`. Keep identifiers, paths, units and raw evidence unchanged.

优先按用户指定语言，其次按任务语言作答。只有技能名或双语预设时依次参考 `PCB_SKILL_LANG` 和系统界面语言。中文环境用简体中文，其他环境用英文。以下中文规则及专项资料对两种语言同样生效，资料中的中文交付要求随本次语言选择调整。仿真时传入相应的 `--lang` 参数。

# 原理图、电路与元件库

先解析本技能目录联接的真实目标，取 `skills` 的上级目录作为工具仓库。若仓库下已有 `.pcb/runtime.json`，优先用该仓库的 `pcb.cmd` 调用工具。将示例中的 Python、Node 和 kicad-cli 分别替换为 `pcb.cmd python`、`pcb.cmd node`、`pcb.cmd cli`，保留参数和工程工作目录。首次使用或工具异常时运行 `pcb.cmd doctor`。需要布线、仿真或本地桥接时用 `pcb.cmd route`、`pcb.cmd sim`、`pcb.cmd bridge`。只执行可信安装目录的命令。手工安装、缺项或升级见[环境说明](../../docs/setup.md)，缺少依赖时先完成可验证的范围。

**设计与复核**　从功能及最坏工况推导电源树、器件选型、上下电状态和接口边界。给出关键器件及阻容取值依据，落实到可编辑原理图。逐页核对可读性、ERC 和真实网表。 按[设计与合理性复核](../pcb-design-workflow/references/design-review-zh.md)执行相关部分。由 Codex 操作工具，用户只需说明目标。

**功能与图面验收**　把需求逐项映射到供电、启动、调试、通信与保护引脚，按独立来源编制关键连接预期。原理图按功能和信号方向组织，逐页消除歧义。 见[验收步骤与 GitHub 依据](../pcb-design-workflow/references/acceptance-zh.md)。

只画原理图时无需已有 PCB。先读[共同约束](../pcb-design-workflow/references/constraints-zh.md)和涉及的[接口专项](../pcb-design-workflow/references/interfaces-zh.md)。保留原图的层次、位号和已确认网络，新增电路按功能分块。

## 从设计意图到引脚

1. 整理输入范围、负载和电源树，逐级核算输出、器件额定值和容差。核对上电顺序、反向供电、掉电、复位、启动配置、时钟、调试和测试条件。查使能、开集/开漏上拉、电平域及固件引脚复用。对 DC/DC 核对反馈分压、采样点、电感与有效电容、补偿和外围器件条件。
2. 对新增或改动的关键器件填写「位号｜厂商与完整 MPN｜手册版本、表号或页码｜封装视图｜物理脚号与电气功能｜符号单元与脚号｜焊盘号｜目标网络」。引脚表与机械图交叉核对，分清顶视、底视、插合面、Pin 1、BGA 缺位和多单元电源。区分 NC、保留、必须悬空、允许悬空、DNP。裸露散热焊盘按资料连接，不能默认接地。
3. 对照原厂推荐焊盘和实际工艺检查节距、焊盘长宽、排距、公差、阻焊、钢网、孔槽、庭院和 STEP 原点。大焊盘按贴装工艺评估分窗及填孔盖帽。按电气脚号映射检查，区分重号焊盘、叠脚、散热舌片、机械孔、独立钢网开口。外部库也要复核。关键数据待确认时保留候选，不作为已核准器件交付。
4. 记录值、耐压或功率、精度、料号、厂商、封装、装配变体和 DNP。连接器还需确认线端配对、编号方向和极性。

## 图面与连线

- 主图表达模块关系，复杂模块用层次页，端口名、方向、作用域和实例路径一致。输入在左、输出在右、电源在上、地在下作为可读性偏好。主芯片周围布置对应外围，串联元件沿信号方向，并联元件就近接到节点。
- 模块内优先正交短线画出旁路、反馈、保护、偏置和关键闭环。跨模块的每个独立线段在边界设置明确标签。电源用合适的电源符号。避免逐脚贴标签、跨页长线、导线穿过符号和无意义交叉。明确分支连接点，避免四向歧义。
- 常规符号可从 1.27 mm 接线网格起步。按变换后的真实引脚端点校正符号锚点和导线，不靠视觉接近推断连通。保持位号、数值、引脚名、页标题和说明分离，检查旋转镜像后的文字锚点。总览页检查模块和总线留白。
- 逐页渲染，检查文字重叠、遮挡、漂移标签、导线悬空、交叉误接和页框裁切。把图面复查与电气检查分开记录。

## 生成与验证

脚本位于[工作流 scripts](../pcb-design-workflow/scripts/README.md)。大量变更保留生成器和 `build/design.json`，其 nets 为网名到 REF.PIN 列表，noConnects 指定明确悬空的脚。新生成用干净副本，避免重复追加。多单元分别放置，区分电源符号与实际供电来源。只有确知存在驱动电源时才用 PWR_FLAG。

1. 回读原理图并用 `node erc.mjs --project P --all` 获取完整报告。修复错误，逐项解释警告、忽略项及库差异。
2. 有设计数据时用 `node verify_netlist.mjs --project P`，叠脚与接口按脚本头注明的 --stacked、--pinmap 补充。独立复查原厂引脚表、连接器定义和固件分配。若无预期网表则导出 XML 与这些依据比对，不从结果反造期望值。
3. 核对改版前后网络差异与预定 ECO，纯排版修改应保持端点集合不变。用 set_dnp.mjs 前核对装配变体。按范围交付可编辑 .kicad_sch、项目依赖库、预览、逐脚表与遗留问题。

## 向多层布局交付的电气数据

- 为每路电源明确源端、负载、回流焊盘和最大并发工况。逐级拆分保险丝、采样电阻、DC/DC、磁珠、连接器等两侧网络。输出实际位号.焊盘号与层次网名，核对各级电流及返回端，不把变换器两侧当作同电流导体。
- 将负载允许压降分配给正向铜、地、触点及器件，列明预算来源。输出 [多层分析](../pcb-current-check/SKILL.md) 的 cases 输入草案。孔壁、铜厚和介质取自板厂，不从原理图反推。电源焊盘重号、堆叠、并联或 Kelvin 连接必须注明电流分配假设。
- 分开交付自动布线白名单与禁自动布线网络。时钟、差分、采样、隔离、电源地、测试或关键支路默认专门规划。明确允许的通道、可换层范围、串联器件、终端和计时端点。切勿为通过布线改变逻辑网络或交换未授权引脚。

## 专项仿真与模型核对

**抗扰度代办**　逐口追踪接口、保护器件、屏蔽、机壳地、信号地、供电偏置与受害引脚。记录差模及共模回流，分别建模。核对 TVS 极性、动态残压、结电容、反向电压、脉冲功率曲线、钳位电流方向与偏置。保留真实电源和负载。缺动态模型只给假设范围。 按[抗扰度建模与验证](../pcb-design-workflow/references/immunity-zh.md)执行。由 Codex 运行，按所选语言交付结果，不要求用户配置工具。

**机箱与电磁兼容**　核对开关频率、边沿、源阻抗、共模与差模回路、线束及连接器。按实际接法建立测量端阻抗和 LISN，记录 receiver 电压探针。不得把器件电源功率直接当作辐射激励。为每个端口记录信号层、参考层、网络和极性，为各热源记录工况与散热分配。 参见[仿真输入与验收说明](../pcb-design-workflow/references/enclosure-emc-zh.md)。

**三维分析职责**　汇总每个 RefDes 的工作模式、占空比、耗散、绝对最大结温和设计限值。对照封装确认结板、结壳双热阻模型与等效热容出处，记录板温和壳温测点。区分电源输入、负载输出、开关与导通损耗。将接口信号及回流网络逐脚映射到实际 PCB 端口，标出隔离地。 按[三维仿真说明](../pcb-design-workflow/references/3d-zh.md)执行。

使用 --only transient 前对照原理图核实 SPICE 子电路引脚顺序、输入范围、PWM、死区、启动、负载阶跃和器件寄生。检查体二极管方向、ESR/ESL、封装电感和回流路径。信号地、探针方向和端口映射要有依据。保留原始资料和派生网表，缺少有效模型时明确说明简化边界。 操作细节见[仿真工作流](../pcb-design-workflow/references/simulation-zh.md)。
