# ttHcc μ-tag calibration · 2024 D_tqq

第一遍 PocketCoffea 从 BTagMu 数据和控制区 MC 建立 μ-tagged AK8 probe 的共同分母，输出按候选位置、运动学、flavor 和 D_tqq 区域分类的直方图。这样可以从数据中扣除非 QCD 背景，估计 QCD MC 的运动学权重，也能在同一批 probe 上统计 cc pass/fail。最终提取 flavor 标定还需要模板与拟合。

项目位于仓库根目录的 `ttHcc_calib/`，与上游 Python 包 `mutag_calib/` 同级。在 lxplus 上从 `/eos/user/h/hanw/Fatjet_Calib/mutag-calib` 执行文中的命令。2026-12-02 的生产配置随批次冻结。下文的绘图和配置入口对应当前工作树，已与本地上游版本 `b3875cb` 核对。

## 从哪里读代码

| 要查的问题 | 入口 |
|---|---|
| 一次处理包括哪些 skim、calibrator、权重、类别和直方图？ | [configs/reweighting.py](configs/reweighting.py) 的 `make_config` 和 `histograms`。这是可交给 PocketCoffea 原生 runner 的 Configurator。 |
| 某个事件或 AK8 在哪一步被淘汰？ | [processors/base.py](processors/base.py) 的 `MuTagProbeProcessor`，沿 skim、校准后运动学、μ 匹配、质量窗记录事件数和 AK8 数。 |
| D_tqq 如何计算？如何改 WP？ | [processors/reweighting.py](processors/reweighting.py) 的 `DtqqReweightProcessor` 在共同分母上计算分数和区域。阈值在 [configs/2024.json](configs/2024.json)。 |
| HLT、Golden JSON、事件质量、PU、亮度、cut 和重加权分箱在哪？ | [configs/2024.json](configs/2024.json) 记录 2024 选择、重加权分箱和引用的官方配置。Golden JSON 路径由 PocketCoffea 环境解析。 |
| JEC/JER 对应哪个版本？ | [configs/jme_2024.json](configs/jme_2024.json) 固定 payload 和版本。[calibration.py](calibration.py) 对接 Pepper 中心 AK8 运动学和上游 soft-drop 排序接口。 |
| 有哪些 data/MC？ | [datasets/2024.json](datasets/2024.json) 含分组、DAS 名称、PFN、文件规模和 MC 有效截面。[覆盖记录](datasets/data_coverage_2024.json) 和 [待确认截面](datasets/pending_rates_2024.json) 单独保存。 |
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

| 分析内容 | 使用的实现 | ttHcc 的选择 |
|---|---|---|
| Inclusive 堆叠 | 官方 workflow 使用的 PocketCoffea `PlotManager`；μ-tag 的 `classify_samples` 和官方配色 | 过程分组含额外 ttbar 通道，另提供五种互斥 truth flavor |
| 分区图 | [plot.py](plot.py) 给 tagger 诊断和验证图绘制带符号的 MC 堆叠、统计误差和 Data/MC 比值 | 分区使用冻结的工作点 |
| GloParT Xbb 分数 | Parquet 的[计算函数](processors/reweighting.py) 按[官方 processor](../mutag_calib/workflows/fatjet_base.py) 的分量顺序计算 | inclusive 和 τ21 子集使用同一函数 |
| 直方图分箱 | [2024 配置](configs/2024.json) 固定三张 map 的轴，[ttHcc 配置](configs/reweighting.py) 定义一维 pT 和 leading μ pTrel。测试逐轴核对[官方 Run-3 定义](../mutag_calib/configs/pt_reweighting/ptreweighting_run3.py) | 一维 pT 图显示 250–1000 GeV，map 的 pT 末格覆盖 900–2500 GeV |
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

查看已保存的直方图文件中的 cutflow。

```bash
cd /eos/user/h/hanw/Fatjet_Calib/mutag-calib
VAL=/eos/user/h/hanw/ttHcc/mutag_data/2024/Dtqq_2024/pocketcoffea/validation_20261202_v1
ttHcc_calib/run_python.sh -m ttHcc_calib.show_cutflow "$VAL/control.coffea"
ttHcc_calib/run_python.sh -m ttHcc_calib.show_cutflow "$VAL/signal_ttHcc.coffea" tthcc_2024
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

### 用同一批 probe 计算其他 GParT 判别量

批次 `Dtqq_2024_20261204_gpart` 在固定的前两个候选完成 μ 匹配和 X2p 质量窗后写出
`probes/jNNNN.parquet`，每个 inclusive probe 一行。行中有 2024 NanoAODv15 的
23 个 `globalParT3_*` 原始输出、`D0`、`Dtqq`、`BBvsCC`、运动学和 MC 强子信息。
三个判别量的分数先于工作点选择。用 `source_lfn, source_entry, jet_index` 可以定位
原始 NanoAOD 的同一条 jet，`pos` 是它在合格候选中的原位置 0 或 1。
[字段和类型](processors/probe_table.py)。

全年主样本为 `Dtqq_2024_20261204_gpart`。在
`/afs/cern.ch/user/h/hanw/.mutag-condor/Dtqq_2024_20261204_gpart` 运行
`bash merge_and_plot_missing.sh` 可用本批次的 `output_all.coffea` 和三份 `plot_parameters*.yaml`
重画 15 个 inclusive 变量。按过程、三种 flavor、五种 flavor 的图分别保存在本批次的
`plots/inclusive/`、`plots/by_flavor/inclusive/` 和 `plots/by_five_flavor/inclusive/`。小规模 Parquet 示例及其 MC 归一化分母在 `pilot/`。
单独重画父目录中重加权前的三张 pt 图可以运行以下命令。它从本批次的原始 probe 权重填充 250–1000 GeV 的 75 个 bins，缓存为 `output_pt_before.coffea`。pt ≥ 1000 GeV 进入 overflow。

```bash
ttHcc_calib/run_python.sh -m ttHcc_calib.plot parent --pt-only \
  /afs/cern.ch/user/h/hanw/.mutag-condor/Dtqq_2024_20261204_gpart/manifest.json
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

1. **全年第一遍。** 标准入口使用 [reweighting.py](configs/reweighting.py)。输出为 PocketCoffea accumulator，包含加权直方图、flavor、区域和原始 cutflow。保留 `pos` 的三张上游输入为 `FatJetGood_pt_eta`、`FatJetGood_pt_eta_tau21`、`FatJetGood_pt_eta_tau21_bintau05`。独立处理的分块先合并，再对每个 dataset 整体 postprocess 一次。两个已各自归一化的同 dataset 子结果直接相加会高估产额。
2. **推导并检查运动学权重。** 全年输入、生成权重、覆盖和有效亮度确认后，在 inclusive 上按 (data − 非 QCD MC)/QCD MC 计算。将全年已 postprocess 的文件传给 `ttHcc_calib/run_python.sh -m ttHcc_calib.make_maps -i "$MERGED" -o "$MAPDIR"`。非 QCD 包含 VJets、两类 ttbar 和 SingleTop。2024 实际地图位于主批次的 `qcd_reweighting_v1/`。随后运行下文的标准绘图命令，检查各方案的闭合和按过程、flavor 分组的贡献。
3. **模板和校准。** 第二遍可继承同一共同分母与区域，在 MC 应用已验证的地图，填充按 flavor、pT 和 cc pass/fail 分开的 SV 质量与 τ₂₁ 模板。随后检验控制区模板闭合、μ-tag 对信号的偏差及信号响应，再进入拟合、系统学和 SF 交付。

## 全年 D_tqq 生产记录

主批次 `Dtqq_2024_20261204_gpart` 已完成。冻结提交材料保存在
`/afs/cern.ch/user/h/hanw/.mutag-condor/Dtqq_2024_20261204_gpart`。

300 个独立作业共处理 43,319 个文件。BTagMu、QCD、VJets、TTbar、TTto4Q、SingleTop 分别占 18、45、130、55、31、21 个。单作业申请 1 CPU、3,000 MB 内存、6,500 MB scratch 和 `tomorrow`（24 h）。worker 每次拷贝一个完整文件到 scratch，核对冻结的 Adler-32，处理后释放本地副本。固定访问地址读取失败时尝试 CERN 和 FNAL redirector。每个分片保留归一化前的直方图和 cutflow，成功产物经校验和与 POSC 写到 EOS 的 `parts/`。输入缺失或事件数不符会使分片失败。[文件切分](batch/split.py) · [worker](batch/worker.sh) · [文件处理](batch/process.py)

在另一节点也可以查看队列、已写入的分片和 held 原因。

```bash
cd /afs/cern.ch/user/h/hanw/.mutag-condor/Dtqq_2024_20261204_gpart
CLUSTER=$(cut -d. -f1 submitted.txt)
condor_q -name bigbird08.cern.ch "$CLUSTER"
condor_q -name bigbird08.cern.ch "$CLUSTER" -hold
OUT=/eos/user/h/hanw/ttHcc/mutag_data/2024/Dtqq_2024/pocketcoffea/Dtqq_2024_20261204_gpart
find "$OUT/parts" -maxdepth 1 -name 'j*.coffea' -type f | wc -l
```

已写齐 300 个分片后，在同一 AFS 目录运行 `bash merge.sh`。该命令加载冻结代码，逐分片核对样本名和事件计数，再对全年各 dataset 统一 postprocess，输出 `$OUT/output_all.coffea`。若有失败，先在 `logs/<cluster>.<proc>.err` 和 `.out` 查看对应文件与错误。作业不会按本项目的脚本自动重提。

本批次的 [prepare.py](batch/prepare.py) 用共享环境重建冻结运行包。逐文件事件数、字节数与 Adler-32 来自 2026-11-30 冻结生产的 `inputs/files.json.gz`（SHA-256 `3cf67b91373595b0fc66d3917eee9e6ba8cc2a92eb32733b96cb5fecef87a8ad`），按当前 43,319 个 LFN 截取后保存在 [逐文件清单](datasets/control_file_metadata_2024.json.gz)。Condor dry-run 已展开 300 条作业。提交前在 lxplus 用同一冻结 worker 从 XRootD 实读一份 QCD，经校验上传到旧批次的 `worker_check/check.coffea`（现归档于 `$OUT/../archive/Dtqq_2024_20261202_v1/`），该文件独立于正式分片。新入口还用一份 data 和一份 QCD 实测分片合并，60 张 dataset/flavor 直方图与单次运行的产额和方差逐 bin 一致。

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

| 每张 map 下的目录 | MC 分组 | 变量数 |
|---|---|---:|
| `plots/inclusive/` | QCD、VJets、SingleTop、全强子 ttbar、含轻子 ttbar | 15 |
| `plots/by_flavor/inclusive/` | light、c+cc、b+bb | 15 |
| `plots/by_five_flavor/inclusive/` | light、c、cc、b、bb | 15 |

例如，用保存的标准 3D 直方图重新绘制这 45 张图时，直接运行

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

全年 inclusive 图在同一批次的 `plots/inclusive`（按过程）、`plots/by_flavor/inclusive`
（light、c+cc、b+bb）和 `plots/by_five_flavor/inclusive`（light、c、cc、b、bb）。
三个视图使用同一份加权直方图，数据点相同。重画这 15 个变量使用父批次控制目录的
`bash merge_and_plot_missing.sh`。

从上游 `b3875cb` 起，完整 processor 同时保存 `ptrel_leadmuon` 和对应的
80-bin、0–40 GeV 直方图。对已完成的批次，[补算入口](batch/ptrel.py) 按原分片与
probe 键补读 NanoAOD，选取官方匹配的首个非孤立 μ，按包含 μ 的 AK8 轴计算
相对横动量。锥重叠时，匹配考虑所有合格 AK8，包括位于 X2p 质量窗外的竞争者。
新增列独立保存于 `ptrel/parts/j*.parquet`，可按
`(source_lfn, source_entry, jet_index)` 与旧表关联。
[合并程序](batch/ptrel_hist.py) 核对逐行键，并将 inclusive 总权重与方差
（含上下溢）逐 dataset、逐 flavor 对照原直方图。合并只输出新增变量。

本次手动提交的控制目录是
`/afs/cern.ch/user/h/hanw/.mutag-condor/Dtqq_2024_20261207_ptrel`。
其中 `queue.txt` 有 276 个非空分片，其余 24 个已生成带 schema 的空表。
在该目录运行 `bash submit.sh` 后，可用
`condor_q -name bigbird08.cern.ch -constraint 'MutagProduction == "Dtqq_2024_20261207_ptrel"' -nobatch` 查询。
作业结束后运行 `bash merge_and_plot.sh`，会在三个视图各新增一张 inclusive 图。
真实 BTagMu 和 QCD 单文件的逐 probe 对照及单位面积形状图保存在父批次的 `ptrel/pilot/`。
