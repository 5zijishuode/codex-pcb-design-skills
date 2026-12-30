---
name: pcb-current-check
description: 按负载设计电源与回流通道，复核多层载流、压降、温升、芯片结温和保护器件余量。 Check rail drop, via current and junction margins.
---

[English](instructions.en.md) | [简体中文](SKILL.md)

**Language / 语言**　Honor the user's explicit language, then the language of their task. For a language-neutral request or the bilingual starter, use `PCB_SKILL_LANG` or the Windows UI language (Chinese → zh, otherwise en). Read [English operating instructions](instructions.en.md) for English tasks. Apply the same detailed constraints below, including linked technical references, in either language. Use the selected language for explanations, findings and deliverables. Pass `--lang en` or `--lang zh` to `pcb.cmd sim`. Keep identifiers, paths, units and raw evidence unchanged.

优先按用户指定语言，其次按任务语言作答。只有技能名或双语预设时依次参考 `PCB_SKILL_LANG` 和系统界面语言。中文环境用简体中文，其他环境用英文。以下中文规则及专项资料对两种语言同样生效，资料中的中文交付要求随本次语言选择调整。仿真时传入相应的 `--lang` 参数。

# 电源与回流载流核查

先解析本技能目录联接的真实目标，取 `skills` 的上级目录作为工具仓库。若仓库下已有 `.pcb/runtime.json`，优先用该仓库的 `pcb.cmd` 调用工具。将示例中的 Python、Node 和 kicad-cli 分别替换为 `pcb.cmd python`、`pcb.cmd node`、`pcb.cmd cli`，保留参数和工程工作目录。首次使用或工具异常时运行 `pcb.cmd doctor`。需要布线、仿真或本地桥接时用 `pcb.cmd route`、`pcb.cmd sim`、`pcb.cmd bridge`。只执行可信安装目录的命令。手工安装、缺项或升级见[环境说明](../../docs/setup.md)，缺少依赖时先完成可验证的范围。

**设计与复核**　先按输入、启动与负载计算供电及回流预算，指导铜层、走线和过孔设计。结合实铜、接插件、孔壁和温度复算最差工况，标注真正限制余量的位置。 按[设计与合理性复核](../pcb-design-workflow/references/design-review-zh.md)执行相关部分。由 Codex 操作工具，用户只需说明目标。

**功能与图面验收**　给每条电源轨定义输入、最差负载和启动条件，计算压降与热余量。核对可测点和实测要求，不能用平均工况代替峰值。 见[验收步骤与 GitHub 依据](../pcb-design-workflow/references/acceptance-zh.md)。

从[共同约束](../pcb-design-workflow/references/constraints-zh.md)取得工况与工艺，按[电源专项](../pcb-design-workflow/references/interfaces-zh.md)核对拓扑。把直流压降、温升和瞬态响应列为不同检查。

## 预算与路径

1. 记录每路输入范围、持续电流、启动或堵转峰值及时间、实际并发组合、限流和保护动作、环境、允许压降和温升。额定值不能代替负载波形。未知时可做明确标注的参数扫描，不给出无依据的通过结论。
2. 沿输入连接器、保险与反接保护、开关、分流、铜区、过孔、负载及返回端分段核算。级联和分支按下游负载合计。供电和回流分别求解，比较同一负载两端总压降，加计线缆、触点和器件压降，避免重复计入。复核输入保护额定值、浪涌、故障能量、限流和器件散热条件。
3. 均匀直铜初估 R = ρ(T) × 长度 / (有效宽度 × 铜厚)，压降 I×R，直流损耗 I²R，统一单位。按实际内外层、成品铜厚、环境和允许温升选适用的载流计算方法。颈缩、热焊盘辐条和实铜绕行单独检查。过孔按成品孔、镀层、板厚、接入铜及不均流评估，不能套用固定安培数或假定完全均分。
4. 散热焊盘的过孔阵列、钢网分窗、塞孔与热连接需同时满足器件和装配约束。热通道和导电通道分别核实。分流器 Kelvin 端点须独立核查。

## 多层直流求解

多层板及铜厚不同的板使用本技能 [multilayer_dc.py](scripts/multilayer_dc.py)。先用同目录 net_pads.py 查真实网名、焊盘和层。输入板须已核实叠层，按[运行环境](../kicad-mcp/SKILL.md)启动。以下数值仅演示语法。

```powershell
$S = Join-Path $env:PCB_SKILL_ROOT 'skills'
& $env:KICAD_PYTHON "$S/pcb-current-check/scripts/multilayer_dc.py" board.kicad_pcb cases.json --res 0.05 --out dc-01
```

```json
{"temperature_C":20,"plating_um":25,"note":"示例，全部替换为工程参数",
 "cases":[{"name":"feed","net":"/VIN","ref":"J1.1","terminals":{"J2.1":-2},"limits":{"drop_mV":40,"loss_W":0.12,"barrel_A":2.5}},
          {"name":"return","net":"/GND","ref":"J1.2","terminals":{"J2.2":2}}]}
```

- 输入网名精确匹配。正值注入，负值取出。ref 为零电位，承担余量。空格分隔的多个端子各施加一次该电流。重号焊盘作为同一端子，所有端子必须位于原生连通分量中。多负载按各自端点合计相应供电与回流压降，不直接把不同负载的最坏值相加。
- 按实际 CuStack 顺序读板文件的铜厚及介质厚度。有孔必须提供成品孔壁镀层 plating_um。temperature_C 为假定均匀铜温，省略按 20°C 并记录。无叠层或需指定实物参数时，在顶层给 stackup 数组，逐层写 `{"layer":"F.Cu","um":35,"z_mm":0.0175}` 等，按物理顺序列全板实际铜层名、成品厚度 µm 和同一基准的铜中心高度 mm。显式数组优先，须核实来源。不得用均分叠层代替板厂数据放行。
- 在内存中重填铜，逐层离散铜区、线段、弧、焊盘。连续方格按铜厚和铜温构成电阻网络，按真实孔跨层、有效连接层和圆筒孔壁分段耦合。接触环近似等电位。通过原生连通性、稀疏方程残差、电流守恒及供能与损耗平衡检查。大网络使用预条件共轭梯度。输入或求解失败不生成有效总报告。
- 读取 dc.json 与各工况顶视彩色图。terminal_mV 为有符号端电位，drop_mV 为最坏绝对压降。layers 内 planar_in_A 是该层各接触点净流入正值之和，不能跨层累加为电源总电流。peak_A_mm 为单位宽度电流，peak_A_mm2 为按铜厚折算的局部密度，坐标使用 KiCad 页面毫米。barrels 里正电流沿 from_layer 到 to_layer。色标仅显示相对高低。检查孤岛、孔分流和局部热点。
- 可选 limits 含最大端点压降 mV、全网铜损 W、单段孔壁绝对电流 A。只有项目给出有依据的限值才填写。proportional_scale 仅表示恒温且各负载同比例变化时单项预算对应的倍率。退出码 1 表示超预算，2 表示未验证，0 表示求解完成且未超已给限值。没给阈值不代表验收合格。
- --res 为网格 mm。对关键工况再减半，比较端电压、分流、热点位置和局部峰值。粗网格可能吞没窄缝或小孔，原生 DRC 及实铜检查不可省。默认上限为全层 1800 万网格、单网 200 万铜单元。内存不足先做粗筛，不能用未收敛结果放行。
- 模型为恒温直流估算。圆孔按成品孔径和统一镀层近似，通孔焊盘端子从元件面施流。尚未覆盖背钻、槽孔、铜填孔的实际填充、变厚铜箔、引脚焊锡并联、接插件、真实温升或开关瞬态。盲埋孔及特殊工艺需核实实际层跨和孔型。热安全与最大允许电流须另做温升评估或实测。旧 current_check.py 只供等铜厚双面板回归，不能用于多层板。

## 专项仿真与模型核对

**抗扰度代办**　检查探针正方向和同端口电压，分别按正负极性记录电流、引脚最值、峰值功率、正功与净能量。按温度、持续时间、波形和重复率核对器件曲线，脉冲不得用持续载流规则判定。无热阻抗模型不推算脉冲结温。 按[抗扰度建模与验证](../pcb-design-workflow/references/immunity-zh.md)执行。由 Codex 运行，按所选语言交付结果，不要求用户配置工具。

**机箱与电磁兼容**　从同一工况的铜损与器件耗散建立热源分配表，分清通过板、壳、空气和其他路径的功率。FDS 面热流只填流入气体的部分。核对各口流入流出、热蓄积、测点漂移及温度边界。不得把流体表面温度直接代作结温，也不要把同一份铜损重复加载。 参见[仿真输入与验收说明](../pcb-design-workflow/references/enclosure-emc-zh.md)。

**三维分析职责**　按网络和工况追踪焦耳热与器件损耗，先求 electrothermal 板温及铜损。仅在合适的均匀化假设下将铜损合计计入 cfd3d.board_W。结点损耗沿板、壳两路分流。用 junction 对明确的板温、壳温时序和脉冲工况计算峰值与限值差。不得重复施加已进板的功率。 按[三维仿真说明](../pcb-design-workflow/references/3d-zh.md)执行。

需要温升反馈时用总入口 --only electrothermal。核实每个网同时工况、材料、板内热源与两面对流。计算冷态及温度反馈后的压降、局部铜损和热点坐标。复核输入功率与对流功率平衡、残差、迭代历史以及冷热网格收敛。下方单独运行 multilayer_dc.py 仅适用于指定均匀温度。 操作细节见[仿真工作流](../pcb-design-workflow/references/simulation-zh.md)。
