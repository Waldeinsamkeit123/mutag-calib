# 第二遍 PocketCoffea 指南 · 2024 D_tqq

[回到第一遍与项目总览](README.md) · [模板设置](configs/templates_2024.json) · [联合拟合设计](joint_fit_design.md)

第一遍回答“哪些 AK8 进入校准样本，怎样修正 QCD 运动学”。第二遍回答“修正后，数据与各类 MC 在 Rcc、Rbb、RF 的 SV 质量与 τ₂₁ 分布如何”。只看 nominal 图时，合并第二遍 nominal 即可。研究 JES/JER 对分区和模板的影响时，再完成右边这条 MC 补充链。

```text
BTagMu + MC NanoAOD                         同一批 MC NanoAOD
  ↓ 第一遍 nominal                             ↓ 第一遍 map_shapes
共同分母与三张重加权输入直方图 ── 数据 ───────→ JES/JER 各自的输入直方图
  ↓ 扣除非 QCD、计算与验证 map                  ↓ 相同扣除，逐变化计算
冻结 standard 3D 相邻合并版 map ── 名义节点 ─→ 保留 nominal，新增四个 shape 节点
  ↓ 第二遍 templates，重读 data + MC            ↓ 第二遍 templates_shapes，重读 MC
三区域名义模板、控制图、权重变化                 四种 AK8 变化下的三区域模板
  └────────────────── plot templates --shapes ──────────────────┘
```

## 从第一遍到第二遍，代码怎样走

1. [configs/templates.py](configs/templates.py) 的 `make_config` 调用 [第一遍的 make_config](configs/reweighting.py)。共用 skim、AK8 校准、对象选择、truth、基础权重和区域定义。`configure` 只按模式调整 processor、变量、类别和变化。
2. [batch/process.py](batch/process.py) 的 `run_part` 给每份作业配置一个 dataset，每次在 scratch 处理一个完整 NanoAOD。worker 保留归一化前的 accumulator 和文件记录。第一遍保存的 Parquet 足以检查已有分数和 QCD 闭合，原表没有完整的 SV 关联，也无法恢复运动学变化后新选入的 jet。
3. [MuTagProbeProcessor](processors/base.py) 在 [官方 fatjetBaseProcessor](../mutag_calib/workflows/fatjet_base.py) 上固定共同分母。详见[第一遍选择](README.md#第一遍的选择顺序)。先做事件筛选、校准和 Jet ID，再将非孤立 μ 匹配到全部合格 AK8 中最近的 jet。按校准 pT 保留前两名，写下原位置 `pos=0,1`，每个候选至少有一条匹配 μ。一个候选失败时，后续候选不补位。
4. 用 `mass_raw × globalParT3_massCorrX2p` 标记 50–200 GeV 的闭区间，事件至少有一个窗内 probe。SV 在两支已通过 μ-tag 的候选中分配，随后只保留窗内 probe。这样即使相邻候选在窗外，它仍参与 SV 归属。上游修正每个 SV 的质量，再求匹配 SV 的四动量之和的质量，取自然对数。见[官方 SV 函数](../mutag_calib/lib/sv.py)。
5. [DtqqReweightProcessor](processors/reweighting.py) 计算 D0、D_tqq、BBvsCC，并给每个 probe 标记区域。[DtqqTemplateProcessor](processors/templates.py) 补充首条匹配 μ 的 pT 和 η、SV 状态、QCD 因子。μ 的相对横动量 `ptrel_leadmuon` 直接来自上游。一个事件可以贡献两个不同位置、区域、权重的 probe。
6. 当前源码直接调用 [mutagAnalysisProcessor.fill_histograms](../mutag_calib/workflows/mutag_processor.py)，沿用上游的逐直方图权重和 subsample 分发。ttHcc 负责 V6 分区、各地图因子以及无权重计数的 shape 分支。PocketCoffea 对 `no_weights` 默认只填 nominal，因此 JES/JER 下另用同一批类别与 flavor 掩码填原始计数。
7. [template_ops.merge](batch/template_ops.py) 检查实际条数、LFN 重复、逐文件生成权重与分片分母、可选 probe 表行数和全年覆盖，再整体调用 PocketCoffea 的 `postprocess`。逐文件账本、原始计数和加权量各自保留。

## 怎样读区域与权重

令 H = Xbb + Xcc，D_tqq = H / (H + QCD + TopbWqq)，BBvsCC = Xbb / H。四个分量均须在 [0, 1] 内且 D_tqq 分母为正。实现保留原分数精度，具体阈值见 [2024.json](configs/2024.json)。

| 区域 | 代码 | 条件 | 用途 |
|---|---:|---|---|
| RF | 0 | 有效且 D_tqq < 0.7874 | 有效分母中的低分区 |
| Rcc | 1 | D_tqq ≥ 0.7874，BBvsCC ≤ 0.80 | cc pass |
| Rbb | 2 | D_tqq ≥ 0.7874，BBvsCC > 0.80 | 与 RF 合成 cc fail |
| invalid | −1 | 分量或 D_tqq 分母无效 | 单列检查，排除在效率分母外 |

- `inclusive` 包含以上四类。有效分母为 Rcc + Rbb + RF。用同一种权重定义，εcc = Rcc / (Rcc + Rbb + RF)。`cc_fail` 是 Rbb + RF 的派生投影。
- `all_tau` 为全体，`tau030` 为 τ₂₁ < 0.30 子集。两者重叠。拟合时只用互斥区域，避免将 inclusive、cc fail 或积分 pT 再当作独立观测。
- 数据权重为 1。MC 的 `weight_before_sumgen` 包含带符号的 genWeight、亮度、有效截面、官方 trigger prescale 和 pileup。第二遍 nominal 表的一行最终权重为 `weight_before_sumgen × map_factor / sum_genweights[dataset]`。已合并的直方图已经完成归一化。
- 只有 QCD 使用非平凡 `map_factor`。中心值来自 `FatJetGood_pt_eta_tau21_corr_2024` 的相邻合并版。按同一支 jet 的 `pos, pt, eta, tau21` 查表，超出范围的坐标采用 correctionlib 的 clamp。`map_cell` 是四维格的扁平索引，`map_group` 对应 `merged_groups.csv` 的共享组，−1 表示没有合并组。非 QCD 的两个索引均为 −1。
- 五种 MC truth 代码依次是 0=l、1=c、2=b、3=cc、4=bb。数据记 −1。官方三组是 light、c+cc、b+bb。图例的五种颜色顺序与数值编码分开处理。
- `selection_cutflow` 记录 nominal 的原始事件和 jet 数。要看 JES/JER 迁移，请读 `cutflow["presel"][dataset][variation]` 和 `FatJetGood_probe_count`。合并后的 `sumw` 是带符号的产额，`sumw2` 是固定权重下的方差，`Neff = sumw² / sumw2` 反映有效统计量。同事件两个 probe 的相关性需要用事件键另行计算。

## 第二遍的直方图和变化

| 产物 | 读法 |
|---|---|
| `FatJetGood_logsumcorrSVmass_tau21` | 主模板，位置 × AK8 pT × ln(mSV/GeV) × τ₂₁，另带类别、MC 变化和样本维度。SV 轴 42 个等宽 bin，范围 [−2.4, 6)。τ₂₁ 的 0.15、0.30 均为精确边界 |
| `FatJetGood_probe_count` | 不乘权重、不做生成权重缩放的 probe 数。JES/JER 会改对象和归属，需分别填充。权重变化沿用 nominal 计数 |
| `FatJetGood_probe_stats` | 同一计数网格的加权矩。pT 分 [300,350)、[350,425)、[425,∞) GeV，soft-drop 质量分 [30,60)、[60,100)、[100,150)、[150,∞) GeV，另有位置、SV 状态、pT ≥ 2500 GeV 标志。物理选择仍严格要求 pT > 300 和 soft-drop > 30 |
| `FatJetGood_ptrel_leadmuon` 等控制量 | 当前中心 map 下的名义分布，包括 μ、AK8、X2p、分数、SV 和匹配数。三张多维 map 输入图只填 inclusive |
| `…_qcd_original`、`…_qcd_fine`、`…_qcd_statUp/Down` | 只重填 QCD。作图时加回同一份非 QCD nominal。整图同时上下移是诊断，不能替代独立格与共享组的统计相关性 |

**第二遍会重画哪些变量？** 运行 `plot templates` 后，名义控制图覆盖第一遍的 15 个一维量与补充的 μ pTrel。包括 AK8 pT、η、φ、质量、原始和校准 soft-drop 质量、X2p 回归质量、τ₂₁、μ pTrel、D0、D_tqq、BBvsCC、Xbb、Xcc、QCD、TopbWqq。再加上 log SV 质量、XbbVsQCDTopW、通用回归质量、SV 数、匹配 μ 数、μ pT 和 η，共 23 项。每项按过程、三类 flavor、五类 flavor 展示。第一遍的专用 tagger 切片和重加权前后叠图仍在第一遍目录。

作业结束后需要手动合并并运行绘图。名义控制量只保存中心分布。加 `--shapes` 后，四种 JES/JER 变化用于 SV × τ₂₁ 模板、分区计数和加权统计，不会给 23 张一维图各生成四个变化版本。

`sv_status` 分别记录 0 无 SV、1 可见、2 有限下溢、3 有限上溢、4 非法。统计表能看到五类。SV 图显示可见区间，所以从图上积分不能得到全部 probes。第一遍和第二遍都没有用 τ₂₁ < 0.30 提前筛掉其他 probes。

**权重变化**　pileup 由 PocketCoffea 提供。按当前单 dataset 作业配置，ISR/FSR 只在 `ttto4q_2024` 和 `dyto2mu_2jets_bin_mll_50_2024` 开启。合计该变化时，其他 dataset 取 nominal。明细表的 `variation_stored` 表示该条非名义变化是否实际存储。

**对象变化**　[AK8 校准器](calibration.py) 以中央 JEC 和 MC 的 nominal JER 为基线，变化为 `AK8PFPuppi_JES_TotalUp/Down` 和 `AK8PFPuppi_JERUp/Down`。每次重排 AK8、重做选择和匹配，再给 QCD 应用同名 shape map。使用上游中央 soft-drop 修正及 AK8 排列索引。JMS/JMR、X2p 回归误差、逐 LS 曝光、额外背景成分以及信号迁移都需要单独评估。

## 实际目录和执行顺序

以下命令在同一个 lxplus 终端按需执行。控制脚本在 AFS。EOS 中每个批次的实际位置看 `manifest.json` 的 `output`。第一遍 JES/JER 已合并并移至 pocketcoffea，第二遍 nominal 已合并。第二遍 JES/JER 已提交过，先查当前状态，再按缺失清单重提。

```bash
REPO=/eos/user/h/hanw/Fatjet_Calib/mutag-calib
ROOT=/eos/user/h/hanw/ttHcc/mutag_data/2024/Dtqq_2024
CTL=/afs/cern.ch/user/h/hanw/.mutag-condor
FIRST="$ROOT/pocketcoffea/Dtqq_2024_20261204_gpart"
NOM=Dtqq_2024_templates_20261211_v1
MAP=Dtqq_2024_map_shapes_20261211_v1
SHIFT=Dtqq_2024_template_shapes_20261211_v1
NOUT="$ROOT/templates/$NOM"
MOUT="$ROOT/pocketcoffea/$MAP"
SOUT="$ROOT/templates/$SHIFT"
cd "$REPO"
bash "$CTL/$NOM/status.sh"
bash "$CTL/$SHIFT/status.sh"
```

| 模式 | 输入清单 | 输出相对于 `$ROOT` | 处理内容 |
|---|---|---|---|
| 第一遍 nominal | 51 datasets，300 分片 | `pocketcoffea/Dtqq_2024_20261204_gpart` | 已合并，`qcd_reweighting_v1/` 保存初始 map 和 validation |
| 第一遍 `map_shapes` | 43 MC datasets，282 分片 | `pocketcoffea/$MAP` | 已完成迁移。合并结果、权重及闭合图分别在 `output_all.coffea`、`maps/`、`plots/` |
| 第二遍 `templates` | 51 datasets，300 分片 | `templates/$NOM` | data + MC，`parts/`、`probes/`、`output_all.coffea` 和图 |
| 第二遍 `templates_shapes` | 复用同一份 282 分片 MC 清单 | `templates/$SHIFT` | 已冻结四个变化的 map 并通过 dry-run。合并后作为 `--shapes` 输入 |

现有 nominal 清单共 43,319 个文件、7,857,820,050 个事件。MC 清单共 41,926 个文件、7,432,008,762 个事件。各批次每个作业申请 1 CPU、3000 MB 内存和 6500 MB scratch，nominal 为 `tomorrow`，JES/JER 为 `nextweek`。清单的预期数量和实时完成数量分开查看。

### 先合并可用的名义模板

等 nominal 只剩 `complete: 300` 且没有合并文件时，执行一次

```bash
cd "$REPO"
bash ttHcc_calib/batch/merge_frozen.sh "$CTL/$NOM"
```

12 月 11 日的冻结合并器用双精度求和检查按文件顺序累加的 float32 分母，可能误报不一致。[merge_frozen.sh](batch/merge_frozen.sh) 校验归档 SHA-256，在临时目录中替换合并器和容器启动脚本，保留冻结的物理配置。新版按 worker 原顺序、原精度重算并要求完全相等，仍检查文件、事件和 probe 覆盖。它不会改写原归档或重新提交作业。

确认 `$NOUT/output_all.coffea` 后，可以直接用当前仓库代码出图。这里用单独目录保存，便于与冻结版本对照。

```bash
cd "$REPO"
ttHcc_calib/run_python.sh -m ttHcc_calib.plot templates \
  "$NOUT/output_all.coffea" --output "$NOUT/plots_local"
```

如果要严格重现提交时的代码，改用 `APPTAINER_BINDPATH="$XDG_RUNTIME_DIR" bash "$CTL/$NOM/plot.sh"`，由本次冻结包写到 `$NOUT/plots`。两种方式选一种即可。合并与绘图都不会提交 Condor 作业。

### 再补 JES/JER 变化

**当前批次直接看[第二遍 JES/JER 的重提和合并](#第二遍-jesjer-的重提和合并)**。12 月 13 日已合并 282 个第一遍 MC 分片，并同步 AFS 与 EOS 的目录记录。`$MOUT/maps/FatJetGood_pt_eta_tau21_2024_adjacent_with_shapes.json` 保留第一遍 nominal 的相邻合并节点。JES 和 JER 各自的 Up、Down 均保留原 15 组，无额外组，无剩余负中心权重。每套 4320 个普通格中有 576 个 QCD 分母为零，位于 pT 选择范围以下。这些格不提供测量。

比较第一遍两次处理的 MC nominal，起始事件数和生成权重一致，AK8 运动学之后都是 599,991,061 个 jets。差异始见于 soft-drop 质量选择，382,586,076 对 382,585,027。X2p 窗后为 99,402,078 对 99,401,942 个 probes。具体成因未定。正式 nominal 沿用原始冻结节点。合并两批第二遍后，还应对照各自的 nominal 区域计数，尤其是低统计量分区。

**已生成的图**　在 `$MOUT/plots/{nominal,AK8PFPuppi_JES_TotalUp,AK8PFPuppi_JES_TotalDown,AK8PFPuppi_JERUp,AK8PFPuppi_JERDown}/` 下查看。每套有 pT、η、τ₂₁ 三张重加权前后对照图，以及重加权后三个二维投影。表格见 `plots/comparison.csv`。nominal 用补跑的 MC 和原冻结权重。pT 按 map 的可变分箱，末格 900–2500 GeV。这里用推导 map 的同一批数据检查闭合，SV 和 tagger 的独立分布要看第二遍。需要重画时执行

```bash
cd "$REPO"
ttHcc_calib/run_python.sh -m ttHcc_calib.plot map-shapes "$FIRST" "$MOUT"
```

#### 将来重建权重和准备新批次

以下两段只用于新版本，先将 `MOUT` 指向新合并目录，并使用新 `SHIFT`。本次已做完，无需重复。

[make_shape_maps.py](make_shape_maps.py) 检查第一遍 MC 事件数和生成权重，然后用第一遍数据、对应变化的非 QCD 与 QCD 调用官方 [pt_reweighting](../mutag_calib/scripts/compute_3d_reweighting.py)。即使某个 MC dataset 的 nominal 通过数为零，只要变化后有 probe 也保留。每个变化都要检查原相邻组的统计支持，必要时寻找新的相邻组。保留原名义节点。

```bash
cd "$REPO"
ttHcc_calib/run_python.sh -m ttHcc_calib.make_shape_maps \
  "$FIRST" "$MOUT/output_all.coffea" "$MOUT/maps" &&
cat "$MOUT/maps/shape_map_report.json"
```

检查四个变化的 `unsupported_frozen_groups`、`additional_groups`、`negative_remaining`。合并成员和组内协方差见 `shape_groups.csv`。如果有剩余负格，结合占据和误差看其影响。重做 map 时使用新目录保存版本。

检查完 map 后，仅为第二遍 MC 变化准备新材料。执行前确认已有有效的 CMS 代理，且 `$SHIFT` 为尚未用过的批次名。

```bash
cd "$REPO"
SHAPE_MAP="$MOUT/maps/FatJetGood_pt_eta_tau21_2024_adjacent_with_shapes.json"
python3 -B -m ttHcc_calib.batch.prepare_templates "$SHIFT" --shape-map "$SHAPE_MAP" &&
bash "$CTL/$SHIFT/status.sh" &&
bash "$CTL/$SHIFT/dry-run.sh"
```

仅在新批次状态为 `not_submitted: 282` 且代理有效期足够时，才用不带清单的 `bash "$CTL/$SHIFT/submit.sh"` 首次提交。

### 第二遍 JES/JER 的重提和合并

12 月 13 日的初次提交 `21277165` 中，80 个分片通过核验，202 个在读取 MC 文件时失败。代理于当天 22:00:40 CET 到期，201 个失败作业在此后退出。`j0275` 在此前读第二个文件时三条路径均超时。第一遍记录覆盖这 202 个文件，重试时保留所有输入。`$CTL/$SHIFT/initial-21277165.csv` 记录本次退出状态、失败文件和读取错误。

下面的清单仅用于这次恢复。若已提交过这份清单，或待补分片已变化，请按[补跑步骤](#需要补跑某些分片时)重新查状态。用当前 lxplus 终端申请长效 CMS 代理，检查实际签发的代理和 VOMS 属性证书各自还剩多少小时。按当时进度粗估最慢分片约 73 小时，建议两者都留出排队和传输余量。Condor 的 `nextweek` 只设置运行时限。

```bash
RETRY=retry-20261214T085740963681Z.txt
export X509_USER_PROXY=/afs/cern.ch/user/h/hanw/.vomsproxy/x509up_u153560
voms-proxy-init -voms cms -valid 168:00 -out "$X509_USER_PROXY" &&
voms-proxy-info -timeleft | awk '{printf "Proxy %.1f h\n", $1/3600}' &&
voms-proxy-info -actimeleft | awk '{printf "VOMS %.1f h\n", $1/3600}' &&
bash "$CTL/$SHIFT/dry-run.sh" "$RETRY"
```

确认有效期足够且 dry-run 显示 202 个作业后，手动重提一次。

```bash
bash "$CTL/$SHIFT/submit.sh" "$RETRY" && bash "$CTL/$SHIFT/status.sh"
```

等 282 个分片全部完成离队、且第二遍 nominal 已合并后，合并 MC 变化并与已有 nominal 联合画图。这里传入的第二份文件必须包含第二遍的 SV 模板。程序核对同一批 MC 的事件数和四个变化标签。

```bash
cd "$REPO"
bash "$CTL/$SHIFT/status.sh" |
  python3 -c 'import json, sys; s=json.load(sys.stdin); print(s); sys.exit(s != {"complete": 282})' &&
bash "$CTL/$SHIFT/merge.sh" &&
ttHcc_calib/run_python.sh -m ttHcc_calib.plot templates \
  "$NOUT/output_all.coffea" --shapes "$SOUT/output_all.coffea" \
  --output "$NOUT/plots_with_shapes"
```

### 需要补跑某些分片时

把 `BATCH` 设为需要检查的批次。若 `condor_q` 报错，队列状态未知，恢复查询后再决定。先看 held 原因或 `logs/<cluster>.<proc>.err`。确认缺失分片已离队、问题可以通过重提解决后，再生成清单。

```bash
BATCH="$SHIFT"
bash "$CTL/$BATCH/status.sh" --details
bash "$CTL/$BATCH/prepare-retry.sh"
```

`prepare-retry.sh` 只列出不在队列且缺少结果的分片。只有它打印了新的 `retry-…Z.txt` 才继续。下面用终端输入这次打印的文件名，避免误用旧清单。

```bash
read -r -p 'Retry list filename > ' RETRY
bash "$CTL/$BATCH/dry-run.sh" "$RETRY"
```

确认展开的作业数和分片正确后，手动执行

```bash
bash "$CTL/$BATCH/submit.sh" "$RETRY" && bash "$CTL/$BATCH/status.sh"
```

## 合并后先看什么

以下相对路径均从 `--output` 指定的目录开始。[template_plots.py](template_plots.py) 使用 [统一绘图入口](plot.py)，同一张分区控制图并排显示按过程、五种 truth 和官方三种 truth 的堆叠。主图与 Data/MC 的误差带使用保存的统计方差。

第二遍的 `inclusive`、`Rcc`、`Rbb`、`RF` 在 `all_tau` 和 `tau030` 下统一显示 Data/MC 的 0.5–1.5 范围。一维图固定标出 0.5、1 和 1.5，向下和向上的黑色三角分别标记中心值低于 0.5 和高于 1.5 的 bin。MC 总和非正的 bin 不画比值点。二维图同样使用 0.5–1.5，白色对应 1。范围只影响显示，保留原始权重、统计误差和模板。系统学图的 Variation / nominal 使用独立的纵轴。

| 建议顺序 | 文件或目录 | 检查内容 |
|---|---|---|
| 1 | `template_statistics.md`、`sv_status.csv` | 先核对 data 和 total MC 的原始计数、Σw、Σw² 和 no-SV 比例。四类区域之和应与 inclusive 对应 |
| 2 | `inclusive/all_tau/ptrel_leadmuon.png`、`inclusive/all_tau/mreg_X2p.png` | 当前名义 QCD map 下的 μ 和回归质量分布。与第一遍比较时确认 map 版本相同 |
| 3 | `Rcc/tau030/`、`Rbb/tau030/`、`RF/tau030/` | 看 `BBvsCC`、`Dtqq` 和 `logsumcorrSVmass_tau21`。再比较 `all_tau` 及 `SV_by_pt_and_pos/` 下的 pT 和位置切片 |
| 4 | `region_efficiencies.csv`、`probe_moments.csv` | 检查 cc pass/fail、低有效统计量和负权重。选择一个 dataset 或 `all`，一个位置或 `both`，一个 pT 子区或 `integrated`，避免重复积分 |
| 5 | `inclusive/all_tau/map_closure/`、`systematic_yields.csv` | 对照 map 变量的二维投影。系统学产额对应 SV 可见区间，图中分开显示绝对产额和单位面积形状 |
| 6 | `plots_index.csv`、`observables.csv` | 图索引给出 PNG、PDF 和空切片原因，变量清单给出实际轴。带 `--shapes` 时另有 `shape_statistics/`，只含补充 MC |

**容易混淆的比较**　第一遍 `qcd_reweighting_v1/stacks/pt_eta_tau21/` 对应原始 standard 3D，第二遍中心值用 `validation/negative_weights/` 下的相邻合并版。两者在被合并的格中允许有差异。检查是否复现同一批 probes，优先比较 `selection_cutflow`、事件与 jet 键和 `weight_before_sumgen`，再单独核对 `map_factor`。

## 验证当前工作树

```bash
cd /eos/user/h/hanw/Fatjet_Calib/mutag-calib
ttHcc_calib/run_python.sh -m unittest discover -s ttHcc_calib/tests -p 'test_*.py'
```

[回归测试](tests/test_templates.py) 覆盖 map 边界与组号、缺失变化、混合 PS 覆盖和带符号的 cc 效率。[第一遍测试](tests/test_probes.py) 核对官方轴与 2024 记录、配置相互独立以及对象选择。[绘图测试](tests/test_reweighting_plots.py) 包括历史 μ pTrel 行对齐和错位拒绝。需要拿本地 NanoAOD 逐行核对两遍时，可用 [template_pilot.py](validation/template_pilot.py) 读取有限文件和第一遍原始结果。

### 2026-12-13 第一遍 JES/JER 交付检查

- 合并核对了 43 个 MC datasets 的文件、事件和生成权重。新包和第二遍 nominal 的 282 个 MC 分片输入摘要相同。新包的权重 JSON 与 `$MOUT/maps/` 中的成品逐字节一致。
- 对 nominal 和四种变化逐格读取 correctionlib 的中心、statUp 和 statDown，核对了全部 64,800 个取值。四套变化中，pT 可见范围内 Data 为 13,796,363。总 MC 的分箱绝对残差之和除以 Data，从 14.79%–17.08% 降至 0.000042% 以下。这是同样本闭合检查。
- 比较第二遍 nominal 与第一遍补充中重复计算的 nominal，抽查 `j0054`、`j0084`、`j0108`、`j0118`、`j0120`、`j0197` 的共同选择。五个分片计数一致，`j0118` 第一遍补充在 X2p 窗后少 22 个 RF probes。全年的两次第一遍对比见上文。尚未用完整的第二遍结果核对各区。
- 22 项单元测试通过，包括按 worker 顺序重算 float32 分母、拒绝不正确分母、按边界延用权重和按权重平方传播方差。新归档用 `j0118` 加载了 33 个直方图配置。dry-run 和配置检查没有执行 NanoAOD 生产。

### 2026-12-12 回归记录

对照对象是 12 月 11 日 nominal 冻结包和本次工作树。临时产物写在本机 scratch，未更新生产输入、图或控制目录。

| 检查 | 样本和结论 |
|---|---|
| 第一遍与第二遍 nominal | BTagMu C、QCD 300–470、TTto4Q 和 DY 共 39,139 个事件。各有 898、512、18、0 个 probes，两遍均为 1,428 |
| 物理量与变化 | 用 QCD、TTto4Q 做 JES/JER 补充回放，并在相同小样本上推导变化 map。冻结 nominal 节点保留，四个变化节点与原实现相同。四种模式共对照 16 份分片或合并结果、1,736 个直方图。含 flow 的逐 bin Σw、Σw²、cutflow 和两遍 probe 行相同。若干轴标签改用上游写法 |
| 绘图和效率 | 在同一组输入上抽查 15 张 PNG、11 份统计和索引文件，内容逐字节相同。四份样本只用于流程回归，不能据图判断全年 Data/MC 闭合 |
| μ pTrel | 用 DY 分片 `j0054` 的 1,423 行检查两种存储方式，再用 QCD 分片 `j0108` 前两个行组的 63,013 行独立核对五种 truth 的权重前后产额和方差。pilot 的内嵌列和补充表走第一遍闭合流程，16 项变量 × 4 套权重的 CSV 一致 |
| 统计表开销 | 用现有 nominal 的 `j0000`、`j0108`、`j0197` 制表。22,202 行 probe 明细，一次计时约 1.47 → 0.82 秒，制表阶段 tracemalloc 峰值约 36.9 → 8.7 MiB。该测量不含加载、绘图和整个进程的常驻内存 |
| 运行接口 | 20 项单元测试通过。以原有 runtime 加载新打包的两种源码，检查了配置与依赖。用临时清单和 `condor_submit -dry-run` 验证默认 3 项、指定重提清单 1 项 |

这些检查覆盖程序等价性。全年覆盖、有效亮度、背景扣除和拟合输入的统计支持仍需用正式合并结果核实。
