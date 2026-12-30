---
name: pcb-design-workflow
description: PCB 设计总入口。完成原理图、布局布线、外观优化、合理性审查、功能验证、改版、仿真与投板检查。 Design, revise, verify and simulate KiCad PCBs.
---

[English](instructions.en.md) | [简体中文](SKILL.md)

**Language / 语言**　Honor the user's explicit language, then the language of their task. For a language-neutral request or the bilingual starter, use `PCB_SKILL_LANG` or the Windows UI language (Chinese → zh, otherwise en). Read [English operating instructions](instructions.en.md) for English tasks. Apply the same detailed constraints below, including linked technical references, in either language. Use the selected language for explanations, findings and deliverables. Pass `--lang en` or `--lang zh` to `pcb.cmd sim`. Keep identifiers, paths, units and raw evidence unchanged.

优先按用户指定语言，其次按任务语言作答。只有技能名或双语预设时依次参考 `PCB_SKILL_LANG` 和系统界面语言。中文环境用简体中文，其他环境用英文。以下中文规则及专项资料对两种语言同样生效，资料中的中文交付要求随本次语言选择调整。仿真时传入相应的 `--lang` 参数。

# KiCad 中文硬件设计工作流

先解析本技能目录联接的真实目标，取 `skills` 的上级目录作为工具仓库。若仓库下已有 `.pcb/runtime.json`，优先用该仓库的 `pcb.cmd` 调用工具。将示例中的 Python、Node 和 kicad-cli 分别替换为 `pcb.cmd python`、`pcb.cmd node`、`pcb.cmd cli`，保留参数和工程工作目录。首次使用或工具异常时运行 `pcb.cmd doctor`。需要布线、仿真或本地桥接时用 `pcb.cmd route`、`pcb.cmd sim`、`pcb.cmd bridge`。只执行可信安装目录的命令。手工安装、缺项或升级见[环境说明](../../docs/setup.md)，缺少依赖时先完成可验证的范围。

**设计与复核**　先根据用户目标选择新建设计、继续画板、只读审查、实际改版、专项仿真或制造输出。只指定技能名且没有具体任务时询问目标，不能默认仿真。新建和改版要实际完成所委托的工程文件，复查失败时继续修正。收到“合理吗”先审查并给出证据，不擅自改板。仿真按风险或用户要求选择。 按[设计与合理性复核](references/design-review-zh.md)执行相关部分。由 Codex 操作工具，用户只需说明目标。

**功能与图面验收**　对完整设计分别交付工程合理性、图面与实装可读性、功能证据。主动修复授权范围内的问题并复验，标出必须样机确认的条件。 见[验收步骤与 GitHub 依据](references/acceptance-zh.md)。

先判断用户要设计、修改、评审还是导出。只审查时在副本中检查，不改源工程。按指定范围推进，不把每个阶段都变成等待确认的关卡。只有影响设计且无法从已有资料确定的决定才需要询问。可逆工作先做，估计耗时较长时说明进度。

**默认走线收尾**　只要新布线或获准修改走线，就主动执行[走线收尾与泪滴](references/routing-finish-zh.md)，无需用户提醒。先在电气、回流和机械约束下选短而顺的路径，优先直线、45° 转向或相切圆弧。消除无效绕行、回折、碎线、叠线、外露直角和锐角，保留必要的独立取样和等长结构。默认给适用的焊盘和过孔等连接加 KiCad 原生曲边泪滴并重填。用[走线检查脚本](scripts/audit_trace_finish.py)或等效方法对比改前改后，放大检查点名区域、相似接口和正反面实铜。DRC 通过后仍须复核绕行和泪滴实填，说明有意保留的例外。局部改线遵守授权边界，纯评审与导出只报告问题。

## 建立设计依据

1. 核对根工程、版本、变体、原理图层次和板文件的对应关系。续做时先读任务书、上次检查结果和实际变更，标出仍有效的冻结项。记录功能、供电范围与持续/峰值工况、接口与固件引脚、尺寸与禁布、叠层、铜厚、板厂、装配及测试方式。
2. 按区域同时标记功率、高速、混合信号、射频、低功耗、隔离等需求。由布线密度、参考层、回流和制造能力评估层数。已有板框、接口、安装孔、层数、网络和用户锁定对象默认保持。不得为方便自动布线变更电路。
3. 执行[共同约束和记录方法](references/constraints-zh.md)。经授权新建或改版时在已有设计记录中更新决定、证据和待确认项。只读时随报告提交。历史项目的偏好、线宽、封装和电流数值只作案例。涉及多类接口时读取[专项检查表](references/interfaces-zh.md)的相关行。

## 选层与电源分配

**新建、改版和审查主动执行**　先按[层数、地参考与供电分层](references/stack-choice-zh.md)比较满足要求的最低合理层数。多路供电或长距离分电的四层板优先评估 L1 信号与局部功率、L2 连续地、L3 实际供电、L4 信号与辅助铜。采用双内层地时说明哪些关键路径需要、外层如何供电以及电源层方案的具体代价。双面能满足布线、回流、压降、温升和制造要求时优先考虑节省成本。尊重层数锁定与改版授权。

- 先列各路电源的源端、开关前后、最远与最大负载及返回端。检查电源层的真实接入、孔阵、瓶颈、去耦、开关节点和独立反馈。底层敏感信号避开分区边界，核对换层回流。可以在电源层局部保留有充分地孔连接的参考铜。
- 重填后使用[层用途和参考检查](scripts/audit_layer_use.py)或等效检查，对照实铜、逐端压降、跨缝和关键回路。整理已由内层接管的多余外层长线，保留有证据的分流铜。降层对照先补地修通，再用同工况比较。交付说明选层依据、未测条件和风险。DRC 通过后仍需做以上复核。

## 多层板专项流程

- 在开始布局前输出铜层顺序表。记录 KiCad 实际层名、铜厚、中心高度、介质、用途、允许走线网络、相邻参考和孔型。层名、物理序号和 KiCad 内部数字 ID 分开。网络边界、层用途和孔型随工程记录保存。没有板厂依据时可以给方案，不能把均分介质或示例铜厚当成实物。
- 原理图定义电流工况与接口，布局预留反焊盘和换层回流，先规划主干、整面电源与敏感通道。对照 [pcb-current-check](../pcb-current-check/SKILL.md) 在供电能连通时建立基线。用 [pcb-routing](../pcb-routing/SKILL.md) 的本地双引擎仅试布允许的网络。其余局部任务沿用已有工具。
- 对候选重填实铜、核验层用途、原有走线和新孔，按同工况重算供电和回流。用 [pcb-verify](../pcb-verify/SKILL.md) 在含原理图的完整工程副本做最终检查。报告候选对比和未验证项。任何拓扑、孔、叠层、铜厚或填铜变化后，旧分析不再作为新版本证据。

## 按交付范围分工

| 何时使用 | 入口与完成条件 |
|---|---|
| 读写 KiCad、连接 MCP、自动化 | [kicad-mcp](../kicad-mcp/SKILL.md) 核实工具、文件版本和写入方，保存后回读 |
| 画图、选型、改引脚或封装 | [pcb-schematic](../pcb-schematic/SKILL.md) 逐脚对照原厂资料，模块内用线，逐页预览，ERC 和独立网表复核 |
| 分区与摆件 | [pcb-placement](../pcb-placement/SKILL.md) 先固定机械边界，再验证关键回路、逃线和双面装配 |
| 电源铜、信号线与局部优化 | [pcb-routing](../pcb-routing/SKILL.md) 先规划参考和关键通道，普通线收尾，回填实铜后复查 |
| 供电、地回路或大电流 | [pcb-current-check](../pcb-current-check/SKILL.md) 设计前给出预算，布局或铜变化后按同工况复算 |
| 交付前或独立审图 | [pcb-verify](../pcb-verify/SKILL.md) 分开报告 ERC、DRC、未连接、图板一致性与工程检查 |
| 要求生产资料 | [pcb-fab-export](../pcb-fab-export/SKILL.md) 核实工艺、制造层、孔、BOM、贴片和版本，不自行下单 |

局部修复先留可回退副本，优先小改。保留生成器、输入、修补记录和复现命令。变更后的复核要覆盖关联的供电、参考面、回流、机械空间和制造输出。交付可编辑源文件和所需预览，列明改动、测量值、计算值、假设、未验证项和报告路径。

## 工具和出处

[原有脚本索引](scripts/README.md)保留 Node 和 KiCad Python 的实例。命令中 `P` 为工程绝对路径，`S` 为本技能的 scripts 目录。脚本默认矩形板框或两层时先确认适用性。[历史经验](references/lessons.md)用于排错。规则冲突时按本项目证据和当前技能入口处理。见[三库来源与取舍](references/sources-zh.md)。

## 专项仿真与模型核对

**抗扰度代办**　用户说“帮我仿真”“测抗扰度”或描述静电、继电器动作干扰、浪涌、无线干扰时，主动读取工程，选择 cs、rs、esd、eft、surge，区分发射和抗扰。自行建模、写配置、执行、复核并解释，禁止只给教程、只写配置或要求用户操作软件。可独立项目先跑。缺关键资料集中询问，给出已完成项和未验证原因。对照改版时锁定工况、测点和阈值。 按[抗扰度建模与验证](references/immunity-zh.md)执行。由 Codex 运行，按所选语言交付结果，不要求用户配置工具。

**机箱与电磁兼容**　用户要求机箱散热、自然对流、宽带提取或 EMC 时，先读下方专项说明。按资料配置 enclosure、natural、sparams、emc、conducted，可与既有六项组合。区分强制送风和无风扇工况。宽带和辐射各自校验几何与端口。传导分析使用独立的真实接收网络。分别执行有依据的项目，列明缺失数据、适用范围和未验证项目，不得从示例默认推断用户实机数据。 参见[仿真输入与验收说明](references/enclosure-emc-zh.md)。

**三维分析职责**　用户要求三维热、电磁抽取或全套一键仿真时，先核对工程版本与可用输入。把 cfd3d、junction、em3d 与原有三项分别分派给对应技能。先完成能独立运行的任务。无端口时仍可交付几何，有可信端口和明确求场要求时可运行 openEMS。逐项说明已执行、未验证和超限，附上模型范围与复测命令。 按[三维仿真说明](references/3d-zh.md)执行。

用户要求仿真或设计判断需要数值验证时，先读[仿真工作流](references/simulation-zh.md)。按对应配置执行 scripts/sim/run.py。只做仿真时不启动改板或导出流程。分别列出本次完成和未执行的项目。未传模型就从当前工程读取并检查，禁止把演示值当实物参数。把报告路径及主要风险交给用户。
