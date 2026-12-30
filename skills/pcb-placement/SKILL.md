---
name: pcb-placement
description: 规划 PCB 分区、接口、去耦和功率环路，检查装配、散热、敏感信号和布线空间。 Place parts for return paths, cooling and assembly.
---

[English](instructions.en.md) | [简体中文](SKILL.md)

**Language / 语言**　Honor the user's explicit language, then the language of their task. For a language-neutral request or the bilingual starter, use `PCB_SKILL_LANG` or the Windows UI language (Chinese → zh, otherwise en). Read [English operating instructions](instructions.en.md) for English tasks. Apply the same detailed constraints below, including linked technical references, in either language. Use the selected language for explanations, findings and deliverables. Pass `--lang en` or `--lang zh` to `pcb.cmd sim`. Keep identifiers, paths, units and raw evidence unchanged.

优先按用户指定语言，其次按任务语言作答。只有技能名或双语预设时依次参考 `PCB_SKILL_LANG` 和系统界面语言。中文环境用简体中文，其他环境用英文。以下中文规则及专项资料对两种语言同样生效，资料中的中文交付要求随本次语言选择调整。仿真时传入相应的 `--lang` 参数。

# 布局与机械约束

先解析本技能目录联接的真实目标，取 `skills` 的上级目录作为工具仓库。若仓库下已有 `.pcb/runtime.json`，优先用该仓库的 `pcb.cmd` 调用工具。将示例中的 Python、Node 和 kicad-cli 分别替换为 `pcb.cmd python`、`pcb.cmd node`、`pcb.cmd cli`，保留参数和工程工作目录。首次使用或工具异常时运行 `pcb.cmd doctor`。需要布线、仿真或本地桥接时用 `pcb.cmd route`、`pcb.cmd sim`、`pcb.cmd bridge`。只执行可信安装目录的命令。手工安装、缺项或升级见[环境说明](../../docs/setup.md)，缺少依赖时先完成可验证的范围。

**设计与复核**　先锁定板框、孔位与接口，再摆放供电、去耦和敏感器件。比较关键回路、可走线空间、装配与散热。对每处主要取舍给位号及原因，读回双面实际位置。 按[设计与合理性复核](../pcb-design-workflow/references/design-review-zh.md)执行相关部分。由 Codex 操作工具，用户只需说明目标。

**功能与图面验收**　同类器件尽量对齐、方向统一，短回路与装配边界优先。检查实装后可见的极性、接口和位号，打开双面预览复核。 见[验收步骤与 GitHub 依据](../pcb-design-workflow/references/acceptance-zh.md)。

按[共同约束](../pcb-design-workflow/references/constraints-zh.md)建立基线。先读取实际封装、原理图、板框、叠层、外壳和装配面限制。只做布局时交付摆件和通道评估，注明尚未布线。

## 先定位不可移动对象

- 逐项记录板框、圆弧与开槽、基准、孔中心和孔径、螺钉头及支柱、接口位置与朝向、灯窗、按键、传感器坐标系、天线净空和限高。核实插合面、线束弯曲和工具可达。已有锁定件未经授权不动。
- 分清封装原点、中心、焊盘以及外形。优先原厂图纸或实测，照片按已知尺寸标定并注明误差。缺少 3D 模型不等于无碰撞。异形板按实际 Edge.Cuts 和内开槽校核，矩形边界只能初筛。
- 同时检查正反面庭院、插件脚伸出、排针背面、螺丝安装顺序、模板与返修空间。允许的悬边、背贴或模块下器件要有结构依据。留出探针、下载线和测试夹具位置。

## 按电流与信号路径摆放

1. 先画电源入口、保护、滤波、变换器、储能和负载之间的流向及返回路径。把输入旁路与开关器件构成的高 di/dt 回路收紧，让开关节点避开反馈和模拟区。散热铜、过孔、保险丝、分流器及大焊盘都需预留空间。
2. 每组电源脚配对去耦，比较焊盘到引脚和地的完整环路。晶体、负载电容和时钟脚局部成组。传感器和参考源考虑热源、磁性器件及板弯。模拟与数字分区依据回流，按设计连接不同地。
3. 外部接口预留入口保护及泄放，差分、DDR、射频、隔离和低功耗按[专项表](../pcb-design-workflow/references/interfaces-zh.md)检查。天线同时看板、壳、电池、螺丝和线束。重复通道可复用拓扑，旋转或翻面后重新核对引脚顺序、极性和散热条件。
4. 从密集封装、排针和连接器试走关键出口，估算通道宽度、换层空间、参考面和回流过孔。拥塞先调整可移动器件，再比较完整通道。机械或引脚约束冲突时给出位置及选项，不能直接换脚。

## 落图与复核

使用[共用工具](../pcb-design-workflow/scripts/README.md)。在 KiCad Python 中用 `place.py --project P --dump placement.json` 保存基线，`fp_sizes.py` 查库。批量摆放保留生成器和 placement.json，坐标为板框左上起算的毫米，注明产品前方。先用 `place.py --project P placement.json` 检查重叠、漏放和越界，确认适用后再用 --apply 写副本或 --mcp 生成批次。

按[kicad-mcp](../kicad-mcp/SKILL.md)回读底面角度、孔位和方向，重填并跑 DRC。用 render_board.py 输出双面布局图，标注观察方向，检查丝印、突出件和插拔空间。报告变动位号、固定件差异、剩余通道和未验证干涉。

## 多层逃线和电源预布局

按实际铜层与盲埋孔层对画逃线草图，分别检查密集 BGA 的信号出口、去耦换层、地回路和电源入口。比较多排通孔反焊盘在每层留下的实铜宽度。避免孔列切断铺铜、薄电源桥或回流狭缝。并联过孔靠近真实电流出入口，检查孔列到负载是否均匀接入。

在工程副本上对代表性空网做 [自动布线试验](../pcb-routing/SKILL.md)，将失败位置、层限制和拥塞反馈给摆件。电源铜已连通时，比较不同摆放下的最差压降与孔壁分流。暂未连通时只标出预计通道和预算。试布结果不直接替换已确认布局。

## 专项仿真与模型核对

**抗扰度代办**　从连接器到 TVS、再到回流端测量路径，分别列出保护前后走线、过孔与敏感节点相对位置。检查屏蔽搭接和回流是否绕过保护器件。用可追溯的寄生参数比较原布局和备选方案。无机箱、线束模型时限定为板级。 按[抗扰度建模与验证](../pcb-design-workflow/references/immunity-zh.md)执行。由 Codex 运行，按所选语言交付结果，不要求用户配置工具。

**机箱与电磁兼容**　确定机箱原点、重力方向、有效开口、风扇工作点和发热面。将板卡、散热片、梁和导风板拆成互不穿透的块体，记录简化掉的缝隙和倾斜面。逐网格核对风道、回流区和测点。保持几何及热载荷一致比较风扇开关，区分空气温度、表面温度、板温与结温。 参见[仿真输入与验收说明](../pcb-design-workflow/references/enclosure-emc-zh.md)。

**三维分析职责**　编制从 PCB 页面坐标到风道坐标的变换，记录进风方向、外壳净高、器件包络与板厚，核对底面器件和被省略的阻挡物。用 cfd3d 在相同压差、物性、功率和网格下复算布局。比较热点、出口温升和下游器件结温。复杂散热器与自然对流单列未验证。 按[三维仿真说明](../pcb-design-workflow/references/3d-zh.md)执行。

按实际封装、散热焊盘和层面布置面热源。将位置从板框坐标转换到 KiCad 页面毫米，检查热源覆盖和器件翻面。使用相同功率、环境、对流和网格比较候选，检查孔列、负载区、感温器件与参考电路的热点迁移。不得用板温直接判定结温。 操作细节见[仿真工作流](../pcb-design-workflow/references/simulation-zh.md)。
