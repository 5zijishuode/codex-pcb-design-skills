---
name: pcb-routing
description: 完成多层 PCB 布线与实铜回填，复核参考面、回流、串扰、宽带 S 参数和阻抗约束。 Route layers and check impedance and returns.
---

[English](instructions.en.md) | [简体中文](SKILL.md)

**Language / 语言**　Honor the user's explicit language, then the language of their task. For a language-neutral request or the bilingual starter, use `PCB_SKILL_LANG` or the Windows UI language (Chinese → zh, otherwise en). Read [English operating instructions](instructions.en.md) for English tasks. Apply the same detailed constraints below, including linked technical references, in either language. Use the selected language for explanations, findings and deliverables. Pass `--lang en` or `--lang zh` to `pcb.cmd sim`. Keep identifiers, paths, units and raw evidence unchanged.

优先按用户指定语言，其次按任务语言作答。只有技能名或双语预设时依次参考 `PCB_SKILL_LANG` 和系统界面语言。中文环境用简体中文，其他环境用英文。以下中文规则及专项资料对两种语言同样生效，资料中的中文交付要求随本次语言选择调整。仿真时传入相应的 `--lang` 参数。

# 布线、参考面和实铜

先解析本技能目录联接的真实目标，取 `skills` 的上级目录作为工具仓库。若仓库下已有 `.pcb/runtime.json`，优先用该仓库的 `pcb.cmd` 调用工具。将示例中的 Python、Node 和 kicad-cli 分别替换为 `pcb.cmd python`、`pcb.cmd node`、`pcb.cmd cli`，保留参数和工程工作目录。首次使用或工具异常时运行 `pcb.cmd doctor`。需要布线、仿真或本地桥接时用 `pcb.cmd route`、`pcb.cmd sim`、`pcb.cmd bridge`。只执行可信安装目录的命令。手工安装、缺项或升级见[环境说明](../../docs/setup.md)，缺少依赖时先完成可验证的范围。

**设计与复核**　先处理关键环路和有时序约束的网络。普通网络试布后检查实铜和回流，比较最小宽度、过孔、分支和限制层。局部改线后连带复查邻网，约束冲突时回到布局协调。 按[设计与合理性复核](../pcb-design-workflow/references/design-review-zh.md)执行相关部分。由 Codex 操作工具，用户只需说明目标。

**功能与图面验收**　清理可避免的折返、碎线、无效支路和多余过孔，保持参考面、回流与已验证的时序。逐层检查实铜，禁止为外观牺牲电气约束。 见[验收步骤与 GitHub 依据](../pcb-design-workflow/references/acceptance-zh.md)。

先核对[共同约束](../pcb-design-workflow/references/constraints-zh.md)中的生效规则，按本板网络读取[专项检查表](../pcb-design-workflow/references/interfaces-zh.md)。接手已有工程先识别用户锁线、规则区、调长和保留支路。读[脚本索引](../pcb-design-workflow/scripts/README.md)及[历史故障 2b、2c](../pcb-design-workflow/references/lessons.md)，注意旧板专用设置。

## 先做通道规划

1. 画出实际叠层和逐层用途，标识连续参考铜、平面开槽、反焊盘密集带、隔离及天线边界。电源主干、关键逃线和返回路径同时规划。双层保留可用的回流铜，多层按真实介质和邻接参考布线，不能只凭层号指定方向。
2. 明确关键网络的端点、拓扑、线宽、间距、层、过孔、阻抗和时序预算。沿串阻、保护或滤波器跟踪整条通道。优先布局限制强的差分、时钟、开关回路、Kelvin 采样、反馈和射频，随后成组总线，普通低速线最后。先试布关键通道，拥塞时回到摆件或逃线调整。
3. 每条关键线沿路径检查邻层实际参考，避开平面裂缝、连续反焊盘和窄桥。同参考地换层时评估就近回流过孔，切换参考域时按已验证的回流方案处理。不得短接隔离地。相邻信号层长距离重叠时考虑错开或缩短耦合，正交走向不能代替参考面。
4. 阻抗用实际铜厚、介质厚度、材料、阻焊和周边铜求解，按层核对。差分两线保持相近扇出、参考、过孔和焊盘环境，记录缩颈及解耦范围。间距经验倍数只作筛查。按端点和延迟约束调长，分清对内偏斜与总线组间匹配。说明计量是否包括封装、过孔垂直段和串联器件。无要求不加蛇形。
5. 电源和地按[载流检查](../pcb-current-check/SKILL.md)确定铜宽、换层和焊盘连接。按网络设置铜区层、优先级、最小宽度、热连接和禁布规则，重填后检查实际颈缩、分割、孤岛、过孔连接和焊接条件。跨越铜区须检查真实电流绕行，不按区域投影直接判错。

## 本机双引擎自动布线

用 [本机环境](../kicad-mcp/SKILL.md) 的 KiCad Python 运行本技能 [route_multilayer.py](scripts/route_multilayer.py)。自动选网前核对工程的真实网名和层名。仅列入已确认可委托、至少两焊盘且无已布线、过孔或铜区的完整网络。已有半布线网络继续用局部工具或在明确允许的工程副本中单独规划。下面是假设四层板内层为参考面的示例。

```powershell
$S = Join-Path $env:PCB_SKILL_ROOT 'skills'
& $env:KICAD_PYTHON "$S/pcb-routing/scripts/route_multilayer.py" board.kicad_pcb --net '/LED' --net '/EN' --layers 'F.Cu,B.Cu' --engine both --passes 15 --timeout 180 --out trial-01
```

1. 明确允许走信号的层，六层板示例为 `F.Cu,In2.Cu,In3.Cu,B.Cu`，必须按工程替换。确认约束、禁布和现有锁线。--min-width 可附加一个本批网络共同的最小毫米线宽。不同网络类分批核对。电源面和地面不加入白名单。允许通孔穿越不保证反焊盘对平面无影响。
2. 脚本只在新目录工作。导出 Specctra DSN，FastRoute 把保留层标成 power，Freerouting 用 .rules 关闭保留层。引擎可计算其他网络，脚本仅将目标网的新线和普通通孔合并到未改动基板副本。超出白名单、目标网已有铜、非通孔新增、原有走线或焊盘变化均拒绝。项目外部规则、约束区、网络类和器件库仍需人工确认转换覆盖度。
3. 默认 both，或指定 --engine fastroute / freerouting。FastRoute 可用 --pairs、--tune 文件和 --heights 逗号分隔的逐层铜中心高度 mm。按引擎 --help 格式及实际项目提供，独立验收差分间距、时序和回流。该选项不能证明已达到阻抗或时序目标。
4. 检查 summary.json、各引擎日志、DSN/SES 和 after.json。仅考虑原生 DRC 零错误、未连数减少、警告与豁免数量不增加且忽略项一致的候选，再按未连接项、警告、过孔、长度排序。退出 0 表示选中候选且全板未连接为零，1 表示有改善但仍未完成，2 表示无可用结果或输入无效。只有 selected 对应的候选参与后续复核，失败目录仍可能有未合格板。
5. 不自动覆盖源板。比较警告具体内容及区域，复查过孔穿越和铺铜分割，按 [内层载流分析](../pcb-current-check/SKILL.md) 对比，回到完整项目副本核对原理图及制造规则。通过后按用户授权应用，重新载入并复验。脚本只复制同名板、工程配置和 .kicad_dru，不含原理图与完整库。

## 几何整理与自动化

- 先看整组通道，优先直线、合理 45° 斜切或平滑圆弧。仅对同网同层的连续无分叉路径判转角，区分走线方向和顶点夹角。清除多余短折、回头、残线和无收益换层，保留有电气目的的端接、测试点、DNP 或隔离绕行。对齐不得牺牲时序、阻抗或回流。
- 关键线可用 board_edit.py 的 path、via 或 route_list.mjs 明确规划。临时锁定前记录原锁集合。Freerouting 仅用于可委托网络，先排除关键线并保护铜区。route_keepouts.mjs 用 list 核对范围，按实际 --nets 和 --layers 添加。只撤销本轮临时对象。不要直接全局使用 unlock_tracks.mjs、replace_nets 或修改规则来清除报错。
- 双面局部补线可试 `node route_net.mjs --project P NET x1 y1 L1 x2 y2 L2`。用 --probe、--why 排查障碍，route_list.mjs 和 route_leftovers.mjs 先 --dry。检查 build/calls/75_manual.json 的时间、端点和换层，线与孔整组应用。自动生成的阶梯线、焊盘出口和过孔需逐处复查。内层或复杂约束超出脚本能力时改用能覆盖实际叠层的工具。
- GND 局部补接前用 gnd_graph.mjs、near.mjs 核查可达性，tie_gnd.mjs、stitch.mjs 只用于目标参考域。避免远距离绕地、无意义缝合或跨禁布区。按确切端点和层修复，不能为消除间距错误随意缩窄电源线。

每轮保存可恢复点，重填后按[验证技能](../pcb-verify/SKILL.md)复核。对同一批网络报告改前后长度、过孔、最窄处、偏斜和参考连续性。若连通改善却产生新的瓶颈，回退有问题的部分并换方案。

## 专项仿真与模型核对

**抗扰度代办**　校验参考面、过孔、跨缝与回流连接，分别估计走线及回路寄生量。标出 ESD、EFT、浪涌电流路径以及耦合至复位、时钟或通信线的可能位置。设置辐射抗扰的匹配端口、方向和极化，检查空场与网格。仿真任务不启动自动布线。 按[抗扰度建模与验证](../pcb-design-workflow/references/immunity-zh.md)执行。由 Codex 运行，按所选语言交付结果，不要求用户配置工具。

**机箱与电磁兼容**　完成重填和 DRC 后校核过孔、差分极性、跨分割和参考地。用 sparams 逐端口激励并回读 pcb.sNp。核对互易性、最大奇异值、频带接缝和参考阻抗。按真实端口顺序将二端口或四端口结果交给 si。用 emc 对同一几何的指定功率频点分析，明确线缆与外壳缺失。 参见[仿真输入与验收说明](../pcb-design-workflow/references/enclosure-emc-zh.md)。

**三维分析职责**　布线或重填后用 em3d 提取全板铜、孔、板框和介质。核对 geometry.json 中的层序、孔跨层、间隙、线宽和参考面。端口检查负 Y 变换、端点实铜及中间障碍。求场前核查最小网格特征与外边界。时域探针、网络参数与几何分开交付。 按[三维仿真说明](../pcb-design-workflow/references/3d-zh.md)执行。

使用 --only si。逐通道记录端点、实际层与线长、层换、过孔、平面、参考阻抗和端接。按真实映射选择实测或提取的 S2P/S4P，或有单位依据的单一均匀线 RLGC。报告目标频率插损、回波损耗、群时延、差转共模和眼图条件。布线改变须更新提取数据，不沿用旧 S 参数为新板放行。 操作细节见[仿真工作流](../pcb-design-workflow/references/simulation-zh.md)。
