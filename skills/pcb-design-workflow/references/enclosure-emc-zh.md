# 机箱散热、宽带网络与电磁兼容预评估

总目录 $env:PCB_SKILL_ROOT。先核对工程版本、仿真目标和可用输入，再读 simulation-zh.md 与 3d-zh.md 对应段落。下面五项各自独立，缺失数据只阻止受影响的任务。示例为 examples/demo/advanced.json。双击机箱与电磁仿真.cmd 会运行独立示例。把真实配置拖到该文件则按配置运行。报告和日志在 reports 下各自的时间戳目录。

```powershell
$d = $env:PCB_SKILL_ROOT
& $env:KICAD_PYTHON "$d\skills\pcb-design-workflow\scripts\sim\run.py" --config "$d\examples\demo\advanced.json"
```

可追加 `--only enclosure`、`--only natural`、`--only sparams`、`--only emc` 或 `--only conducted`。先核对 summary.json 的 exit_code、jobs、sha256 和各任务 warnings。工具成功执行不构成可靠性、安规或 EMC 认证。请保留网格、算例、原始数据和软件版本。

## 机箱与自然散热

使用 [NIST FDS 6.11.2 及 Smokeview 6.11.3](https://github.com/firemodels/fds/releases/tag/FDS-6.11.2) 的 Windows 本地版本。参考 [FDS 手册](https://pages.nist.gov/fds-smv/manuals.html)。项目内 tools/FDS/firemodels/FDS6/bin/fds_openmp.exe 在子进程中设置 MPI 和 OpenMP 环境，使用 2 线程。无需 WSL 或修改全局 PATH。

1. enclosure 进行机械送风，natural 禁止入口速度。两者均为非燃烧、低马赫数瞬态大涡模拟，+Z 朝上，默认重力 9.81 m/s²。由温度改变密度并驱动气流。turbulence 可选 WALE、DEARDORFF、VREMAN。小尺度低雷诺数流动应对照网格和实测，选用 LES 不能证明实际已湍流。
2. size_mm 是箱体内部长宽高，原点为最小角。cell_mm 为立方网格间距，每边至少六格，最多 200 万格。按真实安装朝向把 PCB、板卡、肋、隔板、散热片和障碍物分解为不重叠矩形体 blocks。xb_mm 顺序为 Xmin、Xmax、Ymin、Ymax、Zmin、Zmax。边界全部对齐网格。不能把缝隙舍入成实体。斜面、曲面、密集鳍片须检查阶梯近似或另建模型。
3. 受热实体填写 name、W 和 face，发热面可取 ±x、±y、±z，如 +z。功率均匀施加到一个完全外露的面，其他面和机箱壁绝热。只输入实际传给气流的功率。输入结损耗前必须分离板内传热等路径。没有固体内导热、辐射、缝隙泄漏和热容反馈，输出受热面温度不能直接当芯片结温。若需要共轭导热另用 cfd3d，结温另用 junction，保持边界和功率账一致。
4. vents 给在外壁上的矩形窗口，恰好一个方向零厚度。省略 inlet_m_s 为被动开口，正值为向内均匀送风速度，需要风扇工作点依据。至少一个被动开口。natural 适用于带通气口的浮力通风，不能模拟完全密闭箱通过外壁向外散热。ambient_C、stop_s、average_from_s、sensors 必填。测点逐个给 name 和 xyz_mm，选流体单元中心。timeout_s 默认 600，上限 1800。
5. 使用 tools/FDS/firemodels/SMV6/smokeview.exe 打开 case.smv，保留同目录切片。case.fds 为输入。case_devc.csv 中 T、U、Z、H、M 分别是空气温度、速率、单元上表面竖直分量、受热面中心温度、边界积分质量流量。单元中心速率和面心分量位置有别。result.json 把 M 换算成流出为正，按时间加权。核对总送风量、开口净质量差与蓄积、前后两半统计窗温差与速率差、回流和热堆积。逐次延长时间和细化网格，报告变化量。短算例只验证管线。

## sparams · 宽带 S 参数

沿用 em3d 的 board、真实叠层、孔铜、介质、cell_mm、padding_mm、frequency_Hz 与 ports。提供 start_Hz 和 points，起点大于零，终点为 frequency_Hz。4 至 10001 个等距采样点。支持 1 至 8 个共用相同实参考阻抗的竖向集总端口。端点和参考面必须真实连通。确认几何、连接器、参考方向、材料频率依赖和去嵌位置。网格点上限 300 万。默认 PML_8，空气余量至少 12 个网格步长。MUR 仅用于边界敏感性比较。max_steps 默认 40000，timeout_s 每次默认 420。

- 使用 [openEMS](https://docs.openems.de/en/latest/python/openEMS/openEMS.html) 在每个高斯子带轮流激励每一个端口，其他端口以额定阻抗终接。单个激励覆盖上限的 0.4 至 1 倍频率，跨带按子带求解，最多 12 带。频点间隔不等于真实分辨率，需足够时窗和能量衰减。材料电导率仅在指定上界按损耗正切拟合。宽带损耗应用实测色散模型复核。
- 每个 band 目录保存模型、波形、日志和复数功率波 waves.npz。用每路实际时间轴做傅里叶积分，按端口参考阻抗归一化，逐频点求解 S·A=B。拒绝弱激励、病态矩阵、超时和不收敛。用 scikit-rf 回读 Touchstone 并比对全部复数。network.csv 为幅度 dB，pcb.sNp 含相位。检查最大奇异值、互易性、跨频带变化、网格、参考面和校准。出现非无源或不对称时不得自动修平数据。二端口和四端口可在确认映射后提供给 si，未覆盖 DC 时不能自行补齐眼图所需频段。

## emc · 自由空间辐射发射

沿用上述 PCB 与端口参数。drive_port 从 1 起，frequencies_Hz 为升序的 1 至 32 个频点，incident_dBm 是逐频点进入传输线的正弦入射功率，需与端口阻抗及源频谱一致。distance_m 指远场观察距离，angle_step_deg 为球面采样步长，推荐先 10° 再 5°。检查远场距离、空气余量、六个记录面完整性、边界反射和方向图积分。每次只激励一个端口。

用闭合 Huygens 面记录 E/H 场，进行近远场变换，以端口入射功率归一化后按 1/r 计算总场有效值，输出 farfield.csv 和角度采样峰值 dBµV/m。近场面辐射功率与角向积分偏差超过 5% 提示复核，达到 25% 停止。误差判据仅用于筛查。忽略线束、机壳、地板、天线极化、相干多源和接收机检波。不得将近场记录量直接当成 3 m 或 10 m 测试值。

## conducted · 传导干扰

使用 transient 的受限 ngspice 网表与时间设置。输入包含实际供电网络、线束、接地、寄生和 LISN 或接收网络的 netlist，指定 vectors 里的电压 receiver、measure_from_s、start_Hz、end_Hz。最高分析频率每周期至少十点，最低频率覆盖四周期以上。按时间轴重采样，去直流后施加 Hann 窗并修正相干增益。spectrum.csv 给单边离散谱线 RMS，单位 dBµV。离散音调不落在频点上时会有误差。检查减半步长、延长稳态时间、源谱、共模与差模回路。示例 emi.cir 为简化网络。传导发射模块没有标准 RBW、准峰值或平均值接收机。另见[抗扰度、ESD、EFT 与浪涌预评估](immunity-zh.md)。没有对应标准、限值、布置和测量证据，不给合规结论。
