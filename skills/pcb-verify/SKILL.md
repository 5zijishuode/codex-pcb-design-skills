---
name: pcb-verify
description: 审查 PCB 设计合理性，核对原理图、几何、ERC、DRC、图板一致性、可制造性和仿真证据。 Check ERC, DRC, connectivity and assembly risks.
---

[English](instructions.en.md) | [简体中文](SKILL.md)

**Language / 语言**　Honor the user's explicit language, then the language of their task. For a language-neutral request or the bilingual starter, use `PCB_SKILL_LANG` or the Windows UI language (Chinese → zh, otherwise en). Read [English operating instructions](instructions.en.md) for English tasks. Apply the same detailed constraints below, including linked technical references, in either language. Use the selected language for explanations, findings and deliverables. Pass `--lang en` or `--lang zh` to `pcb.cmd sim`. Keep identifiers, paths, units and raw evidence unchanged.

优先按用户指定语言，其次按任务语言作答。只有技能名或双语预设时依次参考 `PCB_SKILL_LANG` 和系统界面语言。中文环境用简体中文，其他环境用英文。以下中文规则及专项资料对两种语言同样生效，资料中的中文交付要求随本次语言选择调整。仿真时传入相应的 `--lang` 参数。

# KiCad 验证与审查

先解析本技能目录联接的真实目标，取 `skills` 的上级目录作为工具仓库。若仓库下已有 `.pcb/runtime.json`，优先用该仓库的 `pcb.cmd` 调用工具。将示例中的 Python、Node 和 kicad-cli 分别替换为 `pcb.cmd python`、`pcb.cmd node`、`pcb.cmd cli`，保留参数和工程工作目录。首次使用或工具异常时运行 `pcb.cmd doctor`。需要布线、仿真或本地桥接时用 `pcb.cmd route`、`pcb.cmd sim`、`pcb.cmd bridge`。只执行可信安装目录的命令。手工安装、缺项或升级见[环境说明](../../docs/setup.md)，缺少依赖时先完成可验证的范围。

**设计与复核**　核查用户目标是否落实到电路与实际几何。结合 scripts/review_design.py 和 check_reports.py 分开列出工程约束、原生检查和待验证项，优先标明会导致功能或投板失败的问题。 按[设计与合理性复核](../pcb-design-workflow/references/design-review-zh.md)执行相关部分。由 Codex 操作工具，用户只需说明目标。

**功能与图面验收**　用 scripts/design_evidence.py 独立核对关键连接与改版字段，检查双面图面及装配可见性。以功能表逐项说明预期、证据、结论与待实测项。 见[验收步骤与 GitHub 依据](../pcb-design-workflow/references/acceptance-zh.md)。

先确定根文件、变体、层次、实际叠层和检查范围。用[共同记录格式](../pcb-design-workflow/references/constraints-zh.md)列明基线与变化。只读时在完整工程副本中检查，保持库、规则和相对目录。不能读到的原件或报告标待验证。

## 原生命令与独立统计

在本技能的 scripts 目录用 Python 3.10+ 运行以下命令，将路径替换为本轮路径。输出目录必须尚不存在。此工具只生成报告，不使用 --save-board。可用 --cli 指定 kicad-cli 的完整路径。

```text
python check_reports.py P.kicad_pro --out review-01
python check_reports.py P.kicad_sch --mode sch --out review-sch
python check_reports.py P.kicad_pcb --mode pcb --out review-pcb
```

完整模式需要同名 .kicad_pro、.kicad_sch、.kicad_pcb。只查 PCB 不运行图板一致性，不能据此确认图板相符。输出 summary.json 及原始 JSON，原理图模式还导出 net.xml。退出 0 仅表示所选范围内未发现硬阻断，1 表示有错误、未连接或图板差异，2 表示输入、命令或报告不完整。仍需审查警告、豁免、忽略的检查和独立电气证据。

1. 读 ERC 所有 sheets[].violations。逐一追溯驱动、电源、引脚类型和悬空。用[原理图技能](../pcb-schematic/SKILL.md)与原厂脚表、预期网表和固件核对。视觉检查所有页。
2. PCB 以 --refill-zones 和 --severity-all 生成报告，完整模式加 --schematic-parity。分别读 violations、unconnected_items 和 schematic_parity。任一字段缺失不能按零统计。分清封装库标识差异、字段差异和物理连接错误。按位号追溯源头，未解决前不放行正式制造包。
3. 分列 error、warning、exclusion 和 ignored_checks。记录基线已有与本次新增问题。未解释的警告、失效豁免和关键检查被关闭时，不能只报零错误。原有 erc.mjs、drc.mjs --parity --all 可辅助定位，--refill 会保存板。检查实际报告，不以退出码判定全部通过。

## 三个角度分别复查

- **电气与器件**　原理图与装配变体逐项核查供电、启动、极性、额定值、连接器和封装映射。按[接口专项](../pcb-design-workflow/references/interfaces-zh.md)复核关键通道的真实端点和保护路径。
- **布线与物理**　看正反面和各层实铜。在已重填保存的检查副本上，按[脚本索引](../pcb-design-workflow/scripts/README.md)使用 gnd_graph.mjs、islands.mjs、power_audit.mjs --from-project、zone_crossings.mjs。先核对网络名和层覆盖。按预期地网拓扑核查连通性，区分孤岛、隔离域和指定单点连接。对细颈、切割和过孔瓶颈按[载流技能](../pcb-current-check/SKILL.md)复核。几何等长和 DRC 均不能证明阻抗、时序或 EMC。
- **机械与制造**　比较板框、孔位、接口、螺柱、限高、插件背面、装配方向、测试点、丝印和钢网。渲染双面及 3D 并注明缺少的模型。制造物按[导出技能](../pcb-fab-export/SKILL.md)做文件回读。明确哪些结论仍需样机测试。

交付时分列已验证、发现的问题和未覆盖范围。目标为零 ERC/DRC 错误、零未布线、图板差异清零，警告和豁免有逐项结论。修复后在新目录复跑，引用最新证据。

## 多层候选复核

1. 将路由 summary.json 中 inputs、candidate、sha256 与实际文件对应。比较各层新增段数、总长度、换层、差分、锁定对象和保护层。核对改前和改后 DRC 的逐项差异，包括忽略项、警告替换和豁免。布线器报告仅作诊断。没有原理图的候选目录不做 full 放行。
2. 把候选放进原始完整工程的独立副本，再跑 check_reports.py 的 full 模式。重填后逐层查看供电和参考铜、反焊盘、孔连接层、内层孤岛与回流。双面辅助脚本不能证明内层连通。
3. 回读 [多层直流分析](../pcb-current-check/SKILL.md) 的 dc.json，检查输入板哈希、工况和板厂叠层、分辨率敏感性、各端子电位、分层损耗与孔壁电流。检查 over_budget、residual、balance_A、energy_error_W 和 notes。没有阈值则只报告数值。任何超预算、层用途错误或关键项待验证时不能宣称制造就绪。

## 专项仿真与模型核对

**抗扰度代办**　核对注入档位、回路、极性与阈值依据，检查时间轴、峰值、能量、群间恢复及空场误差。关键场景做步长、频率或网格加密验证。区分计算失败、超限、无阈值和有证据的范围内结论。无功能监测不得判定复位、数据丢失或认证通过。 按[抗扰度建模与验证](../pcb-design-workflow/references/immunity-zh.md)执行。由 Codex 运行，按所选语言交付结果，不要求用户配置工具。

**机箱与电磁兼容**　核对 FDS 温度漂移、质量流量平衡、网格和观测时长。复核每个子带及端口的能量衰减、S 矩阵重建、无源性、互易性、远场角度采样及功率积分。核查接收机探针、采样步长、窗函数和频率分辨率。区分预评估、实测和标准认证，未测项目不得给通过结论。 参见[仿真输入与验收说明](../pcb-design-workflow/references/enclosure-emc-zh.md)。

**三维分析职责**　核查三维热模型边界、速度残差、马赫数、雷诺数、总热量、热阻依据与半网格结温差。独立按一阶指数核验结温响应。对照 PCB、制板叠层和钻孔表复核三维导体与介质，检查端口波形、衰减终止条件和网格敏感性。仅几何成功时不得写全波通过。 按[三维仿真说明](../pcb-design-workflow/references/3d-zh.md)执行。

先核对 source、sha256、配置和项目变体。检查所有请求的任务是否出现在 jobs，区分超限与未验证。热分析复查网格、热平衡和温度敏感性，开关仿真复查模型告警与减半步长，高速检查端口映射、参考面、带宽、传输零点和无源性。演示自测不能替代工程验收。 操作细节见[仿真工作流](../pcb-design-workflow/references/simulation-zh.md)。
