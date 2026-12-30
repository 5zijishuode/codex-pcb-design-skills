# 一键仿真和结果审查

本机工程根目录为 `$env:PCB_SKILL_ROOT`。一次运行处理同一个配置指定的分析，仿真间只共享用户明确提供的物理参数。热源、开关波形和高速端口模型不会自动相互替代。

参见[三维风冷、结温与电磁提取](3d-zh.md)。

机箱散热、宽带 S 参数及 EMC 请读[专项说明](enclosure-emc-zh.md)，示例见 examples/demo/advanced.json。

射频抗扰度和脉冲防护见[抗扰度建模与验证](immunity-zh.md)。由 Codex 自行执行下列命令并复核结果。用户只需描述场景。

## 运行

1. 对用户工程，在其指定目录或活动工程查找 `simulation.json`。多项目时优先明确指定的根工程和变体。若缺配置，读取图纸、板厂叠层、元件模型及负载，能确定的项目写入 `projects\<项目名>\simulation.json`。使用绝对路径指向原件或保持工程内相对路径。不得修改源工程或从示例猜测生产参数。只保留有数据的分析段，说明未运行部分。只要求评估时可以使用明确标记的假设场景。
2. 配置必须是 UTF-8 JSON，完整语法示例见 `examples\demo\simulation.json`。仅含 title 与 electrothermal、transient、si、cfd3d、junction、em3d、enclosure、natural、sparams、emc、conducted、cs、rs、esd、eft、surge 中的一个或多个。各段独立运行。路径相对于配置文件所在目录。手动双击 `一键仿真.cmd` 只跑示例并打开 HTML，拖入一个配置文件则跑该配置。Codex 在 PowerShell 调用以下命令，替换配置路径。
```powershell
$dir = $env:PCB_SKILL_ROOT
& $env:KICAD_PYTHON "$dir\skills\pcb-design-workflow\scripts\sim\run.py" --config "$dir\projects\项目名\simulation.json"
```
3. 只跑一项可追加 `--only electrothermal`、`--only transient` 、`--only si`、`--only cfd3d`、`--only junction` 、`--only em3d`、`--only enclosure`、`--only natural`、`--only sparams`、`--only emc`、`--only conducted`、`--only cs`、`--only rs`、`--only esd`、`--only eft` 或 `--only surge`。`--demo` 只验证基础六项。明确要求自检时，另用 examples/demo/advanced.json 与 examples/immunity/immunity.json 验证其余示例。交互使用可追加 `--open`。每次输出新目录 `reports\时间戳`，核对最新 report.html、summary.json、inputs.json、各项 result.json 及日志。退出码 2 表示有项目未验证，1 表示超输入限值，0 表示已计算且无已知超限。始终查看警告，特别是缺少限值、无源性或眼图未验证。
4. 记录版本、材料、边界、端口、负载依据、输入 SHA-256 和输出。模型只支持此手册描述的条件。报告格式完成或程序成功运行不能作为功能、耐压、温升、EMC 或协议合规结论。

## electrothermal · 稳态电热反馈

- board 是实际 .kicad_pcb。cases 使用 pcb-current-check 的 ref 和 terminals 约定。每个电气网络仅设一个同时加载的工况，供电和地分别建网。假设参考端等电位、指定电流。只有列出的网产生电损耗。不同运行模式分配置比较，不能将互斥工况相加。孔壁 plating_um、可选显式 stackup、均匀铜温直流求解细节见[载流技能](../../pcb-current-check/SKILL.md)。
- grid_mm 为电网格。thermal.coarsen 取 1 至 100 的整数，热网格间距为两者乘积。记录 ambient_C、基材面内 substrate_xy_W_mK 和厚度向 substrate_z_W_mK 导热率、铜导热率 copper_W_mK、正反面对流系数 top_h_W_m2K 及 bottom_h_W_m2K。单位分别为 °C、W/(m·K) 和 W/(m²·K)。热源 sources 各填 layer、KiCad 页面中心 xy_mm、矩形 size_mm、实际耦入板的 W。不得将整机输入功率、输出负载功率或已计算的铜损重复施加。
- 以铜层为热节点平面，按实际板框和局部铜覆盖率均匀化面内导热，考虑层间介质、圆孔铜壁导热及上下表面对流，边缘绝热。电阻率按局部铜温更新，20°C 基准 1.724×10⁻⁸ Ω·m，线性温度系数 0.00393/K。每轮重算电流分配和焦耳热，重新求热平衡。复核 history、热守恒、热点坐标和层图。热网格或电网格加密后比较峰值和位置。max_board_C 和各工况 limits 可选。
- 该板级任务只算板温。结温和风场另用三维仿真任务。未显式模拟辐射、散热器、外壳、焊料、接触热阻、逐种材料和复杂孔型。铜覆盖率均匀化会模糊细颈与狭缝，孔截面、图形铜与局部栅格会带来误差。网格超限或迭代不收敛时只报告未验证。

## transient · ngspice 开关瞬态

- netlist 使用可信的纯文本 SPICE 电路，首行标题、末行 .end。先将原厂模型展平并检查引脚、语法和版本。分析器接收 .model 和 .subckt 等电路定义，不接受 .control、.include、.lib 和自带分析语句。不要执行来源不明的指令。模型可用英文命名，电路主体用 ASCII。
- stop_s 为仿真终点，max_step_s 为最大步长，measure_from_s 为统计窗口起点。vectors 例如 v(sw)、v(out)、v(a,b)、i(Vin)、i(Lout)。max_abs 可按探针名给绝对限值。记录输入、负载、驱动、死区、寄生、温度、初始条件和器件模型。用多个周期区分启动、稳态与阶跃。将时间步长减半，检查尖峰和纹波收敛。wave.csv 为非均匀时间采样，均值与 RMS 按时间积分。未模拟反向恢复、寄生或真实驱动时不得报告真实器件应力。
- 与热分析联用时先核对电压和电流方向，在同一稳态窗口积分瞬时功率，扣除外部负载及已建模铜损，按封装传热分配到板。没有热分配依据就单独报告。此步骤不自动完成。

## si · 传输线与实测通道

- 选择 touchstone 或 rlgc，不能同时填写。reference_ohm 是单端实参考阻抗，at_Hz 为带内目标频点。双端口按 1 入 2 出。四端口须给 ports_inP_inN_outP_outN，按输入正、输入负、输出正、输出负列出真实端口号，例如 [1,3,2,4]。先转混合模，再分析差模传输和差转共模，不能靠网络名称推断极性。
- rlgc 输入 length_m、R_ohm_m、L_H_m、G_S_m、C_F_m、max_Hz 和可选 points。输入为单位长度常参数，直接计算传输线 ABCD 与匹配端口 S 参数。只能做给定参数的均匀线估算。要包含实际过孔、封装、损耗频变和连接器，应提供测量或电磁提取后的通道。不能仅凭 PCB 线长推断完整 SI。
- eye 可选，需 bit_rate_bps、rise_s（10% 到 90%）、swing_V。PRBS7 周期稳态、高斯边沿、匹配收发端、每 UI 64 个采样点。需真实直流点、足够带宽和频率分辨率。高于数据带宽置零，不凭空补 DC。缺少眼图条件时保留可计算的频域报告。核验去嵌参考面、无源性、时间窗、相位展开与频率收敛。低传输幅度附近群时延可能不稳定。无独立时钟抖动、IBIS 接收机、均衡、误码率和规范眼罩认证。

## 工具依据

[ngspice 文档](https://ngspice.sourceforge.io/docs.html) · [scikit-rf 网络分析](https://scikit-rf.readthedocs.io/en/latest/api/network.html) · [SciPy 稀疏求解](https://docs.scipy.org/doc/scipy/reference/sparse.linalg.html)
