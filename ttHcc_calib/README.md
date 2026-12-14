# ttHcc μ-tag calibration · 2024 D_tqq

这项校准要回答一个问题。**对同一种真实 flavor，AK8 jet 进入 Rcc、Rbb 或 RF 的概率在数据和 MC 中相差多少？** 以双 c 为例，最终要测的是数据与 MC 的双 c 标记效率之比，并验证它能否用于 ttHcc V6。第一遍得到的 QCD 权重修正控制样本的运动学。第二遍得到用于区分 flavor 的次级顶点（SV）质量模板。要得到标记效率的尺度因子（SF），还要从数据中拟合各 flavor 的贡献。

在 lxplus 从 `/eos/user/h/hanw/Fatjet_Calib/mutag-calib` 运行。分析代码在 `ttHcc_calib/`，官方包 [mutag_calib](../mutag_calib/) 保持只读。本文对照的上游版本为 `b3875cb`。

## 完整校准流程

**当前做到第 2 步。** 2024 D_tqq 第二遍 nominal 已合并。查作业、合并 JES/JER 和画图见 [第二遍操作指南](SECOND_PASS.md)。已经看过区域图，可以直接看[第二遍计数示例](#为什么还需要拟合)和[哪些工作需要重读 NanoAOD](#下一步需要重读-nanoaod-吗)。第 3–6 步是后续分析方案，目前 ttHcc 没有可直接运行的三分区制卡、拟合或 SF 发布入口。

| 步骤 | 处理什么 | 交给下一步的结果 |
|---|---|---|
| 0 · [冻结输入](#2024-输入) | BTagMu、QCD 和非 QCD MC，核对认证、触发、曝光、截面、生成权重和 V6 工作点 | 样本清单、配置和覆盖记录 |
| 1a · [第一遍 PocketCoffea](#第一遍的选择顺序) | 在工作点选择前建立共同分母，记录候选位置、运动学、区域和 MC truth | 分块合并归一化后的 `output_all.coffea` 和 GParT probe 表 |
| 1b · [推导并验证 QCD map](#第二遍生产前的-qcd-map-验证) | 在 inclusive 数据中扣除非 QCD 背景，按位置估计 QCD 的 pT、η、τ₂₁ 权重 | 冻结的 map、统计合并组及闭合检查 |
| 2 · [第二遍 PocketCoffea](SECOND_PASS.md) | 重读同一批 NanoAOD，只给 QCD 乘对应 map，填 Rcc、Rbb、RF | SV 质量 × τ₂₁ 模板、分区计数、权重矩和 nominal 关联表 |
| 3 · [制作拟合输入](#制作拟合输入) | 选定互斥通道、SV 状态、分箱、flavor 分组和系统学相关性 | 模板核对表、ROOT shapes、Combine datacard 和统计模型 |
| 4a · [三分区联合拟合](#三分区联合拟合) | 先用模拟检验能否分出各 flavor，再在数据上同时拟合三区域 | 控制样本中的效率、SF、协方差和拟合诊断 |
| 4b · [从控制样本到信号](#从控制样本到信号) | 检查 μ-tag、τ₂₁ 及 QCD 与 ttH 拓扑差异 | 经验证的适用范围、迁移修正或额外不确定度 |
| 5 · [发布校准结果](#发布校准结果) | 固定结果版本及相关变化，回读核对 | correctionlib JSON、结果表、误差分解和使用说明 |
| 6 · [在 Pepper 中验证](#在-pepper-中验证) | 逐通道验证目标样本上的区域权重与迁移 | 0L、1L 的闭合和产额对照，通过后再接入分析 |

步骤 0–5 对应[上游 README](../README.md) 的主线。信号迁移需要在发布前完成，相关 MC 研究可以与制卡并行。第 6 步是 ttHcc 的应用环节。

**版本约定**　每个已提交批次的 worker 从本批次的 `analysis.tar.gz` 解包。该批次的 `merge.sh`、`plot.sh` 也使用冻结代码。工作树改动用于下次打包，或从仓库显式调用的 `ttHcc_calib.plot`。现有分片可直接供新版绘图读取。重新绘图时用独立输出目录保留原图。

## 从哪里读代码

| 要查的问题 | 入口 |
|---|---|
| 一次处理包括哪些 skim、calibrator、权重、类别和直方图？ | [configs/reweighting.py](configs/reweighting.py) 的 `make_config` 和 `histograms`。这是可交给 PocketCoffea 原生 runner 的 Configurator。 |
| 某个事件或 AK8 在哪一步被淘汰？ | [processors/base.py](processors/base.py) 的 `MuTagProbeProcessor`，沿 skim、校准后运动学、μ 匹配、质量窗记录事件数和 AK8 数。 |
| D_tqq 如何计算？如何改 WP？ | [processors/reweighting.py](processors/reweighting.py) 的 `DtqqReweightProcessor` 在共同分母上计算分数和区域。阈值在 [configs/2024.json](configs/2024.json)。 |
| HLT、Golden JSON、事件质量、PU、亮度、cut 和重加权分箱在哪？ | [configs/2024.json](configs/2024.json) 记录 2024 选择、重加权分箱和引用的官方配置。Golden JSON 路径由 PocketCoffea 环境解析。 |
| JEC/JER 对应哪个版本？ | [configs/jme_2024.json](configs/jme_2024.json) 固定 payload 和版本。[calibration.py](calibration.py) 对接 Pepper 中心 AK8 运动学和上游 soft-drop 排序接口。 |
| 有哪些 data/MC？ | [datasets/2024.json](datasets/2024.json) 含分组、DAS 名称、PFN、文件规模和 MC 有效截面。[覆盖记录](datasets/data_coverage_2024.json) 和 [待确认截面](datasets/pending_rates_2024.json) 单独保存。 |
| 如何从第一遍切换到第二遍？ | [configs/templates.py](configs/templates.py) 调用第一遍的 `make_config`，注册 [模板处理器](processors/templates.py) 和 [模板配置](configs/templates_2024.json)。 |
| 每个分片如何准备、验证和合并？ | [batch/prepare_templates.py](batch/prepare_templates.py) 冻结配置和输入，[batch/process.py](batch/process.py) 逐文件运行，[batch/template_ops.py](batch/template_ops.py) 查询和合并。 |
| 信号形状与运动学权重的入口在哪？ | [configs/signal_response.py](configs/signal_response.py) 使用单独的 [信号目录](datasets/signal_response_2024.json)。[make_maps.py](make_maps.py) 对接上游运动学重加权导出函数。 |

公共处理器派生自上游 [fatjetBaseProcessor](../mutag_calib/workflows/fatjet_base.py)。非孤立 μ、μ 和 SV 匹配、SV 修正质量、flavor cut、prescale 和 soft-drop 校准直接调用共享实现。新增 tagger 区域时，可继承 `MuTagProbeProcessor`，在 `define_common_variables_after_presel` 调用父类后添加分数和区域，在对应 Configurator 注册类别与直方图。项目启动脚本使用仓库上一级的 `calibration_env_20261029` 和固定容器。两个旧 D0 工程不在新包的运行依赖中。

## 绘图入口与上游实现

在仓库根目录运行 `ttHcc_calib/run_python.sh -m ttHcc_calib.plot --help`。所有 ttHcc 绘图命令都从这个入口启动。

| 子命令 | 输入 | 产物 |
|---|---|---|
| `parent MANIFEST [--pt-only]` | 父批次的 manifest、合并直方图、官方分箱 pT 缓存；旧分箱首次从 probes 补填 | `plots/` 下按过程、三种及五种 flavor 的重加权前图 |
| `stacks INPUT.coffea` | 已保存的 inclusive 堆叠直方图 | 输入文件旁的 `plots/`，可直接重画重加权后的结果 |
| `reweighting MANIFEST MAP_DIR` | 父批次、三张 correctionlib map | 三张 map 的闭合对照、CSV 和每种权重的堆叠。重用父批次 pT 缓存 |
| `tagger MANIFEST MAP_DIR` | 父批次 probes、冻结 WP、三张 map | `tagger_diagnostics/` 下的通过、未通过和 Xbb 诊断图 |
| `validate MANIFEST MAP_DIR` | 全年生产直方图、三张 map、原闭合 CSV 和冻结 probes | `validation/` 下的分箱、负权重、边界、tagger 与参考分数检查 |
| `map-shapes FIRSTPASS CAMPAIGN` | 第一遍 nominal 目录与已推导 map 的 JES/JER 目录 | `CAMPAIGN/plots/` 下每套变化的 pT、η、τ₂₁ 闭合图、二维投影和比较表 |
| `templates INPUT.coffea [--shapes MC.coffea] [--output DIR]` | 第二遍已合并的 nominal 模板，可选独立 JES/JER 模板 | 分区图、SV × τ₂₁、变化对照、效率表和图索引 |

| 分析内容 | 使用的实现 | ttHcc 的选择 |
|---|---|---|
| Inclusive 堆叠 | 官方 workflow 使用的 PocketCoffea `PlotManager`；μ-tag 的 `classify_samples` 和官方配色 | 过程分组含额外 ttbar 通道，另提供五种互斥 truth flavor |
| 分区图 | [plot.py](plot.py) 给 tagger 诊断和验证图绘制带符号的 MC 堆叠、统计误差和 Data/MC 比值 | 分区使用冻结的工作点 |
| GloParT Xbb 分数 | Parquet 的[计算函数](processors/reweighting.py) 按[官方 processor](../mutag_calib/workflows/fatjet_base.py) 的分量顺序计算 | inclusive 和 τ21 子集使用同一函数 |
| 直方图分箱 | 直接复制[官方 Run 3](../mutag_calib/configs/pt_reweighting/ptreweighting_run3.py) 的 pT、φ、质量、原始 soft-drop、τ₂₁、μ pTrel 和三张 map 定义。每次创建独立副本 | 1D pT 为 250–1000 GeV，map 的末格覆盖 900–2500 GeV。[2024 配置](configs/2024.json) 保留分箱记录，测试核对各轴。X2p、分数、校准后 soft-drop、模板切片在本地定义 |
| 第二遍填图 | [官方 mutagAnalysisProcessor.fill_histograms](../mutag_calib/workflows/mutag_processor.py) 将各直方图的权重传入 PocketCoffea，名义图用上游 `sum_histograms` 按年份、样本和类别求和 | 按 probe 计算 QCD 因子。单独处理无权重的 JES/JER 计数和只覆盖部分 dataset 的 PS 变化 |
| 运动学权重 | 官方 `pt_reweighting` 推导 map；分区图与闭合图共用一次 nominal 权重计算函数 | 从数据扣除本批次全部非 QCD 背景，比较 2D 与两种 3D 分箱 |
| 触发与对象参数 | [2024 配置](configs/2024.json) 给出上游 object preselection、Run-3 trigger 和 prescale 文件路径 | 保留 Tight Lepton Veto ID、Pepper AK8 校准、X2p 窗、固定候选及 V6 分区 |

## 第一遍的选择顺序

| 顺序 | 对象 | 执行条件和计数含义 |
|---|---|---|
| 1 | 事件 | 完整输入记为 `input`。依次要求 `PV.npvsGood ≥ 1`、配置的 event flags、data 通过 Golden JSON 的 run/lumisection。MC 的认证步骤透传。 |
| 2 | 事件 | NanoAOD 原始集合依次要求至少一个存储 pT ≥ 200 GeV 的 FatJet、至少一个存储 soft-drop 质量 ≥ 30 GeV 的 FatJet、至少一个 pT ≥ 3 GeV 的 Muon。前两个条件可以由不同 AK8 满足。 |
| 3 | 事件 | BTagMu data、QCD 和非 QCD 控制区 MC 都要求四条 BTagMu HLT 至少一条为真。到这一步，AK8 数统计通过该步的事件内全部输入 FatJet。 |
| 4 | AK8 | MC 若缺少 reco 重味强子计数，上游先要求 `genJetAK8Idx ≥ 0`，从匹配的 GenJetAK8 取缺失计数。已有 reco 计数时直接使用。 |
| 5 | AK8 | 从 raw 四动量做中心 AK8 PUPPI JEC，MC 再做 nominal JER。按校准后 pT 稳定降序排列。上游用校准后的 subjets 计算 soft-drop 质量，并按同一 AK8 排列关联回去。 |
| 6 | AK8 | 逐 jet 要求校准后 pT > 300 GeV、abs(η) < 2.4、校准后 soft-drop 质量 > 30 GeV 和 Tight Lepton Veto Jet ID。配置值为 4，2024 NanoAODv15 走 PocketCoffea Jet ID payload。cutflow 分别列运动学、质量、ID。保留至少一个合格 AK8 的事件。 |
| 7 | μ 与 AK8 | 上游选择 pT > 5 GeV、abs(η) < 2.4、`tightId` 为真、`pfRelIso04_all > 0.15` 的 μ。每个 μ 匹配给全部合格 AK8 中最近的一个，要求 ΔR < 0.8。 |
| 8 | AK8 | 从合格 AK8 固定前两名并记录原位置 `pos=0,1`，每个候选须已匹配至少一个合格 μ。第三名可以匹配走 μ。即使第一或第二名没有 μ，第三名也不会递补。 |
| 9 | AK8 与 SV | 对已 μ-tag 的候选计算 `mreg_X2p = mass_raw × globalParT3_massCorrX2p`，其中 `mass_raw = Nano FatJet.mass × (1 − Nano rawFactor)`。闭区间 50–200 GeV 内至少有一个 probe 才保留事件。在这些事件内，上游先向**全部已 μ-tag 的固定候选**分配修正质量后的 SV（最近邻，ΔR < 0.8），再按已计算的质量窗取最终输出。窗外邻居可以拥有自己的 SV。 |
| 10 | probe | 给共同分母中的每个 probe 填 inclusive 和适用的 D_tqq 区域，另外填 `tau030`。D_tqq 工作点和 τ₂₁ < 0.30 均在分母建成之后使用。 |

直接复用的物理代码见[非孤立 μ](../mutag_calib/lib/leptons.py)、[μ 匹配](../mutag_calib/lib/muon_matching.py)、[SV](../mutag_calib/lib/sv.py)、[flavor](../mutag_calib/configs/fatjet_base/custom/functions.py) 和 [soft-drop 校准](../mutag_calib/lib/calibrators.py)。官方通用第一遍在 [ptreweighting_run3.py](../mutag_calib/configs/pt_reweighting/ptreweighting_run3.py)。本次复用核对使用本地 `upstream/main` 的 `b3875cb`；历史生产的代码和配置以各批次冻结包为准。

## D_tqq 区域与 flavor

令 H = Xbb + Xcc，D_tqq = H / (H + QCD + TopbWqq)，B = Xbb / H。四个输入取自 FatJet 的 `globalParT3_*` 概率，均须在 [0,1] 且总分母为正。有效的 H = 0 落 RF，缺失或无效输入记为 `invalid`。分数的 float32 运算及阈值比较对照了 Pepper V6。[Pepper 公式](/afs/cern.ch/user/h/hanw/pepper/pepper-tth/pepper/processor_ttHcc_boost_base.py) · [2024 WP](/afs/cern.ch/user/h/hanw/pepper/pepper-tth/data/flav_tagging_wps_boost_dtqq.json)

| 区域 | probe 条件 | cc 测量用途 |
|---|---|---|
| RF | 有效，D_tqq < 0.7874 | fail |
| Rcc | 有效，D_tqq ≥ 0.7874，0 ≤ B ≤ 0.80 | pass |
| Rbb | 有效，D_tqq ≥ 0.7874，B > 0.80 | fail |
| invalid | 分数无效 | 单列，保留在 inclusive 中，排除在有效效率分母之外 |

有效 probe 的 cc 效率分母为 Rcc + Rbb + RF。四个区域按 **jet 数** 加回 inclusive。一个事件可以贡献两个不同区域的 probe，所以区域事件数可以重叠。`tau030` 是平行子集，τ₂₁ 取 τ₂/τ₁，τ₁ ≤ 0 时使用上游的正无穷约定。

MC 的 `bb` 要求 hadronFlavour = 5 且至少两个 b 强子，`cc` 要求 hadronFlavour = 4、没有 b 强子且至少两个 c 强子。`b`、`c` 分别是余下的 b、c jet，`l` 为 hadronFlavour < 4。data 只按观测量分类。独立的 ttHcc/ttHbb 响应入口使用相同 probe 选择，略过 BTagMu HLT，只配置 genWeight 并按样本总生成权重归一化。该入口给出重建 probe 形状，Higgs 子粒子真值匹配仍属后续研究。

## 权重与校准

控制样本中每个 probe 继承其事件权重。data 权重为 1。MC 使用带符号 genWeight、亮度、有效截面、上游 trigger prescale 和 pileup。PocketCoffea 在合并后的 dataset 上按总 genWeight 归一化。截面单位为 pb，亮度配置为 109,950 pb⁻¹。环境中的 Golden JSON 与冻结记录的 SHA-256 相同。pileup 使用 2026-04-15 的 `Collisions24_BCDEFGHI_goldenJSON`。

触发 OR 包括 `BTagMu_AK4Jet300_Mu5`、`BTagMu_AK8Jet170_DoubleMu5`、`BTagMu_AK8Jet300_Mu5` 和 `BTagMu_AK8DiJet170_Mu5`。前两条任一命中时 MC prescale 权重为 1，否则 AK8Jet300 命中时取 1/2，最后只命中 AK8DiJet170 时取 1/12。正式解释绝对产额前仍需核实已覆盖 run 对应的记录亮度、逐 LS prescale 和 OR 的有效暴露量。[上游 prescale](../mutag_calib/configs/fatjet_base/custom/scale_factors.py)

AK8 JEC 使用 `Summer24Prompt24_V5_DATA/MC`，JER 使用 `Summer24Prompt24_JRV2_MC`，对应 2026-07-16 的 AK8 payload。JER 分辨率和混合匹配采用 Pepper 的输入 Nano pT、ΔR < 0.4 及 abs(pT − pTgen) < 3 × pT × resolution。随机展宽采用 PocketCoffea 的确定性抽样，重分 chunk 得到相同结果，和 Pepper 分别运行时随机数可以不同。soft-drop 使用上游环境的 2026-06-05 AK4 PUPPI V3 subjet JEC。完整路径见 [JME 配置](configs/jme_2024.json)。

## 2024 输入

| 组 | DAS 数据集 | 归一化分组 | 文件 | 选择前事件 |
|---|---:|---:|---:|---:|
| BTagMu C–I | 8 | 8 | 1,393 | 425,811,288 |
| QCD MuEnriched | 12 | 12 | 8,337 | 1,115,269,672 |
| VJets | 16 | 16 | 20,605 | 3,477,960,218 |
| SingleTop | 14 | 12 | 4,197 | 413,878,858 |
| TTbar（其余衰变） | 5 | 2 | 5,416 | 1,553,505,319 |
| TTto4Q | 3 | 1 | 3,371 | 871,394,695 |
| **控制样本合计** | **58** | **51** | **43,319** | **7,857,820,050** |

目录来自 2026-11-30 冻结输入，纳入已确认的六个文件访问路径变更和一个 QCD 文件排除。同过程的原始样本与 extension 共用截面和生成权重分母。MC 优先采用 Pepper 有效截面（fb 转为 pb），两个轻子末态 s-channel 单顶采用上游补充值；每组的 `metadata.xsec_source` 可追溯。另有 2 个信号 dataset、3,228 个文件、39,536,000 个事件。

475 个认证 run 中有 456 个进入可用的普通 NanoAODv15，C–H 在 run 层面齐全。B 的 16 个认证 run 全缺，I 缺 386615、386616、386617。替代 PromptReco 代表文件缺所需 GlobalParT3 分支。Run I 使用两段互不重叠的 processing。待确认的六个 MC 包括三个 W→ℓν+2 jets 的滤波截面、两个全强子 s-channel 单顶和 Z→νν+2 jets，共 11,412 个文件。当前 VJets 含五档 W→qq、五档 Z→qq（HT ≥ 100 GeV），及六组分质量和轻子末态的 DY。正式解释背景扣除前须解决这些过程的覆盖与截面。[run 覆盖](datasets/data_coverage_2024.json) · [待确认 MC](datasets/pending_rates_2024.json)

## 实际验证

通过 PocketCoffea 标准 CLI 完整读取一份 BTagMu Run C 和一份 QCD 300–470 GeV NanoAOD，另外用一份全强子 ttHcc 检查信号入口。共同分母与区域列均为未加权 probe 数。

| 样本 | 输入事件 | 通过事件 | 共同分母 | RF | Rcc | Rbb | invalid | τ₂₁ < 0.30 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BTagMu C | 27,500 | 893 | 898 | 850 | 24 | 24 | 0 | 84 |
| QCD | 4,148 | 511 | 512 | 481 | 12 | 19 | 0 | 62 |
| ttHcc | 4,000 | 106 | 111 | 99 | 10 | 2 | 0 | 31 |

对 10 种直方图，在 data 和 MC 各 flavor 上逐 bin 检查 `sumw`、`sumw2`，包含上下溢，均满足四个区域之和等于 inclusive。data 的 pT 积分和方差均为 898。QCD 全文件的框架 sum(genWeight) 与 Runs.genEventSumw 均为 4,148。ttHcc 分别为 1051.333984 和 1051.333776，相对差约 2×10⁻⁷。这些 MC 产额按各自一个输入文件的总生成权重归一化，仅用于验证运算和分区。各步原始计数、五种 flavor 的加权积分、统计方差、软件版本和产物 SHA-256 见[验证记录](validation/result_2024.json)。

另各取 2,048 个 BTagMu 和 QCD 事件独立逐 jet 检查校准。2,478 个 data AK8 对 Pepper 分级公式的最大 pT 差为 1.14×10⁻¹³ GeV，4,270 个匹配的 MC AK8 最大差为 0。另有 101 个 MC AK8 使用随机展宽。按 chunk 拆分仍逐 jet 一致，raw mass 和校准后 soft-drop 均随正确的 jet 排列。重叠锥、区域阈值边界、空选择与 flavor 重复计数有单独的[回归测试](tests/)。

## 查看与复现

查看第一遍全年结果中 BTagMu Run C 的 cutflow。

```bash
cd /eos/user/h/hanw/Fatjet_Calib/mutag-calib
FIRSTPASS=/eos/user/h/hanw/ttHcc/mutag_data/2024/Dtqq_2024/pocketcoffea/Dtqq_2024_20261204_gpart
ttHcc_calib/run_python.sh -m ttHcc_calib.show_cutflow "$FIRSTPASS/output_all.coffea" dataC_2024
```

用两个完整控制样本文件复跑第一遍，需有读取 CMS 输入的凭据。测试配置只替换输入清单，processor、校准和权重与全年相同。

```bash
cd /eos/user/h/hanw/Fatjet_Calib/mutag-calib
OUT=$(mktemp -d /tmp/ttHcc_dtqq_XXXXXXXX)
ttHcc_calib/run_python.sh -m pocket_coffea run \
  --cfg ttHcc_calib/validation/smoke.py -e iterative -c 5000 -o "$OUT"
ttHcc_calib/run_python.sh -m ttHcc_calib.show_cutflow "$OUT/output_all.coffea" dataC_2024
ttHcc_calib/run_python.sh -m unittest discover -s ttHcc_calib/tests -p 'test_*.py'
```

## 后续 calibration 如何衔接

**第一遍合并。** [第一遍配置](configs/reweighting.py) 保留 `pos` 和三张上游输入 `FatJetGood_pt_eta`、`FatJetGood_pt_eta_tau21`、`FatJetGood_pt_eta_tau21_bintau05`。同一 dataset 的各分片先相加，再用全年生成权重总和做一次 postprocess。直接相加两个各自归一化的子样本会高估产额。

**从直方图求权重。** 在 inclusive 上按候选位置分别计算 `w_QCD = (N_data − N_nonQCD) / N_QCD`。非 QCD 包含 VJets、两类 ttbar 和 SingleTop。将全年合并文件传给 [make_maps.py](make_maps.py)，执行 `ttHcc_calib/run_python.sh -m ttHcc_calib.make_maps -i "$MERGED" -o "$MAPDIR"`。2024 主批次的结果在 `qcd_reweighting_v1/`。用[闭合图](#qcd-重加权闭合与堆叠图的标准流程)和[分箱验证](#第二遍生产前的-qcd-map-验证)检查负权重、越界和分区影响。推导 map 的数据也用于闭合，闭合本身无法验证 flavor 组成。

**第二遍应用权重。** [模板配置](configs/templates.py) 和 [processor](processors/templates.py) 沿用同一选择。nominal 用标准三维相邻合并版 map，每个 QCD probe 在原 MC 权重上乘一次其位置、pT、η、τ₂₁ 对应的因子。data 权重为 1，非 QCD MC 沿用基础权重。合并后的模板已经包含这一步，制卡时直接读取。

**JES/JER 分支。** 对每个变化重做第一遍 MC 选择 → 配合同一份数据重算该变化的 map → 第二遍 MC 用同名变化和 map 重建模板。保留独立的 nominal，只从补充文件读取变化。不要把两批 MC 的中心产额相加。具体路径见[第二遍指南](SECOND_PASS.md)。

### 用同一批 probe 计算其他 GParT 判别量

批次 `Dtqq_2024_20261204_gpart` 在固定的前两个候选完成 μ 匹配和 X2p 质量窗后写出
`probes/jNNNN.parquet`，每个 inclusive probe 一行。行中有 2024 NanoAODv15 的
23 个 `globalParT3_*` 原始输出、`D0`、`Dtqq`、`BBvsCC`、运动学和 MC 强子信息。
三个判别量的分数先于工作点选择。用 `source_lfn, source_entry, jet_index` 可以定位
原始 NanoAOD 的同一条 jet，`pos` 是它在合格候选中的原位置 0 或 1。
[字段和类型](processors/probe_table.py)。

用统一入口重画重加权前的 inclusive 图。加 `--pt-only` 可只画三种分组的 pT。第一次会从原始 probe 权重恢复 250–1000 GeV 的 75 个 bins，缓存为 `output_pt_before.coffea`，≥1000 GeV 留在 overflow。

```bash
cd /eos/user/h/hanw/Fatjet_Calib/mutag-calib
CTL=/afs/cern.ch/user/h/hanw/.mutag-condor/Dtqq_2024_20261204_gpart
ttHcc_calib/run_python.sh -m ttHcc_calib.plot parent "$CTL/manifest.json"
```

旧批次与主样本的逐 dataset 差异见主样本目录的 `comparison_to_Dtqq_2024_20261202_v1.json`。
旧全年合并文件位于同级的 `archive/Dtqq_2024_20261202_v1/`；该目录的 `parts_distinct/` 保留 104 个有差异的旧分片，`partition_comparison.json` 列出全部 300 个分片的比对结果。

例如，可按列、按批次重算另一个判别量。此例只读一个 QCD 归一化组。

```python
from pathlib import Path
import numpy as np
import pyarrow.dataset as ds
from coffea.util import load

base = Path("/eos/user/h/hanw/ttHcc/mutag_data/2024/Dtqq_2024/pocketcoffea/Dtqq_2024_20261204_gpart")
dataset = "qcd300_2024"
sumw = load(str(base / "output_all.coffea"))["sum_genweights"][dataset]
probes = ds.dataset(str(base / "probes"), format="parquet")
cols = ["globalParT3_Xcc", "globalParT3_QCD", "weight_before_sumgen"]
for batch in probes.to_batches(columns=cols, filter=ds.field("dataset") == dataset):
    xcc, qcd, weight = (col.to_numpy() for col in batch.columns)
    total = xcc + qcd
    score = np.divide(xcc, total, out=np.full_like(xcc, -1), where=total > 0)
    nominal_weight = weight / sumw
    # Fill a histogram or select a working point here.
```

数据行的 `weight_before_sumgen` 为 1。MC 已含 genWeight、截面、亮度、触发 prescale 和 pileup，
只需除以同一 `dataset` 的全年 `sum_genweights`。改变工作点可以直接读表；改变 μ-tag 或质量窗后要重新选 probe。

## 全年 D_tqq 生产记录

主批次 `Dtqq_2024_20261204_gpart` 已完成。冻结提交材料保存在
`/afs/cern.ch/user/h/hanw/.mutag-condor/Dtqq_2024_20261204_gpart`。

300 个独立作业共处理 43,319 个文件。BTagMu、QCD、VJets、TTbar、TTto4Q、SingleTop 分别占 18、45、130、55、31、21 个。单作业申请 1 CPU、3,000 MB 内存、6,500 MB scratch 和 `tomorrow`（24 h）。worker 每次拷贝一个完整文件到 scratch，核对冻结的 Adler-32，处理后释放本地副本。固定访问地址读取失败时尝试 CERN 和 FNAL redirector。每个分片保留归一化前的直方图和 cutflow，成功产物经校验和与 POSC 写到 EOS 的 `parts/`。输入缺失或事件数不符会使分片失败。[文件切分](batch/split.py) · [worker](batch/worker.sh) · [文件处理](batch/process.py)

该批次已合并。查看结果直接读取 `output_all.coffea`。对新批次，先核对全部分片和队列状态，再运行相应控制目录的 `bash merge.sh`。分片以 raw 形式相加，每个 dataset 只在合并后归一化一次。已存在的合并文件会保留。

本批次的 [prepare.py](batch/prepare.py) 用共享环境重建冻结运行包。逐文件事件数、字节数与 Adler-32 来自 2026-11-30 冻结生产的 `inputs/files.json.gz`（SHA-256 `3cf67b91373595b0fc66d3917eee9e6ba8cc2a92eb32733b96cb5fecef87a8ad`），按当前 43,319 个 LFN 截取后保存在 [逐文件清单](datasets/control_file_metadata_2024.json.gz)。Condor dry-run 已展开 300 条作业。提交前在 lxplus 用同一冻结 worker 从 XRootD 实读一份 QCD，验证了文件校验和及上传。新入口还用一份 data 和一份 QCD 实测分片合并，60 张 dataset/flavor 直方图与单次运行的产额和方差逐 bin 一致。

旧 D0 批次继续使用自己的提交、状态和合并入口，在仍需操作该批次时应保留原目录。

## QCD 重加权闭合与堆叠图的标准流程

用全年合并直方图中的 BTagMu 和非 QCD 模拟，配合原批次的 QCD probe 表，可以直接比较 2D、3D 和细 τ21 分箱 3D 三种权重。每种权重独立应用于同一个 probe 的原始候选位置和运动学。运行以下命令，一次读取 45 个 QCD 分片，生成 15 张重加权前后对比图，以及每张 map 的按过程、三种 flavor 和五种 flavor 堆叠图。

```bash
cd /eos/user/h/hanw/Fatjet_Calib/mutag-calib
OUT=/eos/user/h/hanw/ttHcc/mutag_data/2024/Dtqq_2024/pocketcoffea/Dtqq_2024_20261204_gpart
CTL=/afs/cern.ch/user/h/hanw/.mutag-condor/Dtqq_2024_20261204_gpart
ttHcc_calib/run_python.sh -m ttHcc_calib.plot reweighting "$CTL/manifest.json" "$OUT/qcd_reweighting_v1"
```

一维 FatJet pt 图与上游 Run-3 配置一致，范围 250–1000 GeV，bin 宽 10 GeV。本分析选择 pt > 300 GeV。pt ≥ 1000 GeV 的 probes 保存在 overflow，绘图和 CSV 的可见产额仅使用常规 bins。二维、三维权重继续使用地图本身的可变 pt 分箱，最后一格为 900–2500 GeV。旧批次的一维分箱较粗，绘图入口会从保存的 probe 表重新填充。

`closure_inclusive/pt.png` 比较重加权前与三张 map，`closure_map_inputs/pt.png` 单独比较重加权前与 2D。GParT 批次原来按 map 分箱画的对照图保存在 `closure_map_inputs/pt_map_bins.png`。三种堆叠方式的重加权前 pt 图在 `stacks/before/plots/`。

输出位于 `$OUT/qcd_reweighting_v1/closure_inclusive/`。每个变量在应用地图前会与原 QCD 直方图逐 bin 核对 Σw 和 Σw²，包含上下溢。`comparison.csv` 给出普通可见 bins 的产额及 Σ|data−MC|/Σdata；该量用于描述偏差，不作显著性解释。地图输入变量在同样本上的闭合可以检查实现。检查对其他观测量的影响时，先看 X2p、校准后的 soft-drop mass、D0 和 Dtqq。图中使用 nominal 权重；数据点的误差棒是数据统计误差。

每种 map 各自使用 nominal 权重，从同一份输入独立计算，仅改变 QCD。输出位于
`$OUT/qcd_reweighting_v1/stacks/<map>/`，其中 `<map>` 为 `pt_eta`、`pt_eta_tau21` 或
`pt_eta_tau21_bintau05`。每个目录包含归一化后的 `output_inclusive.coffea`，保留各 dataset、五种互斥 truth flavor 的产额和方差。三个视图沿用 PocketCoffea 原绘图样式和 Data/MC 比值。

| 每张 map 下的目录 | MC 分组 |
|---|---|
| `plots/inclusive/` | QCD、VJets、SingleTop、全强子 ttbar、含轻子 ttbar |
| `plots/by_flavor/inclusive/` | light、c+cc、b+bb |
| `plots/by_five_flavor/inclusive/` | light、c、cc、b、bb |

原有 15 个变量。有内嵌或已合并的 μ pTrel 时，运行 `reweighting` 会将它作为第 16 个变量。历史 `stacks/*/output_inclusive.coffea` 只会重画文件内已有的变量。为旧批次补上这一项需要先执行上面的 `reweighting`，直接读取已保存的表。

```bash
ttHcc_calib/run_python.sh -m ttHcc_calib.plot stacks \
  "$OUT/qcd_reweighting_v1/stacks/pt_eta_tau21/output_inclusive.coffea"
```

## 第二遍生产前的 QCD map 验证

在上一节设置好 `CTL` 和 `OUT` 后运行

```bash
ttHcc_calib/run_python.sh -m ttHcc_calib.plot validate \
  "$CTL/manifest.json" "$OUT/qcd_reweighting_v1"
```

[验证入口](validate_reweighting.py) 先用原始多维直方图核对各 map 的扣除、误差和负 bin，再按 manifest 单次读取全年 Parquet。工作点取自该批次的 `analysis.tar.gz`。只有 QCD probes 乘 map，读入原来固定的 `pos`，截面和 signed genWeight 沿用第一次生产。扫描结束会将每个 dataset 的分区数与生产 cutflow 对照，并与原 inclusive `comparison.csv` 核对。输出在 `$OUT/qcd_reweighting_v1/validation/`。

| 要检查的量 | 产物 |
|---|---|
| 三张 map 在 inclusive 与 τ₂₁ < 0.30 的闭合，以及实际 cc pass/fail 效率 | `binning_comparison/agreement.csv`、`wp_yields.csv` 和 `wp_map_differences.csv` |
| 各原始负 bin 的过程分解、局部合并和 QCD probes 的实际贡献 | `negative_weights/negative_cells.csv`、`merged_groups.csv` 和 `probe_impact.csv`。候选 correctionlib JSON 单独命名 |
| 越界及 900–2500 GeV 内部形状 | `overflow/probes.csv` 和 `high_pt.csv` |
| 实际工作点、pT 分段、质量及子结构下的 tagger 形状 | `tagger_study/`，三种分数在共同有效分母下的对照见 `reference_comparison/` |
| 全年覆盖、输入哈希及本批次的物理解读 | `scan.json` 和 `report.md` |

## BBvsCC 和 GloParT3 Xbb 的专项图

使用上一节的 `CTL` 和 `OUT`，直接读取原 300 份 Parquet，并从同一批次
`analysis.tar.gz` 中读取 WP。以下命令生成重加权前以及三种 QCD map 下的三类 truth flavor 图。

```bash
ttHcc_calib/run_python.sh -m ttHcc_calib.plot tagger \
  "$CTL/manifest.json" "$OUT/qcd_reweighting_v1"
```

结果在 `$OUT/qcd_reweighting_v1/tagger_diagnostics/`。每种权重各有四张专项图。标准 3D 的 `pt_eta_tau21/` 还保存以下分区图。

- 在 `tau21 < 0.30` 中，按有效 `Dtqq >= 0.7874` 和 `Dtqq < 0.7874` 分别画 BBvsCC。通过图以 0.80 标出 cc/bb 边界，更大的一侧属于 bb。
- 标准 3D 目录下的 `<变量>_Dtqq_{pass,fail}_tau030.png` 使用同一通过和未通过分母。除 BBvsCC 外的 14 个标准变量包括 X2p 回归质量、AK8 质量、校准前后的 soft-drop 质量、pt、η、φ、τ21、D0、Dtqq 和四个 GParT 分量（Xbb、Xcc、QCD、TopbWqq）。pt 使用上游 10 GeV 绘图分箱，其余变量的分箱来自父批次的合并直方图。
- GloParT3 Xbb 对 QCD+TopbW+W 的分数同时提供共同分母和 `tau21 < 0.30` 两张图，均包含所有 Dtqq 区域。TopbW 包含上游定义的五个 top 分量，W 为 Xqq+Xcs。图上的 0.369、0.90、0.99 是报告的 hadronic 参考线。
- 每张图显示 BTagMu 数据和 light、b+bb、c+cc 的 MC 堆叠，以及 Data/MC 比值。误差带为固定 nominal map 下的 MC 统计误差。有定义的分数 1 计入最后一格。未定义分数的 probes 独立计数。
- `counts.json` 保存未加权的逐 dataset 计数；`histograms.coffea` 保存绘图的加权产额和方差。

## 复用 2024 GParT probes 和补充 μ 的相对横动量

`Dtqq_2024_20261204_gpart` 的 `output_all.coffea` 保存了按候选位置分开的
重加权输入直方图。`probes/j*.parquet` 保存 μ-tag 和 X2p 质量窗后的共同分母，
包括 GParT 分量、D0、Dtqq、BBvsCC、τ21、原始文件/事件/jet 索引、MC flavor 和权重。
在这个分母内改变工作点、重新划分 flavor 或对已有变量做更紧的选择，可以直接读表。
放宽 Jet ID 或质量窗需要恢复先前丢弃的 jets。旧表也没有逐 μ 动量或逐 SV 修正质量。

从上游 `b3875cb` 起，完整 processor 同时保存 `ptrel_leadmuon` 和对应的
80-bin、0–40 GeV 直方图。对已完成的批次，[补算入口](batch/ptrel.py) 按原分片与
probe 键补读 NanoAOD，选取官方匹配的首个非孤立 μ，按包含 μ 的 AK8 轴计算
相对横动量。锥重叠时，匹配考虑所有合格 AK8，包括位于 X2p 质量窗外的竞争者。
新增列独立保存于 `ptrel/parts/j*.parquet`，可按
`(source_lfn, source_entry, jet_index)` 与旧表关联。
[合并程序](batch/ptrel_hist.py) 核对逐行键，并将 inclusive 总权重与方差
（含上下溢）逐 dataset、逐 flavor 对照原直方图。合并只输出新增变量。

历史补充批次 `Dtqq_2024_20261207_ptrel` 已有 `ptrel/output_ptrel.coffea`。新版 `plot parent` 自动读取这份合并直方图。`plot reweighting` 使用相同的 `aligned_batches` 逐组核对三列键，再对 QCD 逐行应用 map。新生产优先使用内嵌列。旧批次没有补充文件时仍可画原来的 15 项。第二遍直接使用官方计算的 μ pTrel，随本遍的直方图和区域一起画。

## 第二遍 PocketCoffea · Rcc、Rbb、RF 模板

[第二遍详解与命令](SECOND_PASS.md) 包含对象选择、SV 变量、QCD 因子、样本与变化、合并、绘图及统计表核对。第二遍 nominal 合并后就能画重加权的 μ pTrel 和三区域图。第一遍 JES/JER 的 map 和闭合图已生成。第二遍 MC 变化使用独立冻结包，合并后通过 `--shapes` 比较 JES/JER 对区域和 SV 模板的影响。

## 为什么还需要拟合

第二遍把每个分数有效的 probe 放入一个重建区域。`Rcc` 表示通过 cc 工作点，`cc` 是由 MC 强子信息定义的双 c 类，`H→cc` 则指信号衰变。三者不能互换。数据中看得到区域和 SV 质量，看不到 truth。SV 中含有重味强子衰变的信息，轻味、单重味和双重味 jet 的分布不同，因而可以用各自的 MC 模板来估计数据中的混合比例。

### 用第二遍 nominal 做一次计数核对

以下是 `Dtqq_2024_templates_20261211_v1` 的实际结果。取 τ₂₁ < 0.30、合并两个位置和所有 pT，按 **probe** 计数。MC 已含 QCD map。可见列只计入对数 SV 质量在 [−2.4, 6) 内的 probes。

| 区域 | 数据全部 | 数据可见 | 数据无 SV | 数据有限下溢 / 上溢 | MC 全部 Σw |
|---|---:|---:|---:|---:|---:|
| Rcc | 115,949 | 88,760 | 27,184 | 0 / 5 | 111,211.86 |
| Rbb | 120,517 | 118,518 | 1,995 | 0 / 4 | 130,492.31 |
| RF | 926,931 | 702,199 | 224,689 | 3 / 40 | 921,692.29 |

- **看区域占比时**，数据中 `115,949 / 1,163,397 = 9.97%` 的有效 probes 进入 Rcc，混合 MC 中为 9.56%。两者之比约 1.043，受各 flavor 丰度和标记效率共同影响。
- **计算 MC 纯度时**，Rcc 中 truth 为双 c 的加权产额是 75,532.46，除以该区总 MC 产额 111,211.86，得到 `P(cc | Rcc) = 67.92%`。
- **计算 MC 效率时**，同一个分子除以三个区域中全部双 c 的 297,131.33，得到 `P(Rcc | cc) = 25.42%`。要计算双 c 的 Rcc SF，还缺数据中对应的条件概率，须从联合拟合获得。

可直接读两份 CSV 复查。第一张只选 `all / both / integrated`，避免把明细和小计加两次。第二张已对位置和 pT 积分。表中的数据没有非法 SV 项。

```bash
NOUT=/eos/user/h/hanw/ttHcc/mutag_data/2024/Dtqq_2024/templates/Dtqq_2024_templates_20261211_v1
PLOTS="$NOUT/plots_local"
awk -F, 'NR==1 || ($2=="all" && $4=="tau030" && $5=="nominal" &&
  $6=="both" && $7=="integrated" && $8~/^(Rcc|Rbb|RF)$/ &&
  ($1=="DATA_BTagMu" || ($1=="total_MC" && $3~/^(all|cc)$/)))' "$PLOTS/region_efficiencies.csv"
awk -F, 'NR==1 || ($1=="DATA_BTagMu" && $3=="tau030" && $4=="nominal" &&
  $5~/^(Rcc|Rbb|RF)$/)' "$PLOTS/sv_status.csv"
```

## 制作拟合输入

### 第 3 步先用 nominal 决定哪些量能测

建议先选一个统计充足的 pT 区间，固定 τ₂₁ < 0.30，在同一套选择下比较 Rcc、Rbb、RF。先看 `plots_local/template_statistics.md`、`probe_moments.csv`、`sv_status.csv`，再读 `output_all.coffea` 中的模板。图上 Data/MC 的 0.5–1.5 范围只影响显示。制卡要读原始加权内容和方差。

1. **固定效率分母。** 每个 pT 和位置选择下，`Rcc + Rbb + RF` 等于有效分母，加上 tagger `invalid` 回到 inclusive。cc fail 是 Rbb + RF，bb fail 是 Rcc + RF。只将三个互斥区域输入似然。两套 pass/fail 有重叠，重复加入会把同一批数据算两次。
2. **投影拟合变量。** 从 `FatJetGood_logsumcorrSVmass_tau21` 的各区域按[实际轴边界](configs/templates_2024.json)选出 τ₂₁ < 0.30，再沿 τ₂₁ 求和得到一维形状。与已存的 `Rcc_tau030` 等类别交叉检查。拟合量是匹配 SV 的修正四动量相加后所得不变质量的自然对数 `ln(mSV/GeV)`，原始 42 个 bin。`all_tau` 检查要包含 τ₂₁ 上溢，特别是 τ₁ ≤ 0 的 probes。不要同时拟合 `all_tau` 和它的子集 `tau030`。
3. **决定怎样处理无 SV 的 jet。** 对数据、每个 flavor 和每个变化，核对可见、无 SV、有限下溢、有限上溢、非法 SV 的和与分区总量。分别用 `FatJetGood_probe_count` 核对原始数，用 `FatJetGood_probe_stats` 核对 Σw、Σw²。tagger 无效和 SV 无效要分开记。Rcc 数据中有 23.4% 无 SV，Rbb 只有 1.7%。只取图中的可见区间，会把效率改为有可见 SV 条件下的效率。
4. **决定分箱和 flavor 分组。** 从原始 pT 分箱 [300,350)、[350,425)、[425,∞) GeV 和 `pos=0,1` 起步，入选仍要求 pT > 300 GeV。逐格看 Σw、Σw²、`N_eff = (Σw)² / Σw²`、负权重和零支持。低统计时试合并相邻 SV bin，同一个通道里的 data、各 MC 和上下变化共用边界，保存合并前后积分与方差。不能静默将负 bin 置零。若合并位置或 pT，只使用合并结果或互斥子区中的一套。
5. **检查能否分出双 c。** 对照 `l, c, cc, b, bb` 五类与上游常用的 `l, c+cc, b+bb` 三组。用模板相似度、模拟拟合误差和参数相关性判断。若只能约束 `c+cc`，结果就标成合并组。要单报双 c 效率，须证明能把单 c 分开，或独立验证用于区分两者的约束。

**先明确无 SV 的统计处理，再导出卡。** 一种方案是为无 SV 增设独立计数 bin，并明确其他非可见状态的归属。另一种是只拟合可见形状，同时记录每个 flavor 和区域的可见比例 `a(f,r)`，用 `N_visible(f,r) = N_full(f,r) × a(f,r)` 联系完整分母，评估接受度及其不确定度。若接受度无法约束，只能报告可见子集的效率。当前方案尚未冻结。

### 构造 ROOT 模板和 datacard

每个通道对应一组互斥的区域、pT 和位置选择。ROOT 中放观测 `data_obs`、每个拟合成分的中心模板以及具有相同边界的 `Up/Down` 模板。保留 dataset、物理过程和 truth flavor 的对应表，先按过程构造变化，再组合到拟合成分。datacard 指明通道、成分、预期产额及共用的 nuisance 参数，物理模型定义各区产额的联系。导出后逐项回读，对照 Coffea 的产额和方差。[Combine 形状卡](https://cms-analysis.github.io/HiggsAnalysis-CombinedLimit/latest/part2/settinguptheanalysis/) · [物理模型](https://cms-analysis.github.io/HiggsAnalysis-CombinedLimit/latest/part2/physicsmodels/)

上游 [create_datacards.py](../mutag_calib/scripts/create_datacards.py) 的 τ₂₁ 投影、相邻分箱合并和形状导出可作参考。[单 WP 模型](../mutag_calib/utils/stat/datacard_mutag.py) 围绕 b 的 pass/fail 建模，[多 WP 脚本](../mutag_calib/scripts/create_datacards_simultaneousWP.py) 则把嵌套工作点拆成互斥分数段。ttHcc 的 Rcc 与 Rbb 是并列区域，需要在 `ttHcc_calib/` 内适配轴名、过程分组和三区域概率模型。直接套用上游 HHbbbb 的制卡命令会改变测量含义。

## 三分区联合拟合

### 第 4 步把总量和区域概率分开

沿用[三分区设计](joint_fit_design.md)。在一个固定的运动学分组中，对每个 flavor 或合并组 `f`，用 `ν(f)` 表示有效分母中的总产额，用 `p(f,r)` 表示进入区域 `r` 的概率。令 `h(f,r,i)` 为该成分在区域内第 `i` 个 SV bin 的比例。若所有 SV 状态都进入模型，各区内的 `h` 之和为 1。

```text
p(f,Rcc) + p(f,Rbb) + p(f,RF) = 1
N(f,r) = ν(f) × p(f,r)
λ(r,i) = Σ_f N(f,r) × h(f,r,i)
```

拟合将每个 bin 的预测 `λ` 与数据比较。总量变化允许某个 flavor 整体增加或减少，概率变化描述同一 flavor 在三区域间的迁移。描述每组的概率只需两个独立的迁移参数，例如用 `softmax(a_cc, a_bb, 0)` 得到三个非负概率。只拟合可见 bin 时，使用上节的 `N_visible` 和可见区内归一化的形状。不要在 ROOT 积分和模型中重复乘区域效率。

用完全相同的选择和分母计算 `p_MC(f,r) = Σw_MC(f,r) / Σw_MC(f,有效)`。拟合给出数据中的 `p_fit(f,r)` 后，才能在有 MC 支持的 bin 内计算

```text
SF(f,r)       = p_fit(f,r) / p_MC(f,r)
SF_ccpass(f)  = SF(f,Rcc)
SF_ccfail(f)  = [1 − p_fit(f,Rcc)] / [1 − p_MC(f,Rcc)]
Σ_r p_MC(f,r) × SF(f,r) = 1
```

最后一行检验纯迁移是否守恒。若分析区分 Rbb 与 RF，要保留各自的 SF 和相关性。合并 fail 权重只适用于合并后的 fail 预测。`ν(f)` 的拟合修正也要与效率 SF 分开报告。

### 拟合前要明确的系统学

| 来源 | 现在有什么 | 制卡与验证要做什么 |
|---|---|---|
| AK8 JES/JER | 独立第二遍 MC 的四个变化，使用各自的 map | 全部合并并核对覆盖后，在所有受影响的区域和成分中关联同一来源，保留形状和区域迁移 |
| pileup、ISR/FSR | pileup 权重变化。当前 ISR/FSR 只覆盖 `ttto4q_2024` 和 `dyto2mu_2jets_bin_mll_50_2024` | 按 `variation_stored` 核实范围。未启用的 dataset 沿用 nominal，应有却缺失的变化要查清 |
| QCD map | 原始、相邻合并、细分方案及统计上下移 | 替代方案分别重拟合。共享合并组同步变化，`map_group = -1` 的 QCD 格按自己的 `map_cell` 区分。整张图一起 `qcd_statUp/Down` 只用于诊断 |
| 有限统计 | Σw²、nominal probe 事件键与 map 归属 | 评估[模板 MC 统计](https://cms-analysis.github.io/HiggsAnalysis-CombinedLimit/latest/part2/bin-wise-stats/)。同一事件的两个 probes 一起重抽样，重算 map 并重拟合，检验同源数据及 MC 的相关性，避免重复计入同一统计误差 |
| τ₂₁ 依赖 | 精确的 0.15、0.30 边界和全范围 | 以 < 0.30 为起点，用 < 0.15 和全范围做替代拟合，或将归一到中心产额的形状变化放进似然。两种方法择一 |
| SV 形状残差 | 上游另做拟合变量的 Data/MC 重加权 | 在相同选择下从三区域之和得到一套公共 SV 形状修正，再分区重拟合比较 SF。逐区单独调到数据会消掉要测的差异。它与第一遍的 QCD 运动学 map 用途不同 |
| 其他来源 | [输入覆盖](#2024-输入)及[第二遍的变化范围](SECOND_PASS.md) | 单独核实有效曝光、背景成分和截面。替代 QCD 生成器、JMS/JMR、X2p 响应与信号模型需要额外评估，JES/JER 文件不包含这些来源 |

### 从模拟闭合到数据拟合

1. **先跑最小模型。** 用一个 pT 区间、三区域的中心 MC 期望构造 Asimov 数据。检查输入的各 flavor 产额和区域概率能否回收，中心闭合时 SF 应为 1。再注入已知的双 c 迁移，验证结果能随之改变。固定轻味、约束 charm 或合并 flavor 都要给出依据。
2. **验证误差。** 用伪实验检查偏差、pull 宽度和区间覆盖。比较三组与五类方案，检查单 c 与双 c、单 b 与双 b 的相关性和似然扫描。若参数不可辨认，回到第 3 步调整分组或分箱。[Combine Asimov 与伪实验](https://cms-analysis.github.io/HiggsAnalysis-CombinedLimit/latest/part3/runningthetool/)
3. **再拟合真实数据。** 冻结通道、分组、输入和系统学后，检查收敛、协方差、参数边界、nuisance pulls、拟合前后三区域的产额与形状及拟合优度。保存 workspace、拟合结果、分 pT 的效率和 SF、完整协方差以及替代拟合的差异。[FitDiagnostics](https://cms-analysis.github.io/HiggsAnalysis-CombinedLimit/latest/part3/nonstandard/)

## 从控制样本到信号

μ-tag 控制样本偏向含半轻子衰变的 jet，即使 truth 都标为 `cc`，QCD 中的双 c 和来自同一个 Higgs 的双 c 也可能有不同的 SV 形状和标记效率。需要分别回答两个问题。

- **用 QCD 模板代替信号形状会带来多大偏差？** [signal_response.py](configs/signal_response.py) 可以起步看 ttHcc/ttHbb 响应。该入口略过 BTagMu HLT，仍有 μ-tag，尚无 Higgs 子粒子匹配。需建立与衰变子粒子匹配的信号样本，在可比的 pT、质量、τ₂₁ 和区域中比较归一化 SV 形状。替换或变化代理模板后重拟合，量化 SF 偏移。可参考[上游信号代理研究](../mutag_calib/scripts/compute_signal_proxy_reweighting.py) 的方法，分别验证 H→cc 和 H→bb。
- **控制样本中的效率修正能否用于 0L/1L？** 在信号 MC 上逐步比较带与不带 μ-tag、τ₂₁ 要求及实际分析选择时的区域概率和组成，检查随 pT、拓扑和质量的变化。MC 比较只能检验迁移假设。若还缺数据约束或存在明显差异，需给出额外不确定度或限制适用范围，不能直接把控制样本的双 c SF 标为 H→cc SF。

## 发布校准结果

**第 5 步** 在拟合和信号迁移验证通过后，参考上游 [make_SFs_plots.py](../mutag_calib/scripts/make_SFs_plots.py) 的汇总与 correctionlib 导出方式，交付版本化 JSON、SF 随 pT 的图表和完整协方差。记录年份、tagger 公式和 WP、flavor 定义、区域、选择、有效分箱、越界约定、相关变化和输入版本。用独立读回测试逐格比较中心值及变化，检查边界、区域概率与产额守恒。第一遍 `qcd_reweighting_v1/` 的 JSON 只用于控制样本中的 QCD MC。

## 在 Pepper 中验证

**第 6 步** 在独立验证配置下，按已批准的适用范围给每个目标 MC jet 使用对应区域的修正，data 保持原样。同一 jet 只使用一套互斥区域权重，不重复乘 cc 和 bb 两套 pass/fail。用目标样本自己的 MC 效率核对纯迁移的概率和总量，比较 0L、1L 各区的事件产额、X2p 质量和最终判别量，检查多 jet 事件及相关变化。确认与已有标记校准无重复后再接入正式流程。

## 下一步需要重读 NanoAOD 吗

| 任务 | 最小输入 |
|---|---|
| 现在先做单个 pT 区间的 nominal 模板核对、试分箱和 Asimov 模型 | 已合并的第二遍 nominal、统计表及现有 [联合拟合设计](joint_fit_design.md)。需要开发模型，无需重跑前两遍 |
| 加入已生产的 JES/JER 变化 | 等第二遍 MC 补充通过完整性检查并合并，再与 nominal 配对。无需重跑 nominal |
| 研究保存轴上的其他 τ₂₁ 切点、pT 合并或 flavor 分组 | 直接投影已有直方图，检查所需边界和 SV 状态是否保留。nominal 可用关联表补查 |
| 放宽 μ-tag 或 X2p 质量窗、加入未保存的对象变化、研究无 μ-tag 的信号效率 | 被筛掉的 jet 无法从模板恢复。需针对缺少的样本或变化重新处理相应输入 |
