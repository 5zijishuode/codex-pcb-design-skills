# 三维散热、芯片结温与 PCB 电磁建模

三个配置段可独立运行。沿用[总仿真流程](simulation-zh.md)的路径、退出码和输入哈希。示例位于 $env:PCB_SKILL_ROOT\examples\demo。直接双击根目录的一键仿真.cmd 可验证六类独立模型。将 ports.json 拖上去可单独验证双端口求场。真实项目请从该项目生成配置。

## 执行顺序

1. 固定板版次、工况、环境、器件数据手册和模型版本。分清测量、典型值、最坏值及假设。先从项目读取确定的信息。缺失参数单列，在其余可做的任务上继续。
2. 风道与封装用单独的简化几何。确认它们与 PCB 版次、方向、尺寸和功率表一致。电磁模型直接读取 KiCad 文件。板文件若有未保存编辑，应使用明确指定的磁盘版本并记录差异。
3. 运行 `--only cfd3d`、`--only junction` 或 `--only em3d`。只有明确要求求场、端口可信、资源允许时，才将 em3d.solve 设为 true。记录输入、网格、边界和模型遗漏。
4. 报告最高板温、结温与限值的差、热流方向、残差、模型适用性。把几何成功、时域求解成功、网格收敛、实测相关和产品合规分别列出。变更叠层、铜、孔、布局、外壳、功率、端口或气流后重算受影响部分。

## cfd3d · 三维稳态层流和共轭传热

- 参见 simulation.json 和 refine.json。board_mm 为矩形板长、宽、厚。以板底一角为原点，气流沿 +X，Y 沿宽度，Z 从板底向上。air_height_mm 为板顶至风道顶净高。cell_mm 控制立方体素。所有尺寸和坐标须落在网格线上。不自动从封装外观推测发热体或高度。总计不超过 65000 体素，板厚至少一层，芯片不得堵住顶面或跨入进出口。
- air_k_W_mK 是空气热导率。rho_kg_m3、nu_m2_s、cp_J_kgK 分别是密度、运动黏度和定压比热。gradient_Pa_m 是沿风道压降除以长度的正值，单位 Pa/m。需要工作点或压差依据，不能直接填风扇标称自由风量。ambient_C 同时用于进气温度与底部环境。bottom_h_W_m2K 表示板底等效换热。board_kxy_W_mK、board_kz_W_mK 表示板材含铜后的面内和厚度方向等效导热率。
- board_W 是均匀施加于板内的其他损耗，可省略。若把 electrothermal 的铜损汇总至此，需要记录工况和均匀化误差。chips 每项为 ref、corner_mm（封装占地最小 X、Y）、size_mm（长宽高）、W（结耗散）、r_jb_KW、r_jc_KW 和可选 limit_C。功率只加到结点一次。芯片块等温，封装至板通过结板热阻及半体素板材热阻相连，结壳热阻连接到等温外壳。模型忽略独立焊料、散热片与相邻封装接触导热。
- 采用 lbmpy 的 D3Q19 格子和权重、本地 Numba BGK 碰撞推进、Guo 体力及半格反弹边界。流场进出口周期重复，侧壁与顶部无滑移。固体只通过传热影响温度。恒物性、低马赫数、不可压稳态层流。热计算采用守恒面通量投影和一阶迎风，入口定温、出口零导热通量，顶面与侧壁绝热，底面定换热系数。忽略浮力、辐射、自然对流、湍流、风扇叶片、复杂机箱及双向物性反馈。
- 默认 lattice_nu 为 0.05，范围 0.01 到 0.12。时间步为 lattice_nu × 网格间距平方 / 物理运动黏度，使用 SI 单位。峰值格子马赫数达到约 0.1、密度超界、明显回流或超步数均停止。优先细化网格，必要时减小 lattice_nu、增加 max_steps 并重新检查稳定性，禁止为通过检查篡改实际压差。每 50 步比较速度场，默认 tolerance 为 0.0001，max_steps 为 3000。按水力直径雷诺数、障碍物尾流和实际工况复核层流条件。低速时如果浮力与强迫流动相当，需要补充其他模型或实测。
- 核对 inlet_m_s、peak_Mach、Re_Dh、face_correction、balance_rel。输入功率应等于空气带走功率与板底换热的和。将体素边长减半并比较流速、峰值、热点位置、温升与设计裕量。守恒本身不能证明网格收敛。duct.vtk 可用 ParaView 打开，坐标 mm，速度 m/s，温度 °C，material 为 0 空气、1 板、2 起为各芯片外壳。真实结温在 result.json 的 chips 数组。

## junction · 分段瞬态结温

- 输入 ref、初始结温 initial_C、结板热阻 r_jb_KW、结壳热阻 r_jc_KW、等效结热容 Cj_JK 和可选 limit_C。profile 按时间顺序，每段填写 duration_s、W、board_C、case_C。只在边界温度有依据时使用，不能把环境温度随意当作板温和壳温。
- 结点功率平衡为 Cj dTj/dt = P − (Tj − Tb)/Rjb − (Tj − Tc)/Rjc。对每段常值边界做指数精确积分，连续继承上段终温。junction.csv 保存采样波形，报告给出峰值及时间、时间常数和裕量。缺少热容时仅可使用稳态模型。重复脉冲需扩展周期直到峰值稳定。
- 两个结温任务都需要有依据的双热阻紧凑模型，确认封装、焊盘、安装和边界条件。禁止将 θJA、ψJT、ψJB 直接填成独立热阻，也不能未经验证拼接来自不同测试条件的 θJC 与 θJB。单热容无法拟合多时间尺度的结到环境瞬态热阻抗。用厂商模型、瞬态曲线、测温点及误差范围交叉核对。参考 [TI 封装热指标说明](https://www.ti.com/lit/an/spra953d/spra953d.pdf)。

## em3d · 从实际 PCB 提取 CSXCAD 三维几何

- board 为 .kicad_pcb 路径。用 pcbnew 只读加载、在内存重填铜，读取板框和内切口、铜层顺序、厚度、介质、焊盘、线段、圆弧、覆铜和圆形过孔。按层和网络布尔合并，裁剪板框与钻孔，保留内孔。几何坐标为 KiCad 页面 X、负 Y、顶铜中心 Z=0，向底层为负，单位 mm。圆弧采用离散多边形，需对比最细特征。机械槽孔、背钻和后加工需另建模型。
- 有金属化孔时给 plating_um，假设板中孔径为成品内径，外径增加两倍镀层厚度。孔壁用有限厚 PEC 圆筒，保留起止层和空气芯。层铜采用中心面零厚 PEC，介质延伸至相邻中心面。省略导体损耗与粗糙度、阻焊、丝印、器件封装、焊点、连接器和外壳。含铜文字、特殊焊盘、刻槽和复杂局部叠层需逐一对照。不能据此签核损耗、EMC 或制造。
- 先读板文件物理叠层。可按载流技能的 stackup 显式提供每层 layer、um、z_mm。若介质数据缺失或分层复杂，提供自顶向下逐间隙的 dielectrics 数组，每项给 epsilon_r 与 tan_delta。也可显式给统一的 epsilon_r 和 tan_delta，需标明均匀化依据。KiCad 默认材料仍需板厂确认。frequency_Hz 为示例求场频带上界及介质损耗拟合频率。电导率按 2πfε₀εr tanδ 计算，宽频带不含色散。
- cell_mm 为最大网格步长，padding_mm 为各侧空气余量。网格经过板边、铜层中心和端口。检查波长、孔铜、缝隙、线宽、介质厚度和边界距离。对于孔壁小于网格的模型，先局部细化或采用经验证等效模型并复查导通。使用 geometry.json 核对板框、网络、层序、孔及坐标，用 tools/openEMS/AppCSXCAD.exe 查看 geometry.xml，按层核对 layers.png。无端口时到此结束。
- 端口语法见 ports.json。每项给 KiCad 页面 xy_mm、signal_layer、signal_net、reference_layer、reference_net、ohm。两个网络须在同一 XY 各有实铜，中间不能穿过导体或孔。检查参考面连续性及真实回流路径。端口沿 Z，从参考导体指向信号导体，第一端口激励，其余匹配终接。禁止猜地、跨分割或用单端端口直接代表差分。生成 model.xml 后可以复查或在副本调整。
- 可选 solve 为 true 时调用 openEMS，最多 300 万网格点、2 线程、450 秒。默认六面 MUR 边界、中心频率为 0.7 倍上界，半带宽为 0.3 倍上界，20000 步上限，能量衰减目标 −50 dB。核对 solve.log、port_ut_*、port_it_* 和 ports.png。该设置只适合带限端口响应试算。对照更大空气盒、吸收边界和细网格。端口电流与电压时间采样可能错位。em3d 只验证单次激励。需要多端口 S 参数、辐射发射或机箱湍流时请读[机箱与电磁兼容](enclosure-emc-zh.md)。经校准的 Touchstone 文件另用 si 处理。

## 本机运行环境与复测

参考配置在 tools/cfd 放置 lbmpy 1.4、pystencils 1.4、Numba 0.64、llvmlite 0.46、Shapely 2.2。流体计算使用 tools/pcb-dc 下的 SciPy。tools/openEMS 保存 [Windows openEMS 0.0.36](https://github.com/thliebig/openEMS-Project/releases/tag/v0.0.36)、CSXCAD 0.6.3 和 Python 3.11 绑定，独立进程加载 NumPy 1.26.4 和 SciPy 1.13.1。请勿将这些目录写入系统 PATH 或覆盖 KiCad 的 NumPy。参考 [openEMS Python 接口](https://docs.openems.de/en/latest/python/openEMS/openEMS.html) 和 [lbmpy](https://pycodegen.pages.i10git.cs.fau.de/lbmpy/)。

```powershell
$D = $env:PCB_SKILL_ROOT
& $env:KICAD_PYTHON "$D\tests\check_3d.py"
& $env:KICAD_PYTHON "$D\skills\pcb-design-workflow\scripts\sim\run.py" --config "$D\examples\demo\ports.json"
```
