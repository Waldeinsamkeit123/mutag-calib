# 从零理解 mutag-calib 默认分析：README 示例、样本、源码与拟合

撰写日期：2026-11-02。阅读对象：第一次接触 μ-tag 方法、希望知道本仓库每一步到底做什么的分析者。

**核心结论：默认分析先用 BTagMu 触发和喷注内非孤立 μ 子，选出重味较丰富的 AK8 控制样本；再用 MC 提供的 SV 质量形状，在 tagger 的 pass/fail 区域联合拟合数据，推断 tagging 效率的 data/MC 比值。** HHbbgg、HHbbtt 是待校准工作点及质量选择的配置名称，并不意味着校准样本里要求存在 HH→bbγγ 或 HH→bbττ 事件。

本文以 README 的 **Run 3、ParticleNet、单个工作点、pass/fail** 流程为主线，具体采用 `fit_templates_HHbbgg.py`，并逐项对照 HHbbtt。最后解释 README 新增的 GloParT 多 WP 联合拟合。你自己的 ttHcc 实现另有目录，只在最后作区别说明。

版本依据：本地 fork commit **`3abf5658edbc169ccc245826094b6b393ae7215c`**，不是对 GitHub 最新默认分支的猜测。本文还核对了本机 `myenv` 中 PocketCoffea 0.9.13 的实现；同一个包版本下若源码有修改，行为仍可能变化，因此记录了相关源码 SHA256。

配套文件：

- [完整样本附录：179 个 dataset 的精确 DAS 名称](samples.md)。
- [机器可读样本清单、源码哈希及版本依据](sources_and_samples.json)。
- [7 项实际执行的内存断言结果](checks.json)。
- [原始 README](../../README.md)。

本文是**源码解释与操作说明**。本轮没有重新读取这些 dataset 的全量 ROOT 文件，没有提交 Condor，没有重新测量 SF。文中为解释公式使用的数字均明确标为教学例子。

## 阅读路线

1. 先理解“校准什么、为什么需要 μ 和 SV”。
2. 再看输入样本和事件到喷注的完整选择链。
3. 然后理解三维重加权如何进入最终模板。
4. 最后看 pass/fail 联合似然、系统学及可执行命令。

代码阅读建议按第 3 节的调用链进行；不要一开始从 800 多行的 `create_datacards.py` 通读起。

## 1. 究竟在校准什么

### 1.1 Tagger、工作点和效率

AK8 是半径参数 R=0.8 的大半径喷注集合名称。boosted 的重粒子衰变产物可能被同一个 AK8 jet 包含。tagger 为每个 jet 给出判别分数，工作点 WP 再把连续分数变为通过/未通过。

默认 Run 3 配置读取 NanoAOD 的 `FatJet.particleNet_XbbVsQCD`。本仓库的默认 ParticleNet 流程直接用这个已存在的分数，不在运行时训练网络，也不在这里重新推理 ParticleNet。

设某真值味道为 f，例如把含 b 的喷注归为拟合中的 b 过程。给定时期、pT 区间、质量范围和 μ-tag 选择，其 MC 效率定义为：

\[
\epsilon_f^{MC}=\frac{N_f^{MC,pass}}{N_f^{MC,pass}+N_f^{MC,fail}}.
\]

这里的 N 是最终拟合域中的**加权喷注数**。它不是输入 ROOT 的事件数，也不是未经 μ-tag 的全部 AK8 数目。

希望测得的是

\[
SF_f=\frac{\epsilon_f^{data}}{\epsilon_f^{MC}}.
\]

数据没有 `hadronFlavour` 真值标签，不能直接数出“数据中有多少 b jet 通过 WP”。因此需要通过 SV 分布拟合不同味道的贡献。

### 1.2 三个容易混淆的“tag”

| 名称 | 在这里的作用 | 是否是最终待测工作点 |
|---|---|---|
| BTagMu trigger | 在线记录带 jet/μ 特征的事件 | 否 |
| μ-tag | 离线要求 AK8 内有满足条件的非孤立 μ | 否，是校准样本定义 |
| ParticleNet / GlobalParT3 tag | 按分数和 WP 划分 pass/fail | 是 |

μ-tag 是构造测量样本的工具，并不是在用 μ 的效率代替 ParticleNet 的效率。

### 1.3 为什么用喷注内 μ

重味强子衰变可以产生喷注内 μ。选择非孤立 μ，能够得到具有重味信息、又不依赖待校准 Xbb 分数的样本。这个方法并不假设每个 μ 都来自 b，也不要求它必定来自 Higgs。

样本中仍有 c、light、top 和 V+jets 的贡献。因此必须保留这些成分并检查它们的形状、比例及选择偏差。一个 μ-tagged QCD jet 与 Higgs→bb/cc jet 的组成、辐射和衰变结构也未必一样；从控制样本迁移到信号是后续物理验证问题。

## 2. 整条分析链

```mermaid
flowchart TD
    A[dataset definitions: DAS 名称与 metadata] --> B[build-datasets: ROOT URL 清单]
    B --> C[PocketCoffea: skim、校准、AK8 与 μ 选择]
    C --> D[Step 1: pT-eta-tau21 直方图]
    D --> E[数据减去 top/VJets，再除以 QCD]
    E --> F[按时期、jet position 保存 correctionlib map]
    C --> G[Step 2: pT × mass × WP pass/fail 分类]
    F --> G
    G --> H[五种真值模板及 SV mass × tau21 直方图]
    H --> I[Step 3: tau21 投影、合并为三味道、datacards + shapes.root]
    I --> J[Combine: pass/fail 联合拟合]
    J --> K[SF、协方差、拟合诊断]
    K --> L[tau21 与残余形状变化，形成不确定度汇总]
```

这里有两次 NanoAOD 处理：第一次获得重加权 map；第二次应用 map 生成待拟合模板。改变 map 的定义后，通常需要重新生成第二步模板。改变 `tau21` 上限则不一定需要重跑 NanoAOD，因为第二步保存了 SV 变量与 `tau21` 的二维直方图。

## 3. 每一层代码负责什么

| 文件 | 作用 | 直接使用它的地方 |
|---|---|---|
| [ptreweighting_run3.py](../../mutag_calib/configs/pt_reweighting/ptreweighting_run3.py) | 第一次生产的总配置：输入、skim、权重、map 分箱 | `pocket-coffea run --cfg ...` |
| [fit_templates_HHbbgg.py](../../mutag_calib/configs/fit_templates/fit_templates_HHbbgg.py) | HHbbgg 模板总配置 | 第二次 `pocket-coffea run` |
| [fit_templates_HHbbtt.py](../../mutag_calib/configs/fit_templates/fit_templates_HHbbtt.py) | HHbbtt 模板总配置 | 同上，另一套质量窗口和 WP |
| [fatjet_base.py](../../mutag_calib/workflows/fatjet_base.py) | MuonGood、FatJetGood、μ 匹配、τ21、SV 变量 | 两条生产流程的共同父类 |
| [pt_reweighting.py](../../mutag_calib/workflows/pt_reweighting.py) | 前两个候选的 position、μ-tag | 第一步 processor |
| [mutag_processor.py](../../mutag_calib/workflows/mutag_processor.py) | position 和 QCD 的逐 jet 三维权重 | 第二步 processor 的父类 |
| [mutag_oneMuAK8_processor.py](../../mutag_calib/workflows/mutag_oneMuAK8_processor.py) | 要求每个保留 jet 内至少一个 MuonGood | 第二步实际 processor |
| [functions.py](../../mutag_calib/configs/fatjet_base/custom/functions.py) | pT、质量、WP、真值味道的布尔判断 | 各配置通过 Cut 工厂调用 |
| [cuts.py](../../mutag_calib/configs/fatjet_base/custom/cuts.py) | 把函数与参数包装成 PocketCoffea Cut | skim、preselection、categories |
| [leptons.py](../../mutag_calib/lib/leptons.py)、[muon_matching.py](../../mutag_calib/lib/muon_matching.py) | μ 的质量/隔离要求及匹配接口 | `fatjet_base.py` |
| [deltar_matching.py](../../mutag_calib/lib/deltar_matching.py) | 把 μ/SV 分配给最近的 jet | μ 与 SV 匹配 |
| [sv.py](../../mutag_calib/lib/sv.py) | SV corrected mass 和最终 fit observable | `fatjet_base.py` |
| [calibrators.py](../../mutag_calib/lib/calibrators.py) | softdrop mass 校准的本仓库修正子类 | 两步配置的 calibrators |
| [scale_factors.py](../../mutag_calib/configs/fatjet_base/custom/scale_factors.py)、[weights.py](../../mutag_calib/configs/fatjet_base/custom/weights.py) | 默认 trigger prescale 权重 | PocketCoffea weights manager |
| [compute_3d_reweighting.py](../../mutag_calib/scripts/compute_3d_reweighting.py) | 用第一步直方图生成 correctionlib map | 第一步生产之后 |
| [create_datacards.py](../../mutag_calib/scripts/create_datacards.py) | τ21 投影、过程合并、系统学、输出 card/ROOT | 第二步之后 |
| [datacard_mutag.py](../../mutag_calib/utils/stat/datacard_mutag.py) | 实现 fail 区域的效率守恒补偿公式 | `create_datacards.py` |
| [fit_diagnostics.py](../../mutag_calib/scripts/fit_diagnostics.py) | 当前单 WP Combine 拟合命令 | 在每个 workspace 目录执行 |
| [extract_fit_results.py](../../mutag_calib/scripts/extract_fit_results.py) | 从 `fit_s` 提取 SF，写 JSON/CSV | Combine 拟合之后 |
| [make_SFs_plots.py](../../mutag_calib/scripts/make_SFs_plots.py) | τ21/残余重加权差异及最终汇总图 | 所有相关变化拟合之后 |

实际继承关系：

```text
PocketCoffea BaseProcessorABC
└── fatjetBaseProcessor
    ├── ptReweightProcessor                         # Step 1
    └── mutagAnalysisProcessor
        └── mutagAnalysisOneMuonInAK8Processor      # Step 2
```

`Configurator` 是“装配表”：它决定读取哪些文件、使用哪个 processor、注入哪些 YAML 参数以及生成哪些直方图。processor 是“执行逻辑”。不是目录里每个 Python 文件都会被默认命令运行。

特别注意：`custom/jets.py`、`custom/leptons.py` 的存在不代表默认对象选择经过它们。默认 `fatjet_base.py` 明确导入的是 PocketCoffea 的 `jet_selection` 和本仓库 `lib/leptons.py`。

## 4. 具体用了哪些 sample

### 4.1 三层名字

以一个 QCD 输入为例：

```text
sample:    QCD_MuEnriched
  dataset: QCD_PT-170to300_MuEnrichedPt5_Pt-170to300_2022_preEE
    files: 数百个 root://.../store/mc/...root 中的已登记文件
```

- **sample** 是处理逻辑的分组名称。例如只有 `QCD_MuEnriched` 和 `QCD_Madgraph` 接受这里的三维逐 jet 重加权。
- **dataset** 是具有特定时期、生成器分段和 metadata 的输入条目。
- **subsample** 是同一输入运行时按真值味道再划分的部分，如 `QCD_MuEnriched__QCD_MuEnriched_bb`。
- **fit process** 则进一步把所有 sample 中的 b/bb 合为 b，c/cc 合为 c。它不等于 sample。

### 4.2 六组输入的用途

| sample | 内容 | 三维 map 的作用 | 最终 nominal fit 的作用 |
|---|---|---|---|
| `DATA_BTagMu` | BTagMu primary dataset | 提供观测分布 D | `data_obs` |
| `QCD_MuEnriched` | Pythia8 的 μ 富集 QCD | 分母 Q | 主 QCD 模板 |
| `VJets` | W/Z→qq 加 jets | 从数据中扣除 | 按真值味道并入 b/c/light |
| `TTto4Q` | 全强子 ttbar | 从数据中扣除 | 按真值味道并入 b/c/light |
| `SingleTop` | tW、t-channel、s-channel | 从数据中扣除 | 按真值味道并入 b/c/light |
| `QCD_Madgraph` | MadGraph MLM + Pythia8 的 QCD HT 分段 | 不参与第一步 map 分母 | 只提供 QCD 模型形状变化；不作为额外 nominal QCD 相加 |

没有把 HH、ttH、ggH 信号样本作为这套默认 nominal 模板输入。README 提到 ggH(bb/cc) validations 属于待验证方向，不是这条默认命令已经做过的工作。

### 4.3 年份与 NanoAOD campaign

| 代码年份 | BTagMu data | MC campaign 主体 | HHbbgg 默认模板是否选择 |
|---|---|---|---|
| `2022_preEE` | Run2022 C、D | `Run3Summer22NanoAODv12` | 是 |
| `2022_postEE` | Run2022 E、F、G | `Run3Summer22EENanoAODv12` | 是 |
| `2023_preBPix` | Run2023 C v1、v2、v3、v4 | `Run3Summer23NanoAODv12` | 是 |
| `2023_postBPix` | Run2023 D v1、v2 合并在一个 dataset 条目 | `Run3Summer23BPixNanoAODv12` | 是 |
| `2024` | Run2024 C–I，`MINIv6NANOv15` | Summer24 NanoAODv15 系列，具体版本见附录 | 否；专用 2024 GloParT 配置选择它 |

第一步 `ptreweighting_run3.py` 的年份列表包含 2024；普通 `fit_templates_HHbbgg.py` 只包含前四项；普通 HHbbtt 配置又包含 2024。**文件名同为 run3，不代表各步骤默认年份完全一致。**

四个主线时期分别登记 34、35、36、33 个 dataset，总计 **138**。2024 还有 41 个，因此六份输入 JSON 共 **179** 个条目。登记数不等于已经成功处理的数目。

### 4.4 QCD μ 富集样本的七个生成区间

2022_preEE 的 metadata 截面如下，其他时期逐项见附录。表中值只是本仓库的归一化输入，不是本轮重新认证的截面。

| Primary dataset 中的部分名称 | 登记 xsec [pb] |
|---|---:|
| `QCD_PT-120to170_MuEnrichedPt5` | 22980 |
| `QCD_PT-170to300_MuEnrichedPt5` | 7763 |
| `QCD_PT-300to470_MuEnrichedPt5` | 699.1 |
| `QCD_PT-470to600_MuEnrichedPt5` | 68.24 |
| `QCD_PT-600to800_MuEnrichedPt5` | 21.37 |
| `QCD_PT-800to1000_MuEnrichedPt5` | 3.913 |
| `QCD_PT-1000_MuEnrichedPt5` | 1.323 |

这些名字后接 `_TuneCP5_13p6TeV_pythia8`。例子：

```text
/QCD_PT-170to300_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/
Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/
NANOAODSIM
```

以上为方便阅读换行；精确的一行 DAS 字符串在附录里。

`PT-170to300` 是生成样本分段，**不是最终 AK8 的测量 pT bin**。所以生成样本 PT 低于 300 并不意味着它不能贡献重建 AK8 pT>300 的模板。`MuEnrichedPt5` 也不自动保证每个最终选中的 AK8 内恰好有一个满足离线 tight/non-isolated 条件的 μ，离线选择仍要做。

### 4.5 其余 MC 的具体内容

2022_preEE 中：

- `QCD_Madgraph`：8 个 `QCD-4Jets_HT-*` 区间，200–400、400–600、600–800、800–1000、1000–1200、1200–1500、1500–2000、2000 以上。
- `VJets`：Wto2Q-3Jets 与 Zto2Q-4Jets 各 4 个 HT 区间，200–400、400–600、600–800、800 以上。2024 登记 10 个 VJets dataset，不能把早期的“8 个”套用到全部年份。
- `TTto4Q_TuneCP5_13p6TeV_powheg-pythia8`：1 个，登记 xsec 419.69 pb。
- `SingleTop`：`TWminusto4Q`、`TbarWplusto4Q`、`TBbarQ`、`TbarBQ`、`TWminustoLNu2Q`、`TbarWplustoLNu2Q`、`TBbartoLplusNuBbar`、`TbarBtoLminusNuB`，共 8 个。

### 4.6 JSON 是怎么生成和被使用的

`datasets_definitions_*.json` 保存 DAS 查询目标、sample 名、year、isMC、xsec 等。`pocket-coffea build-datasets` 把这些定义解析为真实 ROOT 文件清单。第二层 `*_redirector.json` 用 redirector URL 访问文件；默认配置明确读的是这些文件。

例如：

```text
定义 JSON
  → pocket-coffea build-datasets
  → MC_QCD_MuEnriched_run3_redirector.json
  → cfg.datasets["jsons"]
  → 年份/sample filter
  → processor 分块处理 ROOT Events
```

README 的 build 命令没有列出替代 QCD HT 的那条，而第二步配置需要 `MC_QCD_Madgraph_run3_redirector.json`。从零重新建输入时也要处理 [datasets_definitions_QCD_HT_run3.json](../../datasets/datasets_definitions_QCD_HT_run3.json)。现有 JSON 已在仓库中时，不需要为了理解流程而覆盖重建。

## 5. 一个事件进入程序后，发生了什么

### 5.1 先统计未选择的输入

PocketCoffea 在 skim 前记录 `initial` 和 MC 的 signed `sum_genweights`。这个分母用于最终归一化，不应换成通过 μ-tag 或 WP 之后的权重总和。

### 5.2 第一级：宽松的 event skim

两步配置都包括：

| skim | 实际意义 |
|---|---|
| `get_nPVgood(1)` | 至少一个 good PV |
| `eventFlags` | 框架按年份配置的事件质量过滤条件 |
| `goldenJson` | 数据的认证 run/luminosity-section mask |
| `get_nObj_min(1, 200., "FatJet")` | 至少一个原始 FatJet 的 pT≥200 GeV |
| `get_nObj_minmsd(1, 30., "FatJet")` | 至少一个原始 FatJet 的 mSD≥30 |
| `get_nObj_min(1, 3., "Muon")` | 至少一个原始 Muon 的 pT≥3 GeV |
| `get_HLTsel()` | BTagMu 的 HLT OR |

这些是分别执行的 event 条件；此时“有一个足够高 pT 的 FatJet”和“有一个足够高质量的 FatJet”未必由同一个对象满足。后面逐 jet 的最终选择才明确要求同一个 jet 满足全部条件。

skim 在对象重校准之前运行，作用是减少计算量。它不是最终校准分母的完整定义。

### 5.3 JEC/JER 与 softdrop mass

配置加载 [jets_calibration.yaml](../../mutag_calib/configs/params/jets_calibration.yaml)，使用：

```python
calibrators = [JetsCalibrator, JetsSoftdropMassCalibrator]
```

第二个名字在本仓库实际是 `FixedJetsSoftdropMassCalibrator` 的别名。

- AK8 的 data/MC JEC 都开启，MC 配置 JES_Total 和 JER 变化。
- `apply_pt_regr_MC/Data` 关闭，不能把它理解成已经应用所有 tagger regression 校准。
- `msoftdrop_raw` 先保存 NanoAOD 输入的 mSD。“raw”在这个字段名中指本程序重校准前的值，并不自动等于 detector-raw jet mass。
- softdrop 校准调用 PocketCoffea `msoftdrop_correction`，用 AK4PFPuppi 子喷注 JEC 重建子喷注系统的不变质量；不是直接把 mSD 乘上 AK8 的 pT 比值。
- 修正子类只返回 `FatJet.msoftdrop` 字段，以免覆盖前一 calibrator 已更新的 AK8 pT。
- 此子类的 softdrop 独立 shape-variation 列表为空；源码明确没有完成这部分 JES mass variation。不能把存在 AK8 JES/JER 变化理解为已经覆盖完整 JMS/JMR。

具体 JEC 标签/JSON 从 PocketCoffea 默认参数和本仓库覆盖参数共同解析，应以生产目录保存的参数 dump 为准。

### 5.4 MuonGood：不是常见的 isolated lepton selection

来源：[object_preselection.yaml](../../mutag_calib/configs/params/object_preselection.yaml) 与 `lib/leptons.py`。

```text
Muon.pt > 5 GeV
abs(Muon.eta) < 2.4
Muon.tightId == True
Muon.pfRelIso04_all > 0.15
```

最后一个是不等号 **`>`**：反隔离选择。等于 0.15 不通过。没有把 μ 的质量选择写成 NanoAOD `softId`；“soft muon”在方法描述中并不意味着代码要求 `softId`。

配置里还存在 Electron 和 AK4 Jet 参数，但这条主流程并没有据此加入一个 ttH 式孤立轻子 veto、AK4 多 jet multiplicity 或事件级 NN 选择。

### 5.5 FatJetGood

默认核心条件：

```text
校准后的 FatJet.pt > 300 GeV
abs(FatJet.eta) < 2.4
jetId_corrected >= 2
FatJet.msoftdrop > 30 GeV
```

默认是 **tight Jet ID**，不是你 Pepper nominal 的 tightlepveto 定义。对主线 NanoAODv12 的 AK8，安装的 PocketCoffea 在 tracker acceptance 中从 tight bit 得到 `jetId_corrected`，没有额外要求 tight lepton veto。

调用 `jet_selection` 时没有传入 lepton-cleaning collection，因此这里也没有用 ΔR 清除包含 MuonGood 的 jet；若把包含 μ 的 jet 清掉，反而会破坏 μ-tag 样本。

如果 NanoAOD 没有 FatJet 的 `nBHadrons/nCHadrons`，`process_extra_after_skim` 先剔除 `genJetAK8Idx<0` 的 MC jet，然后从对应 `GenJetAK8` 复制重强子数。这是 **MC 分母定义的一部分**，data 不做 truth matching；不能忽略这个影响。

### 5.6 μ 匹配、取前两个、再 μ-tag：顺序很关键

实际执行顺序是：

1. 基础 FatJetGood 选择。
2. 对全部此时的 FatJetGood 和 MuonGood 做最近 ΔR 匹配。
3. 每个 μ 只分配给最近的一个 jet，且要求 ΔR<0.8。
4. 计算每个 jet 的 matched μ 数。
5. processor 只保留当前 FatJetGood 集合前两个，赋予 `pos=0/1`。
6. 再要求 `nMuonGoodMatchedToFatJetGood >= 1`。
7. event preselection 要求最终至少留下一个 FatJetGood。

`pos` 是 **μ-tag 前**的位置：如果第一个候选没有 μ，第二个有 μ，留下来的 jet 仍然是 `pos=1`，不会变成 0。第 3 个 jet 即使含 μ，也不会补位进入前两个。

准确说，代码截取的是“当前集合的前两个”，并没有在这段 processor 中再次 `argsort(pt)`。JEC/JER calibrator 是否在 variation 后重排受其 `sort_by_pt` 参数控制；nominal 也不能仅凭注释认定这里重新按 corrected pT 排了一次序。

默认没有要求每个 subjet 都含 μ，也没有要求两个 μ。相关 subjet matching 函数存在，但这里未启用。

### 5.7 τ21

定义：

\[
\tau_{21}=\tau_2/\tau_1 \quad (\tau_1>0).
\]

`tau1<=0` 时赋为正无穷。因此这些 jet 不会通过最终有限的 `tau21` 上限。较低的 τ21 用于构造较强的两分支子结构选择，但它不是 Xbb tagger 分数。

**第二步 processor 并不直接固定 τ21<0.30。** 它保存二维直方图，随后由 datacard 脚本投影得到不同上限的模板。

## 6. 触发和物理归一化

### 6.1 HLT OR

默认 Run 3 YAML 为各时期登记四条（NanoAOD HLT 字段省略 `HLT_` 前缀）：

```text
BTagMu_AK8DiJet170_Mu5
BTagMu_AK8Jet170_DoubleMu5
BTagMu_AK8Jet300_Mu5
BTagMu_AK4Jet300_Mu5
```

MC 使用配置触发的 OR，data 根据 `primaryDataset=BTagMu` 选择对应 OR。离线 μ 选择与在线触发要求是两层条件；代码没有仅因为触发通过就认为离线 μ 已通过。

### 6.2 默认 prescale 的真实代码行为

[triggers_prescales_run3.yaml](../../mutag_calib/configs/params/triggers_prescales_run3.yaml) 使用常数，不是逐 run/LS 的曝光积分：

| 时期 | AK8DiJet170 | AK8Jet170_DoubleMu5 | AK8Jet300 | AK4Jet300 |
|---|---:|---:|---:|---:|
| 2022_preEE/postEE | 5 | 1 | 1.2 | 1 |
| 2023_preBPix/postBPix | 12 | 1 | 2 | 1 |
| 2024（通用 YAML） | 12 | 1 | 2 | 1 |

`sf_trigger_prescale` 的 Run 3 逻辑：

- 若触发 AK4Jet300 或 AK8Jet170_DoubleMu5，权重为 1。
- 否则，若触发 AK8Jet300，权重为其 prescale 的倒数。
- 再否则，若触发 AK8DiJet170，权重为其 prescale 的倒数。

**这个 wrapper 默认 `isMC_only=True`，所以它作用于 MC；数据仍按观测计数。** 它尝试把 MC 的触发接受率按常数近似压低，不是在数据上乘 prescale 恢复未触发事件。

例如 2022 只触发 AK8Jet300 的 MC 得到 1/1.2，只触发 AK8DiJet170 的 MC 得到 1/5。这一点已用人工数组运行核对。

仓库虽然有 `dump_prescale.py`、`analyze_prescales.py` 等工具和逐 run/LS JSON，但默认配置读取常数 YAML，`sf_trigger_prescale` 并没有自动调用那些文件。拥有这些文件不代表默认生产使用了精确 OR 曝光。

### 6.3 MC 权重公式

对 sample s 中的事件 e、该事件中的某个选中 jet j，主线直方图权重可概括为：

\[
w_{e,j}=\frac{\sigma_s\mathcal L_y}{\sum_{e'\in s}w^{gen}_{e'}}
 w^{gen}_e\,w^{PU}_e\,w^{trigger}_e\,
 \begin{cases}w^{3D}_j,&s\text{ 为 QCD}\\1,&\text{其他 sample}.\end{cases}
\]

第二步还按配置生成 PS、PU、JES/JER 的变化。公式的截面/分母实际按 dataset 条目处理，不能先把不同生成区间的事件混在一起用一个分母。

- `genWeight` 保留符号，不是绝对值，也不是只取 sign。
- `XS` 直接采用 dataset metadata 的 `xsec`。
- `lumi` 采用该时期 `lumi.picobarns[year].tot`。
- `pileup` 调用框架的 PU correction。
- `1/sum_genweights` 在 postprocess 阶段完成。
- 3D 权重是 jet/histogram 层权重，不是先把两个 jet 的权重相乘成为一个 event 权重。

本机主线四个时期的框架 luminosity 参数分别为 7980.4、26671.7、17960、9680 pb⁻¹。它们是框架配置值，**不等于已认证的特定 BTagMu OR 有效曝光**。

两个 jet 都被填充时，每个 jet 各接受同一个 event 基础权重以及自己的 3D 权重。直方图可以出现负权 MC 贡献；负 bin 不会因为用了 Combine 就自动成为合法模型。

## 7. MC 的五种真值味道如何定义

实际函数为 `flavor_mask`：

| subsample | 判定 |
|---|---|
| `bb` | `hadronFlavour==5` 且 `nBHadrons>=2` |
| `b` | `hadronFlavour==5`，排除上面的 bb |
| `cc` | `hadronFlavour==4` 且 `nBHadrons==0` 且 `nCHadrons>=2` |
| `c` | `hadronFlavour==4`，排除上面的 cc |
| `l` | `hadronFlavour<4`，并排除其余重味掩码 |

这里 `b` 的实现是“非 bb 的 hadronFlavour=5”，不是另写一个 `nBHadrons==1` 条件；对异常 truth 输入，两者不保证等价。

这些标签是 MC 中 jet 的重强子内容分类。`bb` 不表示必定来自 Higgs→bb，`cc` 也不表示必定来自 Higgs→cc。一个 QCD gluon splitting 产生的双重味 jet 也可能进入对应类别。

第二步输出保留五类、各个物理 sample、各 dataset。到了 datacard 才合并成：

```text
light = 所有 nominal sample 的 l
c     = 所有 nominal sample 的 c + cc
b     = 所有 nominal sample 的 b + bb
```

所以默认拟合得到的 **SF_c 同时缩放 c 与 cc 的合并过程，SF_b 同时缩放 b 与 bb 的合并过程**。它没有独立测量 SF_cc 和 SF_bb。

## 8. 第一步：三维重加权怎么做

### 8.1 输入区域

第一步已经完成 μ-tag，但还没有按 Xbb WP 分 pass/fail。它建立四类区域：

```text
pt300msd30:       pt>300, mSD>30
pt300msd80:       pt>300, mSD>80
pt300msd30to210:  pt>300, 30<mSD<210
pt300msd80to170:  pt>300, 80<mSD<170
```

这是 tagger-inclusive 的 μ-tag 样本，不是无条件的全体 AK8 样本。

### 8.2 Map 的坐标和分箱

按 `pos=0/1` 分开，对三个连续变量做 map：

```text
pT edges [GeV]:
300,320,340,360,380,400,450,500,550,600,700,800,900,2500

eta edges:
-5,-2,-1.75,-1.5,-1.25,-1,-0.75,-0.5,-0.25,
0,0.25,0.5,0.75,1,1.25,1.5,1.75,2,5

tau21 edges（默认粗分箱）:
0,0.2,0.3,0.4,0.5,0.6,0.7,0.8,1
```

另存 `bintau05` 细分版本，例如 0.20、0.25、0.30……0.80。默认 HHbbgg YAML 指向不带 `bintau05` 的 `FatJetGood_pt_eta_tau21_*_reweighting.json`。

“3D”指三个连续坐标；文件还带 category、shape variation、stat variation、position 等离散输入。不能因为读取接口有更多参数就把它理解为重新训练一个高维网络。

### 8.3 权重计算

每个 bin 中：

\[
W(p_T,\eta,\tau_{21};pos)=\frac{D-B}{Q},
\]

其中 D 是 BTagMu data，B 是 VJets+TTto4Q+SingleTop 的归一化 MC，Q 是 QCD_MuEnriched 的归一化 MC。五个 truth subsample 在此求和；map 本身不按 truth flavor 分开。

教学例子：某 bin 有 data=1200，非 QCD MC=200，QCD MC=800，则 W=1.25。这个 bin 的 QCD jet 在第二次生产时额外乘 1.25。

脚本还计算

\[
\delta W=\sqrt{\frac{V_D+V_B}{Q^2}+\frac{(D-B)^2 V_Q}{Q^4}},
\]

并存 nominal、statUp=W+δW、statDown=W−δW。每个 shape variation 也有自己的 map。

这一步可以同时改变 QCD 运动学形状和整体归一化，不是只把所有直方图归一到单位面积。

### 8.4 默认实现的空 bin 和范围策略

`compute_3d_reweighting.py` 把 ratio 的 NaN、±inf 改成 1，把对应非有限误差改成 0；correctionlib 输出使用 `flow="clamp"`，范围外使用边缘 bin。**有限的负 ratio 不会在这里自动禁止。**

这描述的是默认行为，并不证明这些 bin 有足够物理信息。空分母、背景扣除后负数、负 statDown 或 clamp 外推都需要在实际测量中检查。

`--test` 只是重读 correctionlib 并在少量坐标打印权重，不是 MC closure、覆盖率或数据独立性检验。

### 8.5 map 如何被第二步使用

`mutagAnalysisProcessor.process_extra_after_presel()` 仅对 QCD_MuEnriched、QCD_Madgraph 调用 `ptetatau21_reweighting()`。它展平 jet 的 pos/pT/eta/τ21，求权重后再恢复为每事件可变数量 jet 的数组，交给 HistManager 的 `custom_weight`。

HHbbgg 使用 `category: pt300msd30to210` 的 map；HHbbtt 使用自己的 YAML 和 `pt300msd80to170` map。它们随后会作用于配置中列出的所有 `FatJetGood_*` 直方图，因此宽质量范围结果也可能使用由有限质量窗口推导的 map，需要理解这种迁移。

默认代码确实构造了 map 的 statUp/statDown 数组，但最终主线 `custom_histogram_weights` 只取 `nominal`，配置的 weight variations 也没有接入 map-stat nuisance。**不能把“JSON 存有统计上下变化”说成“最终拟合已包含这些变化”。**

默认两轮生产可以使用同一批 data/MC；代码没有自动做独立训练/拟合分样或交叉验证。重新使用同一数据构造 map 会引入统计关联，普通模板误差不自动囊括这种关联。

## 9. 第二步：工作点、pT 与质量分类

### 9.1 HHbbgg 与 HHbbtt 的默认差别

| 项目 | HHbbgg 主线 | HHbbtt 主线 |
|---|---|---|
| tagger | `particleNet_XbbVsQCD` | 同左 |
| WP | 0.40 | 0.75 |
| pT 配置 | >300 总区间，以及 300–350、350–425、>425 | 同左 |
| mass 配置 | [30,∞)、[30,210) | [40,∞)、[80,170) |
| map 来源区域 | 30<mSD<210 | 80<mSD<170 |
| 实际配置年份 | 2022/2023 四个时期 | 还包括 2024 |

基础对象已要求 mSD>30，所以 HHbbgg 的 `[30,...` 在实际交集中仍不包含恰好 30。

这些参数来自 [mutag_calibration_HHbbgg.yaml](../../mutag_calib/configs/params/mutag_calibration_HHbbgg.yaml) 与 [mutag_calibration_HHbbtt.yaml](../../mutag_calib/configs/params/mutag_calibration_HHbbtt.yaml)。主线 Python 配置直接取 `2022_preEE` 的 pT、mass 和 WP 设置供所有选中时期使用，并未在每个事件处根据年份重新切换阈值。

### 9.2 精确的不等号

对默认单 WP 的函数 `tagger_mask_inclusive_wp`：

```text
pass: score > WP
fail: NOT(score > WP) AND score >= 0 AND score <= 1
```

在正常有限 `[0,1]` 分数域内，就是 pass>`WP`、fail≤`WP`。例如 HHbbgg 的 score=0.40 进入 fail，0.400001 进入 pass。

但实现没有完整的有效性保护：score>1 也能进入 pass；负 score 不进入 fail；NaN 不进入两区。不能在解释时悄悄把它改写成“任意输入一定二分”。人工数组验证结果在 `checks.json` 中。

pT bin 函数：

```text
有限 bin: pt > low AND pt < high
无上限 bin: pt > low
```

因此恰好 pT=350 或 425 的 jet 不进入两侧的有限分段/相邻分段，但仍可能进入 >300 的 inclusive bin。这不是常见的 `[low,high)` 写法。

mass bin 函数则是：

```text
有限 bin: mSD >= low AND mSD < high
无上限 bin: mSD >= low
```

它与 map 的 `ptmsd_window` 使用 `mSD>low` 有一个等号差别。报告保留这个真实差别。

### 9.3 CartesianSelection 的含义

配置建立三个 MultiCut 维度：mass、pT、tagger/WP/region，然后做笛卡尔积。

以 HHbbgg 的一个 category 为例：

```text
msd-30to210_Pt-300to350_particleNet_XbbVsQCD-HHbbgg-pass
```

表示同一个已 μ-tagged 的 FatJet 满足：

```text
30 <= mSD < 210          # 加上基础对象 mSD>30
300 < pT < 350
particleNet_XbbVsQCD > 0.4
```

初始配置有 2 个 mass 选择 ×4 个 pT 选择 ×2 个 tagger 区域=16 个用于单 WP 模板的 category，另外还有若干 inclusive/control category。

> 这 16 个 category 不是全部互斥：>300 与三个较细 pT bin 重叠，宽质量范围与窗口重叠。默认是分别测量/检查，不应该把所有这些 category 直接作为独立数据 channel 联合相乘。

`common_cats` 中的 `inclusive` 也只是已经过 processor μ-tag/preselection 后的 inclusive，不能理解为输入文件的全部事件。

### 9.4 一个事件最多贡献两个 jet

category 的 `collection="FatJetGood"` 使选择作用在 jet 上。一个事件的两个 jet 可以同时贡献，也可以一个 pass、另一个 fail。

所以 pass/fail 是喷注层面的分区，不必是事件层面互斥。默认似然按模板 bin 的计数建模，没有显式加入同一事件两个候选之间的协方差。

PocketCoffea 的主 sample category cutflow 会把多维 mask 用 `ak.any(...,axis=1)` 化为 event mask；jet histogram 则逐 jet 填充。两者数值本来就不要求相等。对 flavor subsample 的 cutflow 又涉及其多维 truth mask，解释时也必须看层级，不能把所有 `cutflow` 都当同一个计数单位。

## 10. 最终拟合变量：SV corrected mass

### 10.1 为什么不是直接拟合 Xbb 分数

Xbb 分数已经用来定义 pass/fail。拟合需要另一个对 flavor 有区分力的变量，让数据约束两区中 b、c、light 的混合比例。默认选择 SV（secondary vertex，次级顶点）相关质量。

物理上，长寿命重味强子的衰变可以产生偏离 PV 的顶点；不同味道的 SV 质量、数目和组合形状可提供统计区分。它不能逐 jet 完美分类，所以这里使用的是整个分布的模板拟合。

### 10.2 单个 SV 的 corrected mass

`get_corrmass(sv)` 使用 SV 动量与飞行方向之间的夹角 `pAngle`：

\[
m_{SV}^{corr}=\sqrt{m_{SV}^{2}+|\vec p_{SV}|^2\sin^2\theta}
                  +|\vec p_{SV}|\sin\theta.
\]

程序把 corrected mass 写回用于后续计算的 `SV.mass`；随后匹配 SV 到 μ-tag 后保留的 FatJetGood，半径同样为 ΔR<0.8，采用最近 jet 分配。

### 10.3 “sumcorrSVmass”到底是不是质量求和

源码：

```python
sumcorrmass = sv.p4.sum().mass
logsumcorrmass = np.log(sumcorrmass)
```

因此，准确的 observable 是：

\[
M_{SV\,system}=\sqrt{\left(\sum_i E_i^{corr}\right)^2-
                            \left|\sum_i\vec p_i\right|^2},
\qquad x=\ln(M_{SV\,system}/\mathrm{GeV}).
\]

代码中的质量数值单位为 GeV，直接取自然对数。**它是修正后的 SV 四动量之和的不变质量，不是标量 `sum(mSVcorr)`**。直方图 label 写成 log(ΣmSVcorr) 是简写，不能用它替代实际计算。

同时还计算了按 `dxySig` 排序的 `sv1mass/logsv1mass` 等辅助量，但默认 datacard 不拟合它们。

### 10.4 二维直方图和 τ21 投影

默认 fit 变量名：

```text
FatJetGood_logsumcorrSVmass_tau21
```

数值轴为：

- `FatJetGood.logsumcorrSVmass`：42 个等宽 bin，范围 [-2.4,6)，宽度 0.2。
- `FatJetGood.tau21`：0、0.20、0.25、0.30、0.35、0.40、0.45……0.80、1。

此外还有 category、MC variation 等离散轴，以及按 sample/dataset 的字典层。

`create_datacards.get_1d_histogram()` 分别对 τ21<0.20、0.25、0.30、0.35、0.40 投影，只留下 x 轴。阈值正好与轴边界一致；τ21=0.30 不属于 τ21<0.30。nominal 取 0.30，其余用于选择依赖检查。

### 10.5 no-SV、非有限值与 flow 去哪里

这里特别容易从注释读错：`sv.py` 顶部提到某些 log 变量的缺省值 -5，但实际 `get_sumcorrmass` **直接 `np.log`，没有实现 no-SV→-5 的保护**。

- 无匹配 SV 时四动量求和通常给零质量，log 得到 −inf。
- 数值计算若给出负/非有限质量，也可能产生 NaN/非有限 log。
- 有限 x<-2.4 或 x≥6 是 underflow/overflow。
- 默认 datacard 重排/复制模板使用 `.view()`、`.values()` 的普通 bin，未把 flow 折入首尾 bin，也没有独立 no-SV channel。

因此最终拟合的实质是 **μ-tag、质量/pT/WP/τ21 选择后，落入可用有限 SV 直方图范围的子样本**。它不能不加说明就宣称测量了包含 no-SV 的所有 jet 的效率。

默认流程也没有像后续 ttHcc 原型那样专门输出完整 invalid/no-SV 守恒审计。输入 cutflow、带 flow 的直方图积分、最终 shapes.root 普通 bin 积分之间的差异要逐层解释。

## 11. 从 `.coffea` 到 Combine datacard

### 11.1 `.coffea` 是什么

它是 Coffea accumulator 的序列化文件，不是 ROOT tree。典型内容：

```text
variables          直方图：variable → sample/subsample → dataset
cutflow            initial、skim、presel、category 计数
sumw / sumw2       category 权重和与平方和
sum_genweights     dataset 的生成权重归一化分母
datasets_metadata  dataset/sample/year 等对应关系
```

同时生产目录通常有参数 dump、configurator 等。不要只拷走一个直方图却丢掉归一化和配置来源。

### 11.2 `create_datacards.py` 做的事情

依次是：

1. `coffea.util.load()` 读取输出。
2. 从 cutflow 找到以 `msd` 开头的 category；这是默认 `--category-prefix`。
3. `categorize_samples()` 按名字把 nominal MC 分为 b/c/light，并排除 `QCD_Madgraph_*`。
4. 按年份逐个处理；`--combined-years` 是显式的另一模式，不是默认。
5. 按 τ21 上限把二维直方图投影成一维。
6. 加入 QCD MadGraph/Pythia 模型差异形状。
7. `DatacardMutag` 合并同一个 fit process 的各 sample/dataset。
8. 从最终形状普通 bin 积分算每个 flavor 的 pass/fail 比。
9. 输出 pass/fail 各自的 `datacard.txt` 和 `shapes.root`。
10. 生成 `combine_cards.sh` 与 `passfail_ratio.yaml`。
11. τ21=0.30 额外生成 residual-SV-reweight 版本。

典型路径：

```text
fit_templates_HHbbgg/datacards/
└── 2022_preEE/
    └── msd-30to210_Pt-300to350_particleNet_XbbVsQCD-HHbbgg/
        ├── tau21_0p30/
        │   ├── pass/datacard.txt
        │   ├── pass/shapes.root
        │   ├── fail/datacard.txt
        │   ├── fail/shapes.root
        │   ├── passfail_ratio.yaml
        │   └── combine_cards.sh
        ├── tau21_0p20/ ...
        ├── tau21_0p25/ ...
        ├── tau21_0p35/ ...
        ├── tau21_0p40/ ...
        └── tau21_0p30_reweight/ ...
```

`combine_cards.sh` 执行后才得到 `datacard_combined.txt` 和 `workspace.root`。生成脚本本身不等于已经完成了 workspace，更不等于完成拟合。

### 11.3 `signal=b` 是统计模型命名

`define_processes()` 把 b 过程设为 `is_signal=True`，c、light 为 background。这只是告诉 Combine 哪个过程属于默认 signal 强度参数的作用对象。

**这里的 signal 不是 ttH/HH 的物理 signal。** b 过程同时包含 QCD、top、VJets 中属于 b/bb truth 的 jet。

### 11.4 有限 MC 统计

没有显式传 `mcstat=False`，安装的 PocketCoffea 默认是：

```text
<channel> autoMCStats 0 0 1
```

它使用模板 bin 的误差构造 MC 统计约束。特别注意，第二个 0（`include-signal`）主要控制判定 Barlow–Beeston-lite 与逐过程方案时是否把 signal 计入阈值评估，**不能解释成 b 模板完全没有 MC 统计误差**。这一点与 Combine 官方 [autoMCStats 说明](https://cms-analysis.github.io/HiggsAnalysis-CombinedLimit/latest/part2/bin-wise-stats/) 一致。

`sumw2` 的正确传播因此很重要；加权 MC 的误差一般不能用 sqrt(加权 yield) 替代。默认这套处理也不自动覆盖 map 由同一数据推导、两个 jet 来自同一事件等额外相关性。

## 12. pass/fail 联合拟合的数学含义

### 12.1 为什么 fail 区也要改变

记某 flavor 的 nominal MC 总 yield 为 N，效率为 ε，则：

\[
P=\epsilon N,\qquad F=(1-\epsilon)N.
\]

如果效率 SF 为 s，目标通过数应是 sP；但同一校准分母里通过/未通过之和还应保持 N。因此：

\[
P'=sP,\qquad F'=F+(1-s)P.
\]

写成对 fail 模板的乘数：

\[
k_{fail}=1+(1-s)\frac{P}{F}
        =\frac{1-s\epsilon}{1-\epsilon}.
\]

这就是 `get_passfail_formula()` 实际返回的 `1+(1-SF)*R`，其中 R=P/F。

`DatacardMutag` 顶部 docstring 曾写成 `SF*(1+(1-SF)*R)`，但实际函数并不包含前面的那个 SF。解释模型必须按实际公式，额外乘一次 SF 会破坏上面的效率守恒。

### 12.2 教学数字例子

假设某 flavor 在 MC 中 pass=200、fail=800：

```text
epsilon_MC = 0.2
R = 0.25
SF = 1.1
pass multiplier = 1.1
fail multiplier = 1 + (1 - 1.1)*0.25 = 0.975
新的 pass = 220
新的 fail = 780
总数仍然是 1000，新的效率 = 0.22
```

这里展示的是模型关系，不是本项目测得的数值。

### 12.3 对每个 SV bin 的预测

用 P_fi、F_fi 表示 flavor f 在 SV bin i 的 nominal 模板，忽略系统学时：

\[
\lambda_{pass,i}=\sum_f SF_f P_{fi},
\]

\[
\lambda_{fail,i}=\sum_f\left[1+(1-SF_f)R_f\right]F_{fi}.
\]

似然是 pass/fail 各 SV bin 的 Poisson 因子乘积，以及 nuisance parameter 的约束项。shape nuisance 改变模板形状，lnN nuisance 改变相应归一化。可参考 Combine 的 [datacard 与 shape analysis 文档](https://cms-analysis.github.io/HiggsAnalysis-CombinedLimit/latest/part2/settinguptheanalysis/)。

通过区和失败区的 SV 形状共同帮助区分“效率不对”与“样本 flavor 比例不对”。如果两个 flavor 形状很像、某 flavor 在 pass 中几乎为空，即使 minimizer 返回也可能无法唯一测量它的 SF。

### 12.4 当前参数名及默认冻结

当前 datacard 参数为：

```text
SF_b, SF_c, SF_light
```

Combine 默认物理模型还会创建 `r` 并作用于 b signal process。当前 [fit_diagnostics.py](../../mutag_calib/scripts/fit_diagnostics.py) 设置：

```text
--redefineSignalPOIs SF_b,SF_c,SF_light
--setParameters r=1,SF_light=1
--freezeParameters r,SF_light
```

所以当前默认实际放开的 flavor SF 是 b 和 c；light SF 固定为 1。它仍可有 `light_norm` 等 nuisance，并不意味着 light contribution 一点都不能变化。

冻结 SF_light 是默认 Xbb 场景的建模假设：light pass 往往很少，独立 SF 难以识别。这不是对任何 Hcc tagger 都成立的通用结论。

README 旧示例仍将 `r` 当作 b 的 POI；`scripts/fit/run_fit.sh` 还存在 `l` 等旧名称。**当前 card 应配当前 `fit_diagnostics.py`；不要把这几个版本的命令拼起来。**

### 12.5 参数合法范围

公式要求 sε≤1，即 `SF <= 1/epsilon_MC`，否则 fail 预测变为负数。默认 card 的简单参数范围是 [0,5]，这个盒状范围并不保证对每个 flavor 都满足上述条件。

若 fail 为零，默认实现遇到非有限 R 会退回普通 rate parameter。这个回退避免生成非法公式，但不等于仍有一个可识别、严格守恒的效率测量。

实际测量必须检查参数是否撞界、每个 process/bin 是否非负、profile interval 是否闭合，不能只看 SF 数字接近 1。

## 13. 默认系统学到底包含什么

### 13.1 Datacard 内部 nuisance

| 名称 | 类型 | 当前主线作用 |
|---|---|---|
| `lumi` | lnN | 所有 nominal MC；2022 为 1.014，2023 为 1.013 |
| `pileup` | shape | PU 权重上下变化 |
| `QCD_MuEnriched_ratio` | shape | 替代 QCD 生成模型的 SV 形状差异 |
| `sf_partonshower_isr/fsr` | shape | 配置 sample 中的 PSWeight 变化 |
| `AK8PFPuppi_JER` | shape | AK8 JER 变化导致的模板变化 |
| `AK8PFPuppi_JES_Total` | shape | AK8 总 JES 变化 |
| `light_norm` | lnN，1.20 | light 合并过程归一化 |
| `c_norm` | lnN，1.20 | c 合并过程归一化 |
| `autoMCStats` | bin 统计约束 | 来自加权模板误差 |

PS 权重在模板配置中为 QCD_Madgraph、VJets、TTto4Q、SingleTop 开启，**没有直接给 nominal QCD_MuEnriched 配置 PSWeight 变化**。因此不能把表中 PS nuisance 理解为所有 nominal QCD 事件也都有相应变化。

某 sample 缺少一个 shape variation 时，PocketCoffea 的 datacard 重排会将该 sample 的该变化设为 nominal，并打印提示。因此“card 中列了 nuisance”并不能证明每一个 sample 都提供了真实变化。

### 13.2 MadGraph/Pythia QCD 形状变化

实际调用的是 `add_Madgraph_systematic_1d()`，在每个 category、τ21 投影后运行：

1. 对相同 truth flavor 的 QCD_MuEnriched 与 QCD_Madgraph 分别求和。
2. 把 MadGraph 总积分缩放到 Pythia 总积分。
3. 逐 bin 求 ratio，并截到 [0,2]；Pythia 很小的 bin 默认 ratio=1。
4. Up=Pythia×ratio，Down=Pythia×(2−ratio)。
5. 将每个变化的整体积分重新缩放到 nominal，形成以形状为主的变化。

函数内部是对传入字典的所有 dataset 求和，没有先按正在处理的 year 过滤；year 过滤在后续 datacard 聚合时发生。因此在包含多个年份的输入上，生成器形状比可能跨时期混合。这是读代码发现的范围限制，不能把当前结果描述为每个时期完全独立推导的模型差异。

遇到零积分 shape，代码可能填 `EPS_FLOOR=1e-6`；`DatacardMutag.dump()` 还可能把零积分 variation 换回 nominal 并告警。这些是程序容错策略，使用过这种回退的稀疏模板仍需物理审查。

### 13.3 拟合之外再加入的两项

`make_SFs_plots.py` 默认 nominal τ21<0.30。

第一项是选择依赖：

\[
\delta_{\tau_{21}}=\max_{t=0.20,0.25,0.35,0.40}|SF(t)-SF(0.30)|.
\]

第二项是 residual fit-variable reweight：在某个 mass/pT/WP 的 pass+fail 并集中，对每个 SV bin 取

\[
W_i^{SV}=\frac{D_i^{pass}+D_i^{fail}}
 {MC_i^{pass}+MC_i^{fail}},
\]

把它应用于该 bin 中所有 nominal MC flavor/process、两区及相应 variations，再拟合一次。取其 SF 与 nominal SF 的差作为外部项。

这与前面的 pT/eta/τ21 三维重加权是 **两件不同的事**。前者在模板生产阶段作用于 QCD；这里的 residual reweight 在 datacard 阶段作用于合并使用的 MC。

当前 `_reweight` card 仍使用 nominal card 计算的 pass/fail ratio；并没有根据重加权后的模板重新定义一套 R。解释这个外部检查时应说明它保持 nominal 参考关系，不能自动当作重新定义后效率的严格闭合证明。

上下总误差分别按平方和合并：

\[
\sigma_{tot,\pm}=\sqrt{\sigma_{fit,\pm}^2+\delta_{\tau_{21}}^2+\delta_{SVrw}^2}.
\]

默认绘图脚本若找不到 residual-reweight 结果，会返回该项为 0；**没有运行不能被物理解释为“该系统学恰好为零”**。正式结果需要完整检查输入变体是否存在。

### 13.4 没有自动完成的验证

默认链没有自动证明 μ/PID 依赖、SV 重建建模、重味 fragmentation/decay、b/cc 相对成分、trigger OR 曝光、proxy→Higgs 迁移、多候选相关性等已经覆盖。JMS/JMR 也不能由一个 JES_Total 名称替代。

## 14. 如何判断拟合结果可信

当前 `fit_diagnostics.py` 将 Combine 的进程返回码、命令、时间和 ROOT 文件名写入 `fit_status.json`，并按返回码打印完成。它带有 `--ignoreCovWarning`。随后 `extract_fit_results.py` 从 `fit_s.floatParsFinal()` 提取 SF 和误差。

**这些默认脚本没有把完整物理验收自动做完。** 实际结果至少需要检查：

- `fit_s.status()`、`covQual()`、EDM；ROOT 文件可打开本身不够。
- SF 是否接近边界，profile likelihood 的上下区间是否闭合。
- b/c/light 的相关系数及 nuisance pull/constraint。
- postfit 的逐 process/bin yield 和 fail 补偿是否非负。
- prefit/postfit shape、data/MC 残差、GOF。
- SF=1 Asimov 与合法非平凡注入能否回收；低统计或强相关时还需 coverage 检查。
- 同一事件两个 jet、同一数据构造 map、同一数据再拟合引入的相关性是否处理。

这些要求说明的是如何解读测量，不意味着本轮为默认全量分析运行了上述验收。

## 15. 逐步运行命令：输入、输出和环境

以下命令用于说明如何复现默认流程，**本轮没有执行事件生产或拟合命令**。所有路径按你的现有安装写出，示例输出目录与 ttHcc 原型分开。

### 15.1 两套环境

从 lxplus host shell 进入已有 PocketCoffea 环境：

```bash
bash /eos/user/h/hanw/Fatjet_Calib/enter_pocketcoffea.sh
cd /eos/user/h/hanw/Fatjet_Calib/mutag-calib
```

此脚本启动容器和子 shell、激活 `myenv` 并设置 PYTHONPATH。退出用 `exit`。

需要 Combine 时，使用另一个干净 lxplus shell，或先退出 PocketCoffea 容器：

```bash
source /eos/user/h/hanw/Fatjet_Calib/activate_combine.sh
```

它设置现有 CMSSW runtime，并进入项目目录。你不需要每次重跑安装用的 `setup_combine.sh`。仓库的安装脚本固定到 Combine v10.2.1；ROOT/CMSSW 与生产环境要分开。

README 声明需要 PocketCoffea≥0.9.8，但当前 `requirements.txt` 中相关依赖行是注释。`pip install -e .` 不能单独保证全部运行依赖已经安装；你的现有 helper 已负责进入此前配置的环境。

### 15.2 Step 0：文件清单

GRID proxy 要在 host 上、进入容器之前准备：

```bash
voms-proxy-init --rfc --voms cms -valid 192:00
```

需要重新查询文件时，在生产环境中用：

```bash
pocket-coffea build-datasets \
  --cfg datasets/datasets_definitions_DATA_BTagMu_run3.json -o
pocket-coffea build-datasets \
  --cfg datasets/datasets_definitions_QCD_MuEnriched_run3.json -o
pocket-coffea build-datasets \
  --cfg datasets/datasets_definitions_QCD_HT_run3.json -o
pocket-coffea build-datasets \
  --cfg datasets/datasets_definitions_VJets_run3.json -o
pocket-coffea build-datasets \
  --cfg datasets/datasets_definitions_TTto4Q_run3.json -o
pocket-coffea build-datasets \
  --cfg datasets/datasets_definitions_singletop_semileptonic.json -o
pocket-coffea build-datasets \
  --cfg datasets/datasets_definitions_singletop_fullyhadronic.json -o
pocket-coffea build-datasets \
  --cfg datasets/datasets_definitions_singletop_s-channel.json -o
```

`-o` 在该命令中是 overwrite 开关，应先保留原清单；它不是通用意义的“输出目录”。欧洲站点限制可用 README 的 `-rs 'T[123]_(FR|IT|DE|BE|CH|UK)_\w+'`。输入 JSON 与 xsec 更新后，应固定版本和哈希再生产。

### 15.3 先做局部运行检查

下面只选择一个时期、两个明确 dataset，每个限制文件与 chunk，并使用本地 iterative executor：

```bash
pocket-coffea run \
  --cfg mutag_calib/configs/pt_reweighting/ptreweighting_run3.py \
  -o readme_demo_smoke \
  -e iterative --test -lf 1 -lc 1 -c 2000 \
  --filter-years 2022_preEE \
  --filter-datasets DATA_BTagMu_2022_preEE_EraC,QCD_PT-170to300_MuEnrichedPt5_Pt-170to300_2022_preEE \
  --process-separately
```

这是检查文件访问、branch、配置与 processor 能否工作，不适合直接推导精细 3D map 或正式 SF。缺少 VJets/top 背景也不应被当成背景为零。

### 15.4 Step 1：生产 map 输入

README 使用 `dask@lxplus`；其原始 `run_options.yaml` 配置 **200 workers、每 worker 8GB、24小时**。下面显式覆盖为 2 workers，只示范受限入口；本报告没有启动它。

```bash
pocket-coffea run \
  --cfg mutag_calib/configs/pt_reweighting/ptreweighting_run3.py \
  -o readme_pt_reweighting \
  -e dask@lxplus \
  -ro mutag_calib/configs/params/run_options.yaml \
  --scaleout 2 \
  --filter-years 2022_preEE,2022_postEE,2023_preBPix,2023_postBPix \
  --process-separately
```

`--process-separately` 让各 dataset 输出独立 `.coffea`，便于定位失败输入和恢复。group-samples 的例子在 README 中存在，但当前 YAML 里的分组条目注释掉了。

**先确认输出是否已经归一化，再合并。** README 笼统建议 `merge-outputs`，但本机安装的 `Coffea Runner` 在每次返回前调用 `postprocess`，默认 `do_postprocessing=True`；本机 `merge-outputs` 自动发现同目录 configurator 后又会调用它，而 `rescale_sumgenweights` 没有“已经除过”的防重复标记。对上述直接运行并按 dataset 保存的已归一化结果，照搬通用 merge 可能再次除以 sum_genweights。这是本次源码检查发现的风险，本轮没有修改依赖包。

对于**上述默认 Runner 产出的、已经归一化、dataset 彼此不重叠**的文件，可在当前生产 shell 定义下面的只合并函数，避免再次 postprocess：

```bash
merge_normalized_datasets() {
  python - "$1" <<'PYMERGE'
import sys
from pathlib import Path
from coffea.util import load, save
from coffea.processor import accumulate
folder = Path(sys.argv[1])
target = folder / 'output_all.coffea'
assert not target.exists(), target
files = sorted(folder.glob('output_*.coffea'))
assert files, folder
seen = set()
def inputs():
    for path in files:
        out = load(path)
        datasets = set(out['cutflow']['initial'])
        assert not (seen & datasets), ('duplicate dataset', path, seen & datasets)
        assert out.get('datasets_metadata', {}).get('by_dataset'), path
        seen.update(datasets)
        yield out
save(accumulate(inputs()), target)
print('merged', len(files), 'files;', len(seen), 'disjoint datasets;', target)
PYMERGE
}

merge_normalized_datasets readme_pt_reweighting
```

这个片段不重新运行选择或归一化；metadata 检查只用于防止明显拿错文件，不能替代生产日志对“已经归一化”的确认。**同一个 dataset 的原始 chunk 输出不能用这个片段合并**，它们应先累计 signed sum_genweights，再统一 postprocess；断言会拒绝重复 dataset。函数也不替你检查漏了哪些 dataset，仍要对照预期清单。

保留 `configurator.pkl` 和参数 dump 作为来源；不要混入旧总文件、重复分片或其他定义的结果。`merge-outputs` 在这里作为 README 原始入口介绍，不把它在不同 executor/输出状态下的归一化行为视作已验证一致。

画图及生成 map：

```bash
make-plots -i readme_pt_reweighting/output_all.coffea

python mutag_calib/scripts/compute_3d_reweighting.py \
  -i readme_pt_reweighting/output_all.coffea \
  -o readme_pt_reweighting/3d_reweighting --test
```

重要的手动连接步骤：**把新 map 路径接入你将用于第二步的参数配置**。默认 HHbbgg 配置读的是仓库中已登记的 JSON，不会因为你刚生成了 `readme_pt_reweighting/3d_reweighting/` 就自动换成它。

保留基线时，应复制成专用参数/配置并指向新路径；若沿用原配置，则明确是在使用仓库原有 map。无论哪种，确认其 category、year、shape variation、position 与第二步一致。

### 15.5 Step 2：模板生产

使用仓库登记 map 的 HHbbgg 基线命令：

```bash
pocket-coffea run \
  --cfg mutag_calib/configs/fit_templates/fit_templates_HHbbgg.py \
  -o readme_fit_templates_HHbbgg \
  -e dask@lxplus \
  -ro mutag_calib/configs/params/run_options.yaml \
  --scaleout 2 --process-separately

# 使用上一小节定义的函数；前提同样是已归一化且 dataset 不重叠
merge_normalized_datasets readme_fit_templates_HHbbgg

make-plots -i readme_fit_templates_HHbbgg/output_all.coffea
```

若做 HHbbtt，用 `fit_templates_HHbbtt.py` 和独立输出目录；希望与 2022/2023 主线严格一致时，显式加上四时期 `--filter-years`。

核查输出里确实有 `FatJetGood_logsumcorrSVmass_tau21`、所需 sample、year、pass/fail、nominal/variations，不能只检查 `.coffea` 文件是否存在。

### 15.6 Step 3：生成 datacard

仍在 PocketCoffea 环境：

```bash
python mutag_calib/scripts/create_datacards.py \
  readme_fit_templates_HHbbgg/output_all.coffea \
  -o readme_fit_templates_HHbbgg/datacards \
  --years 2022_preEE 2022_postEE 2023_preBPix 2023_postBPix
```

默认 `--variable` 已是 `FatJetGood_logsumcorrSVmass_tau21`。这里不需要把它改成 msoftdrop；旧 `DATACARD_README.md` 的默认变量说明已经过时。

### 15.7 Step 4：选一个 leaf 创建 workspace、拟合、提取

在干净的 Combine shell：

```bash
source /eos/user/h/hanw/Fatjet_Calib/activate_combine.sh

cd /eos/user/h/hanw/Fatjet_Calib/mutag-calib/readme_fit_templates_HHbbgg/datacards/2022_preEE/msd-30to210_Pt-300to350_particleNet_XbbVsQCD-HHbbgg/tau21_0p30

bash combine_cards.sh

python /eos/user/h/hanw/Fatjet_Calib/mutag-calib/mutag_calib/scripts/fit_diagnostics.py

python /eos/user/h/hanw/Fatjet_Calib/mutag-calib/mutag_calib/scripts/extract_fit_results.py
```

这个 leaf 例子选有限质量窗口，便于理解。批量 helper 的 allowlist 见下一小节，并不保证包含此 leaf。

主要输出：

```text
workspace.root
fitDiagnostics.<category>.root
fitDiagnostics.<category>.log
fit_status.json
fitResults.json
fitResults.csv
```

可在相同 Combine shell 用下面的只读片段查看基本 RooFit 状态：

```bash
python - <<'PY'
import glob, ROOT
paths = glob.glob('fitDiagnostics.*.root')
assert len(paths) == 1, paths
f = ROOT.TFile.Open(paths[0])
assert f and not f.IsZombie()
r = f.Get('fit_s')
assert r
print('status =', r.status(), 'covQual =', r.covQual(), 'EDM =', r.edm())
for name in ['SF_b', 'SF_c', 'SF_light']:
    p = r.floatParsFinal().find(name)
    if p:
        print(name, p.getVal(), p.getErrorLo(), p.getErrorHi(),
              'range', p.getMin(), p.getMax())
    else:
        print(name, '未在浮动参数中；需确认是否按设计冻结')
print('correlation SF_b/SF_c =', r.correlation('SF_b', 'SF_c'))
PY
```

它只查看基本状态，不代替 profile、预测非负性、GOF、Asimov/注入等完整检查。

### 15.8 批量拟合和画图

已有入口：

```bash
python mutag_calib/scripts/run_combine_cards.py readme_fit_templates_HHbbgg/datacards
python mutag_calib/scripts/run_fit_results.py readme_fit_templates_HHbbgg/datacards
python mutag_calib/scripts/run_all_combine_plots.py \
  readme_fit_templates_HHbbgg/datacards -o readme_plots_combine
python mutag_calib/scripts/make_SFs_plots.py \
  readme_fit_templates_HHbbgg/datacards -o readme_plots_SF --SF-type b
```

这些入口并不是“无条件遍历任意分析配置”：`run_combine_cards.py`、`run_fit_results.py`、`make_SFs_plots.py` 都有硬编码 `ALLOWED_CATEGORIES`。当前 HHbbgg 汇总主要允许 `msd-30toInf` 的三个细 pT bin，HHbbtt 允许 `msd-80to170` 的三个细 pT bin；宽 >300 bin 或另一个 mass window 不一定运行/画图。

因此手动运行成功的某个 leaf 没出现在汇总图里，应先查 allowlist，不应立即判定物理上没有结果。

## 16. README 里的 GloParT 与多工作点联合拟合

这是一条相关但定义不同的分支，不要与前面的 ParticleNet 单阈值流程混合。

### 16.1 2024 HHbbgg 专用配置

[fit_templates_HHbbgg_2024_glopart.py](../../mutag_calib/configs/fit_templates/fit_templates_HHbbgg_2024_glopart.py) 选择 `year=['2024']`，读取：

\[
D_{bb}=\frac{\mathrm{globalParT3\_Xbb}}
 {\mathrm{globalParT3\_Xbb}+\mathrm{globalParT3\_QCD}}.
\]

分母>0 才使用比值，否则填 −999。WP 为 0.60；mass 仍使用该配置的 msoftdrop binning。不是只把普通 HHbbgg 的年份列表加上 2024 就能获得这套定义，因为普通配置仍取 2022_preEE 的 ParticleNet WP。

### 16.2 Run 2 HHbbtt GloParT 分支

[fit_templates_HHbbtt_run2_glopart.py](../../mutag_calib/configs/fit_templates/fit_templates_HHbbtt_run2_glopart.py) 读取六份 `*_run2_redirector.json`，使用不同的分数：

\[
D_{bb}^{QCDTopW}=\frac{Xbb}{Xbb+QCD+
TopbWq+TopbWqq+TopbWtauhv+TopbWev+TopbWmv+Xqq+Xcs}.
\]

它使用 `globalParT3_mass` 的质量窗口，代码构造为 `FatJet.mass * globalParT3_massCorrGeneric * (1-rawFactor)`。这与主线 msoftdrop 选择又是一个不同定义。

当前该文件默认年份是 2016_PreVFP/PostVFP；README 的 simultaneous 示例使用 2017/2018。可用显式环境变量选择：

```bash
MUTAG_YEARS=2017,2018 MUTAG_WP_SET=hadronic \
  pocket-coffea run \
  --cfg mutag_calib/configs/fit_templates/fit_templates_HHbbtt_run2_glopart.py \
  -o readme_glopart_templates -e iterative --test -lf 1 -lc 1 -c 2000
```

这仍只是小样本运行入口，不能直接产生可用完整 SF。

配置提供的 WP set：

| set | Loose | Medium | Tight |
|---|---:|---:|---:|
| hadronic | 0.369 | 0.900 | 0.990 |
| leptonic | 0.369 | 0.801 | 0.968 |

这些数值是本文件定义的选项，不是你的 ttHcc Pepper 二维 WP。

### 16.3 四个互斥 score slice

设阈值为 L<M<T：

| slice | 精确 score 范围 | category 名称对应 |
|---|---|---|
| A | score<L | Loose-fail |
| B | L≤score<M | Loose-pass，也是 Medium-fail |
| C | M≤score<T | Medium-pass，也是 Tight-fail |
| D | score≥T | Tight-pass |

注意这里的 `Loose-pass` **不是全部 score≥L 的累积通过样本**；它只表示 B。不能把六个“pass/fail”名字全部当互斥 channel 相加，否则 B、C 会被重复使用。

边界使用 `[low,high)`，与前面普通单 WP 的 `score>WP` 不同。A 是开放下界，负数 sentinel 也可能落入 A；当前窗口函数不提供完整的 tagger 有效性定义。

### 16.4 联合似然的 SF 定义

令某 flavor 的四片 MC 份额为 fA、fB、fC、fD，和为 1。三个 exclusive SF 分别缩放 B、C、D：

\[
k_B=SF_L,\quad k_C=SF_M,\quad k_D=SF_T,
\]

\[
k_A=\frac{1-SF_L f_B-SF_M f_C-SF_T f_D}{f_A}.
\]

四个 channel 在一个 fit 中拟合，因此可以获得三项 SF 的相关性。它仍然按 b/c/light 合并 truth process，并不等于你需要的 cc/bb/fail 三物理区域联合校准。

通常最终分析想要累积效率 SF，则应转换：

\[
SF_{L,cum}=\frac{SF_L f_B+SF_M f_C+SF_T f_D}{f_B+f_C+f_D},
\]

\[
SF_{M,cum}=\frac{SF_M f_C+SF_T f_D}{f_C+f_D},\qquad
SF_{T,cum}=SF_T.
\]

对固定 MC fractions，该变换对 SF 是线性的，协方差按 `C_cum = J C_exclusive J^T` 传播；若 fractions 自身也有不确定度，还要另行处理。不能只抄一个 `SF_b_Loose` 当累积 loose SF。

参数范围也需满足 `SF_L*fB+SF_M*fC+SF_T*fD<=1`。源码给出的逐参数上限并不能独立保证这条联合条件；必须检查 A 的预测非负性。

### 16.5 多 WP 的代码与命令

在具有上述四片类别的模板已经生成、合并之后，在 PocketCoffea 环境中：

```bash
python mutag_calib/scripts/create_datacards_simultaneousWP.py \
  readme_glopart_templates/output_all.coffea \
  --years 2017 2018 \
  -o readme_glopart_templates/datacards_simultaneousWP \
  --reweight
```

当前 `--reweight` 默认关闭；需要 residual-reweight 外部检查时必须显式启用，不能只因为 README 后面的绘图说明写了完整误差预算就假定已生成它。

`--nonsignal-sf per-wp` 是当前默认；`shared` 选项让非 signal flavor 的几个 slice 共享 SF，以减少参数数目。这改变模型约束，应作为明确选择记录。

在 Combine 环境中：

```bash
python mutag_calib/scripts/run_simultaneousWP_fits.py \
  readme_glopart_templates/datacards_simultaneousWP
```

生成的 leaf 含四片 card、`combine_cards.sh`、`run_fit.sh`、`wp_efficiencies.yaml`、`pois.yaml`。自动生成的 fit 脚本冻结 `r=1` 和 light SF，放开 b/c 参数；它分别运行 robust-Hesse 与 MINOS，用于协方差和 profile 误差。是否得到好结果仍要看实际诊断。

相关输出图：`run_all_combine_plots_simultaneousWP.py`、`make_SFs_plots_simultaneousWP.py`、`plot_SFs_simultaneousWP.py`。读取前先确认结果仍是 exclusive SF 基底还是已经转换后的 cumulative 基底。

## 17. README、旧文档与当前代码的差异速查

| 文档/名称容易让人误解的地方 | 本版本实际行为 |
|---|---|
| README 2024 checklist 仍大量未勾选 | 2024 data/MC JSON 和专用 GloParT 配置已经存在；存在不代表完成校准 |
| README 提到通用 `triggers.yaml`、`mutag_calibration.yaml` | 主线实际加载 `triggers_run3.yaml` 和 HHbbgg/HHbbtt 专用参数 |
| 旧 `DATACARD_README.md` 写默认 fit msoftdrop | 当前默认拟合 SV-logmass × τ21 投影 |
| 旧文档给 10% light、15% c、PU lnN | 当前 light/c 均 20%，PU 是 shape；lumi 按时期 YAML |
| README 单 WP fit 用 r | 当前 card 用 SF_b，当前 helper 冻结 Combine 的 r=1 |
| `scripts/fit/run_fit.sh` 看似可直接用 | 含旧 POI 名和 `l`，不应与当前 card 混用 |
| `sumcorrSVmass` 看似各 SV 质量的标量和 | 实际是 corrected SV 四动量和的不变质量 |
| SV 文件注释说 log 缺省为 −5 | 主 fit observable 的函数直接 log，没有这个保护 |
| 名为 leading/subleading | processor 截取当前集合前两个，μ-tag 前固定 position；排序依赖上游集合/校准设置 |
| 有 map 的 statUp/statDown | 主线 histogram filling 只使用 map nominal，未自动接入 map-stat nuisance |
| 有 prescale JSON 文件 | 默认权重仍读常数 YAML；不是精确 OR exposure |
| `merge-outputs` 看似仅相加 | 当前安装会自动找 configurator 并调用 postprocess；应防止已经归一化的输出再次缩放 |
| `FitDiagnostics completed successfully` | 只表示进程返回码；不是 covariance/identifiability/closure 验收 |
| `autoMCStats ... 0 ...` | include-signal 选项不是“完全忽略 b 的 MC 统计” |
| 图脚本返回某个缺失系统学为 0 | 缺少输入不等于物理不确定度为零 |
| 多 WP 的 Loose-pass | 是 exclusive slice B，不是全部 loose 累积通过样本 |
| simultaneous 命令没有 `--reweight` | 当前默认不生成 residual-reweight 变体 |

这些是本次阅读得到的文档解释和适用限制。本轮没有为了让旧说明一致而修改默认分析代码。

## 18. 与你自己的 ttHcc 工作有什么关系

| 内容 | 本文的默认 Xbb 流程 | 你的 ttHcc 校准方向 |
|---|---|---|
| 待校准选择 | 单个 Xbb discriminator 与阈值 | Pepper 实际的二维 Higgs/flavor 判别与 bb/cc/fail 边界 |
| 参考样本 | BTagMu、μ-tagged AK8 | 可以借用这一 proxy，但要冻结你的真实分母 |
| fit process | b+bb、c+cc、light | 必须保留原始五类，验证合并与可识别性 |
| AK8 ID | 默认 tight | 需要匹配并验证 tightlepveto 差异 |
| 候选规则 | 当前集合前两个，μ-tag 前定 position | 要对应 Pepper tagging 前的候选及 TargetFatJet 排序 |
| light SF | 默认 Xbb helper 冻结为 1 | 不可无条件继承 |
| 质量/τ21 | 默认 HH 参考区间 | 需要与你的目标定义对应并验证迁移 |
| 事件应用 | 默认脚本主要输出 per-jet SF 汇总 | 还需多候选事件、效率和协方差的独立应用接口 |

原理和许多代码组件可复用，但默认 SF_b 不是纯 bb SF、默认 SF_c 不是纯 cc SF，μ-tagged QCD 中的结果也不是自动对全部 ttH signal 成立。

当前专用工作在 `mutag_calib/tthcc/`、`ttHcc_followup/`；2026-11-03 精简时已合并并删除旧 `ttHcc_prototype/`。它们不是 README 默认主线的一部分。此前 [ttHcc 后续报告](../../ttHcc_followup/runs/20261029T162323Z/final_report.md) 记录的正式适用状态仍以其证据和验收为准，本文没有产生新 SF，也没有把任何权重接入 Pepper。

## 19. 推荐的源码阅读顺序与术语表

第一次阅读可以按以下顺序，每次只回答一个问题：

1. `fit_templates_HHbbgg.py`：到底选了哪些 dataset、processor、YAML？
2. `object_preselection.yaml` 与 `lib/leptons.py`：一个 μ、一个 AK8 如何成为 good object？
3. `fatjet_base.py` → `mutag_processor.py` → `mutag_oneMuAK8_processor.py`：继承层中按什么顺序改变集合？
4. `custom/functions.py`：pT、mass、WP 的等号归哪边？truth 五类如何分？
5. `lib/sv.py`：输入的 SV 字段如何变成最终 fit observable？
6. `ptreweighting_run3.py` → `compute_3d_reweighting.py`：map 从哪个区域、哪些加权样本推导？
7. `create_datacards.py`：为什么把五类合成三类，τ21 如何扫描，哪些 shape variations 真实存在？
8. `datacard_mutag.py`：写出 P′=SF·P、F′=F+(1−SF)P，然后对照生成 card。
9. `fit_diagnostics.py` → `extract_fit_results.py`：到底放开/冻结哪些参数，提取的误差来自什么？
10. `make_SFs_plots.py`：外部系统学需要哪些实际拟合结果，是否有缺失输入被当成 0？

| 术语 | 在本项目中的具体含义 |
|---|---|
| NanoAOD | 输入 ROOT Events 及相关 metadata 的数据格式 |
| AK8 / FatJet | 半径参数 0.8 的大半径喷注集合 |
| PV / SV | 主顶点 / 次级顶点 |
| μ-tag | jet 内至少一个满足 tight、pT/eta、反隔离条件的 μ |
| skim | 对原始事件的第一层宽松筛选 |
| preselection | 构建 good objects 后的事件筛选 |
| category | pT、mass、tagger 等条件的组合；可为逐 jet mask |
| truth flavor | 仅 MC 可用的重强子/味道标签 |
| template | 某个过程、区域、变化下的加权直方图 |
| sumw / sumw2 | 权重和 / 权重平方和 |
| flow | 普通直方图范围外的 underflow/overflow |
| WP | 把连续 score 转为所测选择的阈值或窗口 |
| SF | 相同分母与选择下，data efficiency / MC efficiency |
| nuisance | 表达系统学或统计约束的模型参数 |
| POI | 希望从拟合推断的参数，例如 SF_b |
| Asimov | 根据模型期望构造的无统计波动伪数据，用于回收检查 |
| proxy sample | 便于测量的控制样本；适用于信号需要额外迁移依据 |

### 本报告核查范围

已实际完成：读取默认配置和关键调用链、读取六份 Run 3 文件清单、提取完整样本附录、记录源码哈希、运行 7 项人工数组断言、检查文档中的文件链接和 shell 语法。

未在本轮执行：全量文件可用性查询、截面/触发曝光物理认证、NanoAOD 生产、默认数据拟合、默认流程 Asimov/注入和信号迁移验证。本文对这些步骤给出的是源码行为和操作说明，不将它们记为已完成测量。
