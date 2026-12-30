# EMC 抗扰度建模与验证

## 受托仿真

用户只描述设备、接口、故障或目标。Codex 查找当前工程、变体、叠层、线束、负载、器件规格与可信厂商模型，先做有依据的项目。缺数据时只问影响结论的关键信息。说明实际运行、假设估算和未验证的区别。仿真请求不改原设计，不触发制板，不提供实际高压施加操作。不要要求用户整理网表、改配置或启动软件。

1. 区分外界干扰进入设备的抗扰度和本机对外发射。只说 EMC 时结合故障和目标判别，必要时分两组。输入端口、返回端、线缆、外壳、供电偏置和功能监测点必须明确。差模与共模分别建回路，不可默认所有地相连。
2. 在 `$env:PCB_SKILL_ROOT\projects\<项目>\<版本>\<工况>` 保留副本、模型、条件与来源。以 `examples\immunity\immunity.json` 为语法参考，按实际项目创建 UTF-8 JSON。示例 PCB 与保护电路相互独立。不得冒充同一实板或复制示例等级及限值。不同端口、工作点、等级或耦合网络分文件运行。
3. 按 [仿真工作流](simulation-zh.md) 使用现有 KiCad Python 执行。以下为 Codex 自检，用户无需操作。对实际项目将配置路径换成该工况的文件。

```powershell
$base = $env:PCB_SKILL_ROOT
& $env:KICAD_PYTHON "$base\skills\pcb-design-workflow\scripts\sim\run.py" --config "$base\examples\immunity\immunity.json"
```

退出码 0 仍须核查提示与缺限项目。1 表示存在超限，示例特意保留浪涌超限。2 表示至少一项未完成，检查各任务的 error.log、solver.log 和 summary.json。可用 `--only surge` 等复算。报告位于 reports 对应时间戳目录。记录输入哈希、工具版本、模型来源与适用温度。复测时保留前次结果。

## 电路输入

cs、esd、eft、surge 用 ngspice 求解，spicelib 读取二进制 RAW。配置的 netlist 指向带标题行、末尾 .end 的可信 SPICE 文件。先审阅并展开外部模型，去除 .control、.include、分析指令和外部执行内容。禁止直接运行不可信网表。pin、return 是已有的不同节点，各自应出现在某元件的前两个节点内。probes 取 1 到 16 个不重复的小写探针，如 v(pin)、v(pin,gnd)、i(vtvs)。用串联零伏检测源测支路电流，校验电流流入电压正端。绝对最大值、暂态允许值和功能阈值分开记录。

- **cs 射频传导**。关掉其他交流激励，保留直流工作点。open_V_rms 是开路有效值，source_ohm 是源阻抗，coupling_F 是串联耦合电容。start_Hz、stop_Hz 和 points 指定线性扫频，5 至 20001 点。limits 按探针给幅值上限，单位 V 或 A 有效值。端口注入的小信号分析不能代替真实 CDN、线束、调制和非线性整流。频率峰值靠边时按模型有效范围加扫。
- **脉冲通用**。level_V 取激励等级正数，polarities 通常取 [1,-1]。limits 为探针到 min 和/或 max 的映射。energy 列表每项包含 part、voltage、current 和可选 limit_J。成对探针须同时在 probes 内。输出 peak_W、positive_J（正功积分）与 net_J（带符号功积分）。检查偏置耗散和无功储能，不能直接认作结温或额定脉冲耐量。按对应波形、重复率、温度与器件曲线复核。
- **esd 静电**。接触放电电流近似，按等级缩放。每千伏取峰值 3.75 A，目标上升约 0.8 ns，30/60 ns 参考电流分别为 2/1 A。规定电流注入忽略枪与负载的相互作用，不预测空气击穿、枪体近场或任意接触点的实际波形。优先核查接口至保护器件的寄生电感和地弹。
- **eft 脉冲群**。5/50 ns 近似开路电压，source_ohm、rate_Hz、pulses、bursts、burst_period_s 表示源阻抗、群内频率、每群个数、群数和群起点间隔，tail_s 为末尾恢复时长。频率 1 kHz 至 1 MHz，每群 1 至 150 个，1 至 6 群，总计不超过 450 个。检查首尾峰值、群间恢复和重复应力，图形聚焦首脉冲，全程查 wave.csv。缩短序列须披露，不能外推整场功能。
- **surge 浪涌**。组合波网络按开路 1.2/50 μs 和短路 8/20 μs 拟合，峰值比约 2 Ω。additional_ohm 仅为附加串联阻抗，非负。分别建立线对线和线对地耦合模型，说明源与实载波形差异。需要实际交流相角、保护器件击穿或热行为时另建相应电路模型。

## rs 辐射抗扰

按[三维提取](3d-zh.md)和[宽带端口](enclosure-emc-zh.md)核对 board、cell_mm、padding_mm、ports 和边界。start_Hz 至 frequency_Hz 扫频，points 取 4 至 3001。field_V_m_rms 为入射场有效值。incidence 逐项列传播 direction（±x、±y、±z，实际使用 ASCII 正负号）及垂直的电场 polarization（x、y、z）。limits_V_rms 以字符串端口序号从 1 起给电压有效值上限。每方向以 openEMS 分别计算空场和带板场，按中心空场幅度归一化，超出 0.8 至 1.2 区间拒收。空场单点不代表场均匀性。端口匹配电阻与无源板只用于感应电压筛查。未建模线束、外壳、接收器和固件不得推断整机表现。

## 验证与交付

- 自检可由 Codex 用 KiCad Python 运行 tests/check_immunity.py。确认源波形、匹配负载、开短路与时间分辨率。对关键工况另存 refine 为 true 的配置重算，检查实际时间间距和峰值漂移，必要时进一步减小 max_step_s、延长 stop_s。单次时长与最大步长之比限 180 万。EFT 要复核每个脉冲边沿以及间歇期的电路动态。射频按峰区细扫并复核网格、端接和频带。数值不稳定则列未验证。
- 报告先写工况、最高风险、测点、极性或频率、实算值、阈值及其来源、差额和建议。附未覆盖项、优先改动、同条件复算与所需实测。仿真不能签发 IEC 合格或功能等级，缺失阈值绝不显示通过。

## 参考范围

参照 IEC 各专项的适用范围核对产品要求及适用版本。静电见 [IEC 61000-4-2](https://webstore.iec.ch/en/publication/68954) 和 [TI 资料](https://www.ti.com/lit/ug/slvu917/slvu917.pdf)。辐射和传导射频分别见 [4-3](https://webstore.iec.ch/en/publication/59849) 与 [4-6](https://webstore.iec.ch/en/publication/86093)。脉冲群见 [4-4](https://webstore.iec.ch/en/publication/4222) 和 [TI 资料](https://www.ti.com/lit/ug/tidub36b/tidub36b.pdf)。浪涌见 [4-5](https://webstore.iec.ch/en/publication/4223) 和 [TI 资料](https://www.ti.com/lit/wp/slyy152/slyy152.pdf)。上述简化参数只服务工程筛查，无标准版本等效声明。
