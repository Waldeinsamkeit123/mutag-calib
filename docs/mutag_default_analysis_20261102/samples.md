# 默认分析样本清单附录

生成日期：2026-11-02。由六份 `datasets/*run3_redirector.json` 逐项读取，共 179 个 dataset 条目。

这些是仓库登记的输入，不代表本轮实际处理过这些事件；`nevents` 是 JSON metadata 的原值，`xsec` 仅是代码采用的数值（单位按框架为 pb），没有在本轮重新做物理认证。一个 dataset 条目可能合并多个 DAS processing 版本。

README HHbbgg 主配置选择 2022/2023 四个时期；2024 列在末尾供专用 GloParT 配置对照。可机读信息、输入 JSON 哈希、代表 ROOT URL 见 [sources_and_samples.json](sources_and_samples.json)。

## 2022_preEE

### DATA_BTagMu

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `DATA_BTagMu_2022_preEE_EraC` | — | 48 | 37356911 |
| `DATA_BTagMu_2022_preEE_EraD` | — | 40 | 20095209 |

精确 DAS 名称：

- **DATA_BTagMu_2022_preEE_EraC**（来源 `datasets/DATA_BTagMu_run3_redirector.json`）
  - `/BTagMu/Run2022C-22Sep2023-v1/NANOAOD`
- **DATA_BTagMu_2022_preEE_EraD**（来源 `datasets/DATA_BTagMu_run3_redirector.json`）
  - `/BTagMu/Run2022D-22Sep2023-v1/NANOAOD`

### QCD_MuEnriched

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `QCD_PT-1000_MuEnrichedPt5_Pt-1000_2022_preEE` | 1.323 | 64 | 13705539 |
| `QCD_PT-120to170_MuEnrichedPt5_Pt-120to170_2022_preEE` | 22980.0 | 88 | 18555616 |
| `QCD_PT-170to300_MuEnrichedPt5_Pt-170to300_2022_preEE` | 7763.0 | 193 | 36864921 |
| `QCD_PT-300to470_MuEnrichedPt5_Pt-300to470_2022_preEE` | 699.1 | 64 | 30226277 |
| `QCD_PT-470to600_MuEnrichedPt5_Pt-470to600_2022_preEE` | 68.24 | 58 | 18567007 |
| `QCD_PT-600to800_MuEnrichedPt5_Pt-600to800_2022_preEE` | 21.37 | 107 | 19723745 |
| `QCD_PT-800to1000_MuEnrichedPt5_Pt-800to1000_2022_preEE` | 3.913 | 86 | 39316355 |

精确 DAS 名称：

- **QCD_PT-1000_MuEnrichedPt5_Pt-1000_2022_preEE**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-1000_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **QCD_PT-120to170_MuEnrichedPt5_Pt-120to170_2022_preEE**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-120to170_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **QCD_PT-170to300_MuEnrichedPt5_Pt-170to300_2022_preEE**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-170to300_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **QCD_PT-300to470_MuEnrichedPt5_Pt-300to470_2022_preEE**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-300to470_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **QCD_PT-470to600_MuEnrichedPt5_Pt-470to600_2022_preEE**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-470to600_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **QCD_PT-600to800_MuEnrichedPt5_Pt-600to800_2022_preEE**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-600to800_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **QCD_PT-800to1000_MuEnrichedPt5_Pt-800to1000_2022_preEE**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-800to1000_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`

### QCD_Madgraph

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `QCD-4Jets_HT-1000to1200_1000to1200_2022_preEE` | 883.7 | 67 | 20642169 |
| `QCD-4Jets_HT-1200to1500_1200to1500_2022_preEE` | 383.5 | 135 | 21112774 |
| `QCD-4Jets_HT-1500to2000_1500to2000_2022_preEE` | 125.2 | 88 | 21191630 |
| `QCD-4Jets_HT-2000_2000_2022_preEE` | 26.49 | 110 | 18132719 |
| `QCD-4Jets_HT-200to400_200to400_2022_preEE` | 1961000.0 | 113 | 20642715 |
| `QCD-4Jets_HT-400to600_400to600_2022_preEE` | 95620.0 | 99 | 19602817 |
| `QCD-4Jets_HT-600to800_600to800_2022_preEE` | 13540.0 | 118 | 19028458 |
| `QCD-4Jets_HT-800to1000_800to1000_2022_preEE` | 3033.0 | 105 | 21602068 |

精确 DAS 名称：

- **QCD-4Jets_HT-1000to1200_1000to1200_2022_preEE**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-1000to1200_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **QCD-4Jets_HT-1200to1500_1200to1500_2022_preEE**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-1200to1500_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **QCD-4Jets_HT-1500to2000_1500to2000_2022_preEE**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-1500to2000_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **QCD-4Jets_HT-2000_2000_2022_preEE**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-2000_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **QCD-4Jets_HT-200to400_200to400_2022_preEE**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-200to400_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **QCD-4Jets_HT-400to600_400to600_2022_preEE**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-400to600_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **QCD-4Jets_HT-600to800_600to800_2022_preEE**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-600to800_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **QCD-4Jets_HT-800to1000_800to1000_2022_preEE**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-800to1000_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`

### VJets

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `Wto2Q-3Jets_HT-200to400_2022_preEE` | 2723.0 | 20 | 677535 |
| `Wto2Q-3Jets_HT-400to600_2022_preEE` | 299.8 | 23 | 734917 |
| `Wto2Q-3Jets_HT-600to800_2022_preEE` | 63.9 | 24 | 692252 |
| `Wto2Q-3Jets_HT-800_2022_preEE` | 31.9 | 21 | 670274 |
| `Zto2Q-4Jets_HT-200to400_2022_preEE` | 1082.0 | 41 | 1935541 |
| `Zto2Q-4Jets_HT-400to600_2022_preEE` | 124.1 | 24 | 1776250 |
| `Zto2Q-4Jets_HT-600to800_2022_preEE` | 27.28 | 29 | 1978902 |
| `Zto2Q-4Jets_HT-800_2022_preEE` | 14.57 | 25 | 1971573 |

精确 DAS 名称：

- **Wto2Q-3Jets_HT-200to400_2022_preEE**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Wto2Q-3Jets_HT-200to400_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **Wto2Q-3Jets_HT-400to600_2022_preEE**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Wto2Q-3Jets_HT-400to600_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **Wto2Q-3Jets_HT-600to800_2022_preEE**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Wto2Q-3Jets_HT-600to800_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **Wto2Q-3Jets_HT-800_2022_preEE**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Wto2Q-3Jets_HT-800_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **Zto2Q-4Jets_HT-200to400_2022_preEE**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Zto2Q-4Jets_HT-200to400_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **Zto2Q-4Jets_HT-400to600_2022_preEE**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Zto2Q-4Jets_HT-400to600_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **Zto2Q-4Jets_HT-600to800_2022_preEE**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Zto2Q-4Jets_HT-600to800_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **Zto2Q-4Jets_HT-800_2022_preEE**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Zto2Q-4Jets_HT-800_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`

### TTto4Q

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `TTto4Q_2022_preEE` | 419.69 | 114 | 53605620 |

精确 DAS 名称：

- **TTto4Q_2022_preEE**（来源 `datasets/MC_TTto4Q_run3_redirector.json`）
  - `/TTto4Q_TuneCP5_13p6TeV_powheg-pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`

### SingleTop

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `TBbarQ_2022_preEE` | 123.8 | 43 | 2973675 |
| `TBbartoLplusNuBbar_2022_preEE` | 2.278 | 26 | 1271280 |
| `TWminusto4Q_2022_preEE` | 19.971 | 48 | 3883455 |
| `TWminustoLNu2Q_2022_preEE` | 19.303 | 64 | 4643600 |
| `TbarBQ_2022_preEE` | 75.47 | 35 | 1433215 |
| `TbarBtoLminusNuB_2022_preEE` | 1.43 | 27 | 785520 |
| `TbarWplusto4Q_2022_preEE` | 19.971 | 24 | 3762952 |
| `TbarWplustoLNu2Q_2022_preEE` | 19.303 | 49 | 4366467 |

精确 DAS 名称：

- **TBbarQ_2022_preEE**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TBbarQ_t-channel_4FS_TuneCP5_13p6TeV_powheg-madspin-pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **TBbartoLplusNuBbar_2022_preEE**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TBbartoLplusNuBbar-s-channel-4FS_TuneCP5_13p6TeV_amcatnlo-pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **TWminusto4Q_2022_preEE**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TWminusto4Q_TuneCP5_13p6TeV_powheg-pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **TWminustoLNu2Q_2022_preEE**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TWminustoLNu2Q_TuneCP5_13p6TeV_powheg-pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **TbarBQ_2022_preEE**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TbarBQ_t-channel_4FS_TuneCP5_13p6TeV_powheg-madspin-pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **TbarBtoLminusNuB_2022_preEE**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TbarBtoLminusNuB-s-channel-4FS_TuneCP5_13p6TeV_amcatnlo-pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **TbarWplusto4Q_2022_preEE**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TbarWplusto4Q_TuneCP5_13p6TeV_powheg-pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`
- **TbarWplustoLNu2Q_2022_preEE**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TbarWplustoLNu2Q_TuneCP5_13p6TeV_powheg-pythia8/Run3Summer22NanoAODv12-130X_mcRun3_2022_realistic_v5-v2/NANOAODSIM`

## 2022_postEE

### DATA_BTagMu

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `DATA_BTagMu_2022_postEE_EraE` | — | 88 | 39283216 |
| `DATA_BTagMu_2022_postEE_EraF` | — | 109 | 107167407 |
| `DATA_BTagMu_2022_postEE_EraG` | — | 21 | 13454220 |

精确 DAS 名称：

- **DATA_BTagMu_2022_postEE_EraE**（来源 `datasets/DATA_BTagMu_run3_redirector.json`）
  - `/BTagMu/Run2022E-22Sep2023-v1/NANOAOD`
- **DATA_BTagMu_2022_postEE_EraF**（来源 `datasets/DATA_BTagMu_run3_redirector.json`）
  - `/BTagMu/Run2022F-22Sep2023-v2/NANOAOD`
- **DATA_BTagMu_2022_postEE_EraG**（来源 `datasets/DATA_BTagMu_run3_redirector.json`）
  - `/BTagMu/Run2022G-22Sep2023-v1/NANOAOD`

### QCD_MuEnriched

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `QCD_PT-1000_MuEnrichedPt5_Pt-1000_2022_postEE` | 1.323 | 129 | 45523614 |
| `QCD_PT-120to170_MuEnrichedPt5_Pt-120to170_2022_postEE` | 22980.0 | 171 | 71463810 |
| `QCD_PT-170to300_MuEnrichedPt5_Pt-170to300_2022_postEE` | 7763.0 | 264 | 109991815 |
| `QCD_PT-300to470_MuEnrichedPt5_Pt-300to470_2022_postEE` | 699.1 | 300 | 104186366 |
| `QCD_PT-470to600_MuEnrichedPt5_Pt-470to600_2022_postEE` | 68.24 | 222 | 71895522 |
| `QCD_PT-600to800_MuEnrichedPt5_Pt-600to800_2022_postEE` | 21.37 | 150 | 72668622 |
| `QCD_PT-800to1000_MuEnrichedPt5_Pt-800to1000_2022_postEE` | 3.913 | 375 | 132056316 |

精确 DAS 名称：

- **QCD_PT-1000_MuEnrichedPt5_Pt-1000_2022_postEE**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-1000_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **QCD_PT-120to170_MuEnrichedPt5_Pt-120to170_2022_postEE**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-120to170_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **QCD_PT-170to300_MuEnrichedPt5_Pt-170to300_2022_postEE**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-170to300_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **QCD_PT-300to470_MuEnrichedPt5_Pt-300to470_2022_postEE**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-300to470_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **QCD_PT-470to600_MuEnrichedPt5_Pt-470to600_2022_postEE**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-470to600_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **QCD_PT-600to800_MuEnrichedPt5_Pt-600to800_2022_postEE**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-600to800_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **QCD_PT-800to1000_MuEnrichedPt5_Pt-800to1000_2022_postEE**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-800to1000_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`

### QCD_Madgraph

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `QCD-4Jets_HT-1000to1200_1000to1200_2022_postEE` | 883.7 | 227 | 70854616 |
| `QCD-4Jets_HT-1200to1500_1200to1500_2022_postEE` | 383.5 | 231 | 70804499 |
| `QCD-4Jets_HT-1500to2000_1500to2000_2022_postEE` | 125.2 | 189 | 63307771 |
| `QCD-4Jets_HT-2000_2000_2022_postEE` | 26.49 | 191 | 65102938 |
| `QCD-4Jets_HT-200to400_200to400_2022_postEE` | 1961000.0 | 152 | 70275585 |
| `QCD-4Jets_HT-400to600_400to600_2022_postEE` | 95620.0 | 175 | 68707093 |
| `QCD-4Jets_HT-600to800_600to800_2022_postEE` | 13540.0 | 176 | 63298004 |
| `QCD-4Jets_HT-800to1000_800to1000_2022_postEE` | 3033.0 | 201 | 66615474 |

精确 DAS 名称：

- **QCD-4Jets_HT-1000to1200_1000to1200_2022_postEE**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-1000to1200_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **QCD-4Jets_HT-1200to1500_1200to1500_2022_postEE**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-1200to1500_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **QCD-4Jets_HT-1500to2000_1500to2000_2022_postEE**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-1500to2000_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **QCD-4Jets_HT-2000_2000_2022_postEE**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-2000_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **QCD-4Jets_HT-200to400_200to400_2022_postEE**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-200to400_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **QCD-4Jets_HT-400to600_400to600_2022_postEE**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-400to600_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **QCD-4Jets_HT-600to800_600to800_2022_postEE**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-600to800_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **QCD-4Jets_HT-800to1000_800to1000_2022_postEE**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-800to1000_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`

### VJets

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `Wto2Q-3Jets_HT-200to400_2022_postEE` | 2723.0 | 26 | 667305 |
| `Wto2Q-3Jets_HT-400to600_2022_postEE` | 299.8 | 29 | 726890 |
| `Wto2Q-3Jets_HT-600to800_2022_postEE` | 63.9 | 25 | 750515 |
| `Wto2Q-3Jets_HT-800_2022_postEE` | 31.9 | 21 | 674707 |
| `Zto2Q-4Jets_HT-200to400_2022_postEE` | 1082.0 | 34 | 6783055 |
| `Zto2Q-4Jets_HT-400to600_2022_postEE` | 124.1 | 37 | 6552239 |
| `Zto2Q-4Jets_HT-600to800_2022_postEE` | 27.28 | 33 | 6821485 |
| `Zto2Q-4Jets_HT-800_2022_postEE` | 14.57 | 36 | 6986121 |

精确 DAS 名称：

- **Wto2Q-3Jets_HT-200to400_2022_postEE**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Wto2Q-3Jets_HT-200to400_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **Wto2Q-3Jets_HT-400to600_2022_postEE**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Wto2Q-3Jets_HT-400to600_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **Wto2Q-3Jets_HT-600to800_2022_postEE**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Wto2Q-3Jets_HT-600to800_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **Wto2Q-3Jets_HT-800_2022_postEE**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Wto2Q-3Jets_HT-800_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **Zto2Q-4Jets_HT-200to400_2022_postEE**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Zto2Q-4Jets_HT-200to400_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **Zto2Q-4Jets_HT-400to600_2022_postEE**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Zto2Q-4Jets_HT-400to600_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **Zto2Q-4Jets_HT-600to800_2022_postEE**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Zto2Q-4Jets_HT-600to800_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **Zto2Q-4Jets_HT-800_2022_postEE**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Zto2Q-4Jets_HT-800_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`

### TTto4Q

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `TTto4Q_2022_postEE` | 419.69 | 294 | 179069201 |

精确 DAS 名称：

- **TTto4Q_2022_postEE**（来源 `datasets/MC_TTto4Q_run3_redirector.json`）
  - `/TTto4Q_TuneCP5_13p6TeV_powheg-pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`

### SingleTop

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `TBbarQ_2022_postEE` | 123.8 | 104 | 10153433 |
| `TBbartoLplusNuBbar_2022_postEE` | 2.278 | 28 | 4363850 |
| `TWminusto4Q_2022_postEE` | 19.971 | 61 | 13460118 |
| `TWminustoLNu2Q_2022_postEE` | 19.303 | 63 | 16666206 |
| `TbarBQ_2022_postEE` | 75.47 | 46 | 5206568 |
| `TbarBtoLminusNuB_2022_postEE` | 1.43 | 23 | 2762668 |
| `TbarWplusto4Q_2022_postEE` | 19.971 | 90 | 13575300 |
| `TbarWplustoLNu2Q_2022_postEE` | 19.303 | 65 | 16485994 |

精确 DAS 名称：

- **TBbarQ_2022_postEE**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TBbarQ_t-channel_4FS_TuneCP5_13p6TeV_powheg-madspin-pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **TBbartoLplusNuBbar_2022_postEE**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TBbartoLplusNuBbar-s-channel-4FS_TuneCP5_13p6TeV_amcatnlo-pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **TWminusto4Q_2022_postEE**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TWminusto4Q_TuneCP5_13p6TeV_powheg-pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **TWminustoLNu2Q_2022_postEE**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TWminustoLNu2Q_TuneCP5_13p6TeV_powheg-pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **TbarBQ_2022_postEE**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TbarBQ_t-channel_4FS_TuneCP5_13p6TeV_powheg-madspin-pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **TbarBtoLminusNuB_2022_postEE**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TbarBtoLminusNuB-s-channel-4FS_TuneCP5_13p6TeV_amcatnlo-pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **TbarWplusto4Q_2022_postEE**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TbarWplusto4Q_TuneCP5_13p6TeV_powheg-pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`
- **TbarWplustoLNu2Q_2022_postEE**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TbarWplustoLNu2Q_TuneCP5_13p6TeV_powheg-pythia8/Run3Summer22EENanoAODv12-130X_mcRun3_2022_realistic_postEE_v6-v2/NANOAODSIM`

## 2023_preBPix

### DATA_BTagMu

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `DATA_BTagMu_2023_preBPix_EraCv1` | — | 37 | 16482933 |
| `DATA_BTagMu_2023_preBPix_EraCv2` | — | 16 | 4859673 |
| `DATA_BTagMu_2023_preBPix_EraCv3` | — | 18 | 6001268 |
| `DATA_BTagMu_2023_preBPix_EraCv4` | — | 70 | 42692227 |

精确 DAS 名称：

- **DATA_BTagMu_2023_preBPix_EraCv1**（来源 `datasets/DATA_BTagMu_run3_redirector.json`）
  - `/BTagMu/Run2023C-22Sep2023_v1-v1/NANOAOD`
- **DATA_BTagMu_2023_preBPix_EraCv2**（来源 `datasets/DATA_BTagMu_run3_redirector.json`）
  - `/BTagMu/Run2023C-22Sep2023_v2-v1/NANOAOD`
- **DATA_BTagMu_2023_preBPix_EraCv3**（来源 `datasets/DATA_BTagMu_run3_redirector.json`）
  - `/BTagMu/Run2023C-22Sep2023_v3-v1/NANOAOD`
- **DATA_BTagMu_2023_preBPix_EraCv4**（来源 `datasets/DATA_BTagMu_run3_redirector.json`）
  - `/BTagMu/Run2023C-22Sep2023_v4-v1/NANOAOD`

### QCD_MuEnriched

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `QCD_PT-1000_MuEnrichedPt5_Pt-1000_2023_preBPix` | 1.323 | 162 | 31590388 |
| `QCD_PT-120to170_MuEnrichedPt5_Pt-120to170_2023_preBPix` | 22980.0 | 171 | 44453475 |
| `QCD_PT-170to300_MuEnrichedPt5_Pt-170to300_2023_preBPix` | 7763.0 | 244 | 66085188 |
| `QCD_PT-300to470_MuEnrichedPt5_Pt-300to470_2023_preBPix` | 699.1 | 260 | 63027869 |
| `QCD_PT-470to600_MuEnrichedPt5_Pt-470to600_2023_preBPix` | 68.24 | 191 | 45774064 |
| `QCD_PT-600to800_MuEnrichedPt5_Pt-600to800_2023_preBPix` | 21.37 | 233 | 46077770 |
| `QCD_PT-800to1000_MuEnrichedPt5_Pt-800to1000_2023_preBPix` | 3.913 | 397 | 84055579 |

精确 DAS 名称：

- **QCD_PT-1000_MuEnrichedPt5_Pt-1000_2023_preBPix**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-1000_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v14-v2/NANOAODSIM`
- **QCD_PT-120to170_MuEnrichedPt5_Pt-120to170_2023_preBPix**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-120to170_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v14-v2/NANOAODSIM`
- **QCD_PT-170to300_MuEnrichedPt5_Pt-170to300_2023_preBPix**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-170to300_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v14-v2/NANOAODSIM`
- **QCD_PT-300to470_MuEnrichedPt5_Pt-300to470_2023_preBPix**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-300to470_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v14-v2/NANOAODSIM`
- **QCD_PT-470to600_MuEnrichedPt5_Pt-470to600_2023_preBPix**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-470to600_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v14-v2/NANOAODSIM`
- **QCD_PT-600to800_MuEnrichedPt5_Pt-600to800_2023_preBPix**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-600to800_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v14-v2/NANOAODSIM`
- **QCD_PT-800to1000_MuEnrichedPt5_Pt-800to1000_2023_preBPix**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-800to1000_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v14-v2/NANOAODSIM`

### QCD_Madgraph

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `QCD-4Jets_HT-1000to1200_1000to1200_2023_preBPix` | 883.7 | 228 | 32193981 |
| `QCD-4Jets_HT-1200to1500_1200to1500_2023_preBPix` | 383.5 | 354 | 40348927 |
| `QCD-4Jets_HT-1500to2000_1500to2000_2023_preBPix` | 125.2 | 273 | 39490287 |
| `QCD-4Jets_HT-2000_2000_2023_preBPix` | 26.49 | 320 | 42353820 |
| `QCD-4Jets_HT-200to400_200to400_2023_preBPix` | 1961000.0 | 173 | 37041533 |
| `QCD-4Jets_HT-400to600_400to600_2023_preBPix` | 95620.0 | 270 | 36483071 |
| `QCD-4Jets_HT-600to800_600to800_2023_preBPix` | 13540.0 | 199 | 34513335 |
| `QCD-4Jets_HT-800to1000_800to1000_2023_preBPix` | 3033.0 | 218 | 37794527 |

精确 DAS 名称：

- **QCD-4Jets_HT-1000to1200_1000to1200_2023_preBPix**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-1000to1200_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v14-v2/NANOAODSIM`
- **QCD-4Jets_HT-1200to1500_1200to1500_2023_preBPix**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-1200to1500_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v14-v2/NANOAODSIM`
- **QCD-4Jets_HT-1500to2000_1500to2000_2023_preBPix**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-1500to2000_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v14-v3/NANOAODSIM`
- **QCD-4Jets_HT-2000_2000_2023_preBPix**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-2000_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v14-v2/NANOAODSIM`
- **QCD-4Jets_HT-200to400_200to400_2023_preBPix**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-200to400_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v14-v2/NANOAODSIM`
- **QCD-4Jets_HT-400to600_400to600_2023_preBPix**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-400to600_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v14-v3/NANOAODSIM`
- **QCD-4Jets_HT-600to800_600to800_2023_preBPix**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-600to800_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v14-v2/NANOAODSIM`
- **QCD-4Jets_HT-800to1000_800to1000_2023_preBPix**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-800to1000_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v14-v2/NANOAODSIM`

### VJets

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `Wto2Q-3Jets_HT-200to400_2023_preBPix` | 2723.0 | 9 | 409598 |
| `Wto2Q-3Jets_HT-400to600_2023_preBPix` | 299.8 | 13 | 422225 |
| `Wto2Q-3Jets_HT-600to800_2023_preBPix` | 63.9 | 5 | 423180 |
| `Wto2Q-3Jets_HT-800_2023_preBPix` | 31.9 | 17 | 447311 |
| `Zto2Q-4Jets_HT-200to400_2023_preBPix` | 1082.0 | 70 | 4273017 |
| `Zto2Q-4Jets_HT-400to600_2023_preBPix` | 124.1 | 53 | 3873904 |
| `Zto2Q-4Jets_HT-600to800_2023_preBPix` | 27.28 | 39 | 4111998 |
| `Zto2Q-4Jets_HT-800_2023_preBPix` | 14.57 | 75 | 4069506 |

精确 DAS 名称：

- **Wto2Q-3Jets_HT-200to400_2023_preBPix**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Wto2Q-3Jets_HT-200to400_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v14-v2/NANOAODSIM`
- **Wto2Q-3Jets_HT-400to600_2023_preBPix**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Wto2Q-3Jets_HT-400to600_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v14-v2/NANOAODSIM`
- **Wto2Q-3Jets_HT-600to800_2023_preBPix**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Wto2Q-3Jets_HT-600to800_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v14-v2/NANOAODSIM`
- **Wto2Q-3Jets_HT-800_2023_preBPix**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Wto2Q-3Jets_HT-800_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v14-v2/NANOAODSIM`
- **Zto2Q-4Jets_HT-200to400_2023_preBPix**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Zto2Q-4Jets_HT-200to400_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v14-v1/NANOAODSIM`
- **Zto2Q-4Jets_HT-400to600_2023_preBPix**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Zto2Q-4Jets_HT-400to600_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v14-v1/NANOAODSIM`
- **Zto2Q-4Jets_HT-600to800_2023_preBPix**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Zto2Q-4Jets_HT-600to800_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v14-v1/NANOAODSIM`
- **Zto2Q-4Jets_HT-800_2023_preBPix**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Zto2Q-4Jets_HT-800_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v14-v1/NANOAODSIM`

### TTto4Q

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `TTto4Q_2023_preBPix` | 419.69 | 467 | 104393000 |

精确 DAS 名称：

- **TTto4Q_2023_preBPix**（来源 `datasets/MC_TTto4Q_run3_redirector.json`）
  - `/TTto4Q_TuneCP5_13p6TeV_powheg-pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v14-v2/NANOAODSIM`

### SingleTop

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `TBbarQ_2023_preBPix` | 123.8 | 92 | 5786000 |
| `TBbartoLplusNuBbar_2023_preBPix` | 2.278 | 49 | 2596000 |
| `TWminusto4Q_2023_preBPix` | 19.971 | 44 | 7922000 |
| `TWminustoLNu2Q_2023_preBPix` | 19.303 | 99 | 9650268 |
| `TbarBQ_2023_preBPix` | 75.47 | 61 | 2878000 |
| `TbarBtoLminusNuB_2023_preBPix` | 1.43 | 41 | 1600000 |
| `TbarWplusto4Q_2023_preBPix` | 19.971 | 51 | 7841000 |
| `TbarWplustoLNu2Q_2023_preBPix` | 19.303 | 56 | 9550671 |

精确 DAS 名称：

- **TBbarQ_2023_preBPix**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TBbarQ_t-channel_4FS_TuneCP5_13p6TeV_powheg-madspin-pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v15-v2/NANOAODSIM`
- **TBbartoLplusNuBbar_2023_preBPix**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TBbartoLplusNuBbar-s-channel-4FS_TuneCP5_13p6TeV_amcatnlo-pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v15-v2/NANOAODSIM`
- **TWminusto4Q_2023_preBPix**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TWminusto4Q_TuneCP5_13p6TeV_powheg-pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v14-v2/NANOAODSIM`
- **TWminustoLNu2Q_2023_preBPix**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TWminustoLNu2Q_TuneCP5_13p6TeV_powheg-pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v14-v2/NANOAODSIM`
- **TbarBQ_2023_preBPix**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TbarBQ_t-channel_4FS_TuneCP5_13p6TeV_powheg-madspin-pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v15-v2/NANOAODSIM`
- **TbarBtoLminusNuB_2023_preBPix**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TbarBtoLminusNuB-s-channel-4FS_TuneCP5_13p6TeV_amcatnlo-pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v15-v2/NANOAODSIM`
- **TbarWplusto4Q_2023_preBPix**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TbarWplusto4Q_TuneCP5_13p6TeV_powheg-pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v15-v4/NANOAODSIM`
- **TbarWplustoLNu2Q_2023_preBPix**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TbarWplustoLNu2Q_TuneCP5_13p6TeV_powheg-pythia8/Run3Summer23NanoAODv12-130X_mcRun3_2023_realistic_v15-v6/NANOAODSIM`

## 2023_postBPix

### DATA_BTagMu

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `DATA_BTagMu_2023_postBPix_EraD` | — | 66 | 35913727 |

精确 DAS 名称：

- **DATA_BTagMu_2023_postBPix_EraD**（来源 `datasets/DATA_BTagMu_run3_redirector.json`）
  - `/BTagMu/Run2023D-22Sep2023_v1-v1/NANOAOD`
  - `/BTagMu/Run2023D-22Sep2023_v2-v1/NANOAOD`

### QCD_MuEnriched

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `QCD_PT-1000_MuEnrichedPt5_Pt-1000_2023_postBPix` | 1.323 | 82 | 15340005 |
| `QCD_PT-120to170_MuEnrichedPt5_Pt-120to170_2023_postBPix` | 22980.0 | 85 | 22380325 |
| `QCD_PT-170to300_MuEnrichedPt5_Pt-170to300_2023_postBPix` | 7763.0 | 125 | 33223105 |
| `QCD_PT-300to470_MuEnrichedPt5_Pt-300to470_2023_postBPix` | 699.1 | 122 | 31622567 |
| `QCD_PT-470to600_MuEnrichedPt5_Pt-470to600_2023_postBPix` | 68.24 | 89 | 23080052 |
| `QCD_PT-600to800_MuEnrichedPt5_Pt-600to800_2023_postBPix` | 21.37 | 113 | 22886334 |
| `QCD_PT-800to1000_MuEnrichedPt5_Pt-800to1000_2023_postBPix` | 3.913 | 195 | 41077955 |

精确 DAS 名称：

- **QCD_PT-1000_MuEnrichedPt5_Pt-1000_2023_postBPix**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-1000_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v2-v2/NANOAODSIM`
- **QCD_PT-120to170_MuEnrichedPt5_Pt-120to170_2023_postBPix**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-120to170_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v2-v2/NANOAODSIM`
- **QCD_PT-170to300_MuEnrichedPt5_Pt-170to300_2023_postBPix**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-170to300_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v2-v2/NANOAODSIM`
- **QCD_PT-300to470_MuEnrichedPt5_Pt-300to470_2023_postBPix**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-300to470_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v2-v2/NANOAODSIM`
- **QCD_PT-470to600_MuEnrichedPt5_Pt-470to600_2023_postBPix**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-470to600_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v2-v2/NANOAODSIM`
- **QCD_PT-600to800_MuEnrichedPt5_Pt-600to800_2023_postBPix**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-600to800_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v2-v2/NANOAODSIM`
- **QCD_PT-800to1000_MuEnrichedPt5_Pt-800to1000_2023_postBPix**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_PT-800to1000_MuEnrichedPt5_TuneCP5_13p6TeV_pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v2-v2/NANOAODSIM`

### QCD_Madgraph

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `QCD-4Jets_HT-1000to1200_1000to1200_2023_postBPix` | 883.7 | 158 | 18270279 |
| `QCD-4Jets_HT-1200to1500_1200to1500_2023_postBPix` | 383.5 | 164 | 18878616 |
| `QCD-4Jets_HT-1500to2000_1500to2000_2023_postBPix` | 125.2 | 185 | 17117867 |
| `QCD-4Jets_HT-2000_2000_2023_postBPix` | 26.49 | 201 | 20420289 |
| `QCD-4Jets_HT-200to400_200to400_2023_postBPix` | 1961000.0 | 104 | 17128041 |
| `QCD-4Jets_HT-400to600_400to600_2023_postBPix` | 95620.0 | 149 | 20454226 |
| `QCD-4Jets_HT-600to800_600to800_2023_postBPix` | 13540.0 | 154 | 19666345 |
| `QCD-4Jets_HT-800to1000_800to1000_2023_postBPix` | 3033.0 | 177 | 17683808 |

精确 DAS 名称：

- **QCD-4Jets_HT-1000to1200_1000to1200_2023_postBPix**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-1000to1200_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v2-v4/NANOAODSIM`
- **QCD-4Jets_HT-1200to1500_1200to1500_2023_postBPix**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-1200to1500_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v2-v4/NANOAODSIM`
- **QCD-4Jets_HT-1500to2000_1500to2000_2023_postBPix**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-1500to2000_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v2-v3/NANOAODSIM`
- **QCD-4Jets_HT-2000_2000_2023_postBPix**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-2000_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v2-v4/NANOAODSIM`
- **QCD-4Jets_HT-200to400_200to400_2023_postBPix**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-200to400_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v2-v3/NANOAODSIM`
- **QCD-4Jets_HT-400to600_400to600_2023_postBPix**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-400to600_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v2-v4/NANOAODSIM`
- **QCD-4Jets_HT-600to800_600to800_2023_postBPix**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-600to800_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v2-v3/NANOAODSIM`
- **QCD-4Jets_HT-800to1000_800to1000_2023_postBPix**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_HT-800to1000_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v2-v4/NANOAODSIM`

### VJets

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `Wto2Q-3Jets_HT-200to400_2023_postBPix` | 2723.0 | 1 | 204391 |
| `Wto2Q-3Jets_HT-400to600_2023_postBPix` | 299.8 | 2 | 207684 |
| `Wto2Q-3Jets_HT-600to800_2023_postBPix` | 63.9 | 3 | 217770 |
| `Wto2Q-3Jets_HT-800_2023_postBPix` | 31.9 | 3 | 206624 |
| `Zto2Q-4Jets_HT-200to400_2023_postBPix` | 1082.0 | 9 | 1932616 |
| `Zto2Q-4Jets_HT-400to600_2023_postBPix` | 124.1 | 14 | 2129720 |
| `Zto2Q-4Jets_HT-600to800_2023_postBPix` | 27.28 | 10 | 2010595 |
| `Zto2Q-4Jets_HT-800_2023_postBPix` | 14.57 | 12 | 1866319 |

精确 DAS 名称：

- **Wto2Q-3Jets_HT-200to400_2023_postBPix**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Wto2Q-3Jets_HT-200to400_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v2-v2/NANOAODSIM`
- **Wto2Q-3Jets_HT-400to600_2023_postBPix**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Wto2Q-3Jets_HT-400to600_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v2-v2/NANOAODSIM`
- **Wto2Q-3Jets_HT-600to800_2023_postBPix**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Wto2Q-3Jets_HT-600to800_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v2-v2/NANOAODSIM`
- **Wto2Q-3Jets_HT-800_2023_postBPix**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Wto2Q-3Jets_HT-800_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v2-v2/NANOAODSIM`
- **Zto2Q-4Jets_HT-200to400_2023_postBPix**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Zto2Q-4Jets_HT-200to400_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v2-v1/NANOAODSIM`
- **Zto2Q-4Jets_HT-400to600_2023_postBPix**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Zto2Q-4Jets_HT-400to600_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v2-v2/NANOAODSIM`
- **Zto2Q-4Jets_HT-600to800_2023_postBPix**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Zto2Q-4Jets_HT-600to800_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v2-v1/NANOAODSIM`
- **Zto2Q-4Jets_HT-800_2023_postBPix**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Zto2Q-4Jets_HT-800_TuneCP5_13p6TeV_madgraphMLM-pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v2-v1/NANOAODSIM`

### TTto4Q

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `TTto4Q_2023_postBPix` | 419.69 | 429 | 53044000 |

精确 DAS 名称：

- **TTto4Q_2023_postBPix**（来源 `datasets/MC_TTto4Q_run3_redirector.json`）
  - `/TTto4Q_TuneCP5_13p6TeV_powheg-pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v2-v3/NANOAODSIM`

### SingleTop

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `TBbarQ_2023_postBPix` | 123.8 | 84 | 2954000 |
| `TBbartoLplusNuBbar_2023_postBPix` | 2.278 | 25 | 1276000 |
| `TWminusto4Q_2023_postBPix` | 19.971 | 29 | 3964000 |
| `TWminustoLNu2Q_2023_postBPix` | 19.303 | 42 | 4952467 |
| `TbarBQ_2023_postBPix` | 75.47 | 58 | 1488000 |
| `TbarBtoLminusNuB_2023_postBPix` | 1.43 | 21 | 788000 |
| `TbarWplusto4Q_2023_postBPix` | 19.971 | 37 | 3967000 |
| `TbarWplustoLNu2Q_2023_postBPix` | 19.303 | 41 | 5177861 |

精确 DAS 名称：

- **TBbarQ_2023_postBPix**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TBbarQ_t-channel_4FS_TuneCP5_13p6TeV_powheg-madspin-pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v6-v2/NANOAODSIM`
- **TBbartoLplusNuBbar_2023_postBPix**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TBbartoLplusNuBbar-s-channel-4FS_TuneCP5_13p6TeV_amcatnlo-pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v6-v2/NANOAODSIM`
- **TWminusto4Q_2023_postBPix**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TWminusto4Q_TuneCP5_13p6TeV_powheg-pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v2-v3/NANOAODSIM`
- **TWminustoLNu2Q_2023_postBPix**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TWminustoLNu2Q_TuneCP5_13p6TeV_powheg-pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v2-v3/NANOAODSIM`
- **TbarBQ_2023_postBPix**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TbarBQ_t-channel_4FS_TuneCP5_13p6TeV_powheg-madspin-pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v6-v2/NANOAODSIM`
- **TbarBtoLminusNuB_2023_postBPix**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TbarBtoLminusNuB-s-channel-4FS_TuneCP5_13p6TeV_amcatnlo-pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v6-v2/NANOAODSIM`
- **TbarWplusto4Q_2023_postBPix**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TbarWplusto4Q_TuneCP5_13p6TeV_powheg-pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v6-v2/NANOAODSIM`
- **TbarWplustoLNu2Q_2023_postBPix**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TbarWplustoLNu2Q_TuneCP5_13p6TeV_powheg-pythia8/Run3Summer23BPixNanoAODv12-130X_mcRun3_2023_realistic_postBPix_v6-v2/NANOAODSIM`

## 2024

### DATA_BTagMu

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `DATA_BTagMu_2024_EraC` | — | 75 | 25285130 |
| `DATA_BTagMu_2024_EraD` | — | 69 | 29391130 |
| `DATA_BTagMu_2024_EraE` | — | 65 | 41889779 |
| `DATA_BTagMu_2024_EraF` | — | 352 | 106901425 |
| `DATA_BTagMu_2024_EraG` | — | 523 | 152702533 |
| `DATA_BTagMu_2024_EraH` | — | 110 | 22490901 |
| `DATA_BTagMu_2024_EraI` | — | 132 | 23635408 |

精确 DAS 名称：

- **DATA_BTagMu_2024_EraC**（来源 `datasets/DATA_BTagMu_run3_redirector.json`）
  - `/BTagMu/Run2024C-MINIv6NANOv15-v1/NANOAOD`
- **DATA_BTagMu_2024_EraD**（来源 `datasets/DATA_BTagMu_run3_redirector.json`）
  - `/BTagMu/Run2024D-MINIv6NANOv15-v1/NANOAOD`
- **DATA_BTagMu_2024_EraE**（来源 `datasets/DATA_BTagMu_run3_redirector.json`）
  - `/BTagMu/Run2024E-MINIv6NANOv15-v1/NANOAOD`
- **DATA_BTagMu_2024_EraF**（来源 `datasets/DATA_BTagMu_run3_redirector.json`）
  - `/BTagMu/Run2024F-MINIv6NANOv15-v1/NANOAOD`
- **DATA_BTagMu_2024_EraG**（来源 `datasets/DATA_BTagMu_run3_redirector.json`）
  - `/BTagMu/Run2024G-MINIv6NANOv15-v1/NANOAOD`
- **DATA_BTagMu_2024_EraH**（来源 `datasets/DATA_BTagMu_run3_redirector.json`）
  - `/BTagMu/Run2024H-MINIv6NANOv15-v1/NANOAOD`
- **DATA_BTagMu_2024_EraI**（来源 `datasets/DATA_BTagMu_run3_redirector.json`）
  - `/BTagMu/Run2024I-MINIv6NANOv15-v1/NANOAOD`

### QCD_MuEnriched

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `QCD_PT-1000_MuEnrichedPt5_Pt-1000_2024` | 1.323 | 703 | 87267908 |
| `QCD_PT-120to170_MuEnrichedPt5_Pt-120to170_2024` | 22980.0 | 683 | 99977764 |
| `QCD_PT-170to300_MuEnrichedPt5_Pt-170to300_2024` | 7763.0 | 695 | 94354003 |
| `QCD_PT-300to470_MuEnrichedPt5_Pt-300to470_2024` | 699.1 | 591 | 79686379 |
| `QCD_PT-470to600_MuEnrichedPt5_Pt-470to600_2024` | 68.24 | 590 | 71842009 |
| `QCD_PT-600to800_MuEnrichedPt5_Pt-600to800_2024` | 21.37 | 764 | 85759452 |
| `QCD_PT-800to1000_MuEnrichedPt5_Pt-800to1000_2024` | 3.913 | 673 | 81633640 |

精确 DAS 名称：

- **QCD_PT-1000_MuEnrichedPt5_Pt-1000_2024**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_Bin-PT-1000_Fil-MuEnriched_TuneCP5_13p6TeV_pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **QCD_PT-120to170_MuEnrichedPt5_Pt-120to170_2024**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_Bin-PT-120to170_Fil-MuEnriched_TuneCP5_13p6TeV_pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **QCD_PT-170to300_MuEnrichedPt5_Pt-170to300_2024**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_Bin-PT-170to300_Fil-MuEnriched_TuneCP5_13p6TeV_pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **QCD_PT-300to470_MuEnrichedPt5_Pt-300to470_2024**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_Bin-PT-300to470_Fil-MuEnriched_TuneCP5_13p6TeV_pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **QCD_PT-470to600_MuEnrichedPt5_Pt-470to600_2024**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_Bin-PT-470to600_Fil-MuEnriched_TuneCP5_13p6TeV_pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **QCD_PT-600to800_MuEnrichedPt5_Pt-600to800_2024**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_Bin-PT-600to800_Fil-MuEnriched_TuneCP5_13p6TeV_pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **QCD_PT-800to1000_MuEnrichedPt5_Pt-800to1000_2024**（来源 `datasets/MC_QCD_MuEnriched_run3_redirector.json`）
  - `/QCD_Bin-PT-800to1000_Fil-MuEnriched_TuneCP5_13p6TeV_pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`

### QCD_Madgraph

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `QCD-4Jets_HT-1000to1200_1000to1200_2024` | 883.7 | 224 | 114436708 |
| `QCD-4Jets_HT-1200to1500_1200to1500_2024` | 383.5 | 230 | 107835822 |
| `QCD-4Jets_HT-1500to2000_1500to2000_2024` | 125.2 | 248 | 113208234 |
| `QCD-4Jets_HT-2000_2000_2024` | 26.49 | 221 | 91953615 |
| `QCD-4Jets_HT-200to400_200to400_2024` | 1961000.0 | 163 | 115255250 |
| `QCD-4Jets_HT-400to600_400to600_2024` | 95620.0 | 173 | 106725734 |
| `QCD-4Jets_HT-600to800_600to800_2024` | 13540.0 | 229 | 128235651 |
| `QCD-4Jets_HT-800to1000_800to1000_2024` | 3033.0 | 262 | 124956604 |

精确 DAS 名称：

- **QCD-4Jets_HT-1000to1200_1000to1200_2024**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_Bin-HT-1000to1200_TuneCP5_13p6TeV_madgraphMLM-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **QCD-4Jets_HT-1200to1500_1200to1500_2024**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_Bin-HT-1200to1500_TuneCP5_13p6TeV_madgraphMLM-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **QCD-4Jets_HT-1500to2000_1500to2000_2024**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_Bin-HT-1500to2000_TuneCP5_13p6TeV_madgraphMLM-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **QCD-4Jets_HT-2000_2000_2024**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_Bin-HT-2000_TuneCP5_13p6TeV_madgraphMLM-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **QCD-4Jets_HT-200to400_200to400_2024**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_Bin-HT-200to400_TuneCP5_13p6TeV_madgraphMLM-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **QCD-4Jets_HT-400to600_400to600_2024**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_Bin-HT-400to600_TuneCP5_13p6TeV_madgraphMLM-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **QCD-4Jets_HT-600to800_600to800_2024**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_Bin-HT-600to800_TuneCP5_13p6TeV_madgraphMLM-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **QCD-4Jets_HT-800to1000_800to1000_2024**（来源 `datasets/MC_QCD_Madgraph_run3_redirector.json`）
  - `/QCD-4Jets_Bin-HT-800to1000_TuneCP5_13p6TeV_madgraphMLM-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`

### VJets

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `Wto2Q-3Jets_Bin-HT-100to400_2024` | 16120.0 | 1925 | 383183449 |
| `Wto2Q-3Jets_Bin-HT-1500to2500_2024` | 1.825 | 372 | 48297099 |
| `Wto2Q-3Jets_Bin-HT-2500_2024` | 0.1158 | 442 | 52106542 |
| `Wto2Q-3Jets_Bin-HT-400to800_2024` | 356.9 | 2532 | 401294004 |
| `Wto2Q-3Jets_Bin-HT-800to1500_2024` | 29.52 | 414 | 53389988 |
| `Zto2Q-4Jets_Bin-HT-100to400_2024` | 6328.0 | 2225 | 454322250 |
| `Zto2Q-4Jets_Bin-HT-1500to2500_2024` | 0.8541 | 557 | 67205770 |
| `Zto2Q-4Jets_Bin-HT-2500_2024` | 0.05684 | 495 | 41893516 |
| `Zto2Q-4Jets_Bin-HT-400to800_2024` | 145.1 | 961 | 181710909 |
| `Zto2Q-4Jets_Bin-HT-800to1500_2024` | 12.9 | 456 | 51509657 |

精确 DAS 名称：

- **Wto2Q-3Jets_Bin-HT-100to400_2024**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Wto2Q-3Jets_Bin-HT-100to400_TuneCP5_13p6TeV_madgraphMLM-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **Wto2Q-3Jets_Bin-HT-1500to2500_2024**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Wto2Q-3Jets_Bin-HT-1500to2500_TuneCP5_13p6TeV_madgraphMLM-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v3/NANOAODSIM`
- **Wto2Q-3Jets_Bin-HT-2500_2024**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Wto2Q-3Jets_Bin-HT-2500_TuneCP5_13p6TeV_madgraphMLM-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **Wto2Q-3Jets_Bin-HT-400to800_2024**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Wto2Q-3Jets_Bin-HT-400to800_TuneCP5_13p6TeV_madgraphMLM-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **Wto2Q-3Jets_Bin-HT-800to1500_2024**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Wto2Q-3Jets_Bin-HT-800to1500_TuneCP5_13p6TeV_madgraphMLM-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **Zto2Q-4Jets_Bin-HT-100to400_2024**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Zto2Q-4Jets_Bin-HT-100to400_TuneCP5_13p6TeV_madgraphMLM-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **Zto2Q-4Jets_Bin-HT-1500to2500_2024**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Zto2Q-4Jets_Bin-HT-1500to2500_TuneCP5_13p6TeV_madgraphMLM-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **Zto2Q-4Jets_Bin-HT-2500_2024**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Zto2Q-4Jets_Bin-HT-2500_TuneCP5_13p6TeV_madgraphMLM-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v3/NANOAODSIM`
- **Zto2Q-4Jets_Bin-HT-400to800_2024**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Zto2Q-4Jets_Bin-HT-400to800_TuneCP5_13p6TeV_madgraphMLM-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **Zto2Q-4Jets_Bin-HT-800to1500_2024**（来源 `datasets/MC_VJets_run3_redirector.json`）
  - `/Zto2Q-4Jets_Bin-HT-800to1500_TuneCP5_13p6TeV_madgraphMLM-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`

### TTto4Q

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `TTto4Q_2024` | 419.69 | 773 | 472535695 |

精确 DAS 名称：

- **TTto4Q_2024**（来源 `datasets/MC_TTto4Q_run3_redirector.json`）
  - `/TTto4Q_TuneCP5_13p6TeV_powheg-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`

### SingleTop

| Dataset key | xsec [pb]（登记值） | ROOT 文件数 | metadata nevents |
|---|---:|---:|---:|
| `TBbarQ_2024` | 123.8 | 778 | 87576444 |
| `TBbartoLplusNuBbar_2024` | 2.278 | 94 | 12999000 |
| `TWminusto4Q_2024` | 19.971 | 154 | 23999000 |
| `TWminustoLNu2Q_2024` | 19.303 | 252 | 28763293 |
| `TbarBQ_2024` | 75.47 | 825 | 43273264 |
| `TbarBtoLminusNuB_2024` | 1.43 | 68 | 7980999 |
| `TbarWplusto4Q_2024` | 19.971 | 195 | 24000000 |
| `TbarWplustoLNu2Q_2024` | 19.303 | 252 | 29395659 |

精确 DAS 名称：

- **TBbarQ_2024**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TBbarQto2Q-t-channel-4FS_TuneCP5_13p6TeV_powheg-madspin-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **TBbartoLplusNuBbar_2024**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TBbartoLplusNuBbar-s-channel-4FS_TuneCP5_13p6TeV_amcatnlo-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **TWminusto4Q_2024**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TWminusto4Q_TuneCP5_13p6TeV_powheg-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **TWminustoLNu2Q_2024**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TWminustoLNu2Q_TuneCP5_13p6TeV_powheg-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **TbarBQ_2024**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TbarBQto2Q-t-channel-4FS_TuneCP5_13p6TeV_powheg-madspin-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **TbarBtoLminusNuB_2024**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TbarBtoLminusNuB-s-channel-4FS_TuneCP5_13p6TeV_amcatnlo-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **TbarWplusto4Q_2024**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TbarWplusto4Q_TuneCP5_13p6TeV_powheg-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`
- **TbarWplustoLNu2Q_2024**（来源 `datasets/MC_singletop_run3_redirector.json`）
  - `/TbarWplustoLNu2Q_TuneCP5_13p6TeV_powheg-pythia8/RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2/NANOAODSIM`

