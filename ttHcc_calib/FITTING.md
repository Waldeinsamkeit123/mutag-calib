# Step 3 · 2024 D_tqq 三分区拟合

[回到总览](README.md) · [第二遍](SECOND_PASS.md)

## 官方方法的 Dtqq 三分区示例

[中文报告](/eos/user/h/hanw/ttHcc/mutag_data/2024/Dtqq_2024/fits/Dtqq_2024_official3_JESJER_20261221_v1/REPORT.md) · [对照图](/eos/user/h/hanw/ttHcc/mutag_data/2024/Dtqq_2024/fits/Dtqq_2024_official3_JESJER_20261221_v1/plots/charm.png) · [数值表](/eos/user/h/hanw/ttHcc/mutag_data/2024/Dtqq_2024/fits/Dtqq_2024_official3_JESJER_20261221_v1/results.csv)

先打开 350–425 GeV 的 `pt350/pair/combined.txt` 和 `pt350/nominal/combined.txt`。前者直接使用上游 pass/fail，后者把 Rcc、Rbb 作为两个互斥标签区。每个组的 RF 倍数为 `1+(1−SF_Rcc)·N_Rcc/N_RF+(1−SF_Rbb)·N_Rbb/N_RF`。默认 r 和两个 light SF 固定为 1。C=c+cc、B=b+bb 各浮动两个 SF。没有自由 β、额外的 no-SV 格或 nSV 子类。

[制卡](fit/official_cards.py) 复用上游的分组、τ₂₁ 投影和形状变化、系统学定义、公共 SV 重加权、合并分箱以及 DatacardMutag。[拟合](fit/official_combine.py)、[提取](fit/official_collect.py) 和 [绘图](fit/official_plots.py) 均在本项目内。三个区间的 nominal C→Rcc 为 0.774、0.730、0.658。首尾两段的 B→Rcc 达到 5，公共 SV 形状变化也明显。详见报告中的参数边界、可用系统学和分母核对。此版本供 μ-tag 控制样本诊断，不可作为独立 cc 校准。

`nominal` 已含第二遍的 QCD 三维权重。`reweight` 在此基础上再做公共 SV 质量重加权，使用 nominal 的 RF 补偿系数。`pair` 只在 350–425 GeV 检查上游的 pass/fail 形式。`--check-bound` 用来检查 B→Rcc 上限的影响。它们都由同一个入口生成。

## 第二遍 JES/JER 怎样进入拟合

当前版本用 `--shapes` 指定已合并的第二遍 MC 补充。只从中取 AK8PFPuppi_JES_Total 和 AK8PFPuppi_JER 的各一对 Up/Down。数据、MC 中心、PU、ISR/FSR 来自原 nominal。程序核对 MC 初始事件数、dataset × flavor 覆盖、相关轴和变化名。两批 MC 的中心产额不能相加。

沿用上游的两个 shape nuisance。每个 pT 独立拟合，同一 nuisance 在三个区域和三个 flavor 组间共享。变化包含产额迁移和分布变化，使用对应的 QCD map，保留各自的 Σw²。所有变化和数据使用相同的质量分箱。`reweight` 对中心及变化再乘同一份公共 SV 质量权重。RF 补偿仍按名义参考计算。

- 在 `pt350/nominal/combined.txt` 中检查两条 `AK8PFPuppi_` 开头的 shape 行。在 `results.json` 的 `pulls` 中读取拟合值及误差。
- [JES 图](/eos/user/h/hanw/ttHcc/mutag_data/2024/Dtqq_2024/fits/Dtqq_2024_official3_JESJER_20261221_v1/plots/nominal/systematics/AK8PFPuppi_JES_Total.png) 和 [JER 图](/eos/user/h/hanw/ttHcc/mutag_data/2024/Dtqq_2024/fits/Dtqq_2024_official3_JESJER_20261221_v1/plots/nominal/systematics/AK8PFPuppi_JER.png) 按实际制卡分箱显示总 MC 相对中心值的百分比变化。每列一个 pT 区间，每行一个区域。公共 SV 重加权的对应图在 `plots/reweight/systematics/`。
- prefit 堆叠图只画 MC 统计误差。postfit 灰带读取 FitDiagnostics 的拟合后总预测误差，包含 JES/JER 与其他拟合参数的共同影响。
- 去掉制卡命令里的 `--shapes "$SHIFT"` 可复现 [12 月 16 日的无 JES/JER 对照](/eos/user/h/hanw/ttHcc/mutag_data/2024/Dtqq_2024/fits/Dtqq_2024_official3_20261216_v1/REPORT.md)。更换输入时使用新的输出目录，避免复用旧 workspace。

## 复现三分区拟合

在仓库根目录使用本地 PocketCoffea 和 Combine 10.2.1。下面的命令写入新的本机临时目录，保留这次发布的结果。每次更换输入都要使用新的缓存。

```bash
cd /eos/user/h/hanw/Fatjet_Calib/mutag-calib
BASE=/eos/user/h/hanw/ttHcc/mutag_data/2024/Dtqq_2024
SRC="$BASE/templates/Dtqq_2024_templates_20261211_v1/output_all.coffea"
SHIFT="$BASE/templates/Dtqq_2024_template_shapes_20261211_v1/output_all.coffea"
WORK=$(mktemp -d /tmp/official3_XXXXXXXX)
OUT="$WORK/fit"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
echo "$OUT"
ttHcc_calib/run_python.sh -m ttHcc_calib.fit.official_cards "$SRC" "$OUT" --shapes "$SHIFT" --cache "$WORK/input.coffea" &&
(
  set -eo pipefail
  source ../activate_combine.sh
  export TMPDIR="$WORK" PYTHONPATH="$PWD:$PYTHONPATH"
  cd "$WORK"
  python3 -m ttHcc_calib.fit.official_combine "$OUT"
  python3 -m ttHcc_calib.fit.official_combine "$OUT" --check-bound
  python3 -m ttHcc_calib.fit.official_collect "$OUT"
) &&
ttHcc_calib/run_python.sh -m ttHcc_calib.plot official3 "$OUT"
```

仅查看或重画本轮结果可运行以下命令。

```bash
cd /eos/user/h/hanw/Fatjet_Calib/mutag-calib
OUT=/eos/user/h/hanw/ttHcc/mutag_data/2024/Dtqq_2024/fits/Dtqq_2024_official3_JESJER_20261221_v1
cat "$OUT/pt350/nominal/combined.txt"
cat "$OUT/results.csv"
# 如需重画，可用下面一行更新同名图
# ttHcc_calib/run_python.sh -m ttHcc_calib.plot official3 "$OUT"
```

## 核对制卡结果

12 月 16 日归档中的 `verify_inputs.py` 读取 `verification_inputs/` 里的三份参考文件，对照三个 pT 区间、三个区域的可见产额和 Σw²，覆盖 nominal、PU 和已启用的 ISR/FSR。参考文件仅用于回归核对，制卡和拟合不依赖它们。

执行前面的制卡命令后，用新生成的 `$WORK/fit` 进行检查。脚本将核对结果写入临时目录，保留原归档作为基准。

```bash
REF=/eos/user/h/hanw/ttHcc/mutag_data/2024/Dtqq_2024/fits/Dtqq_2024_official3_20261216_v1
(cd "$REF/verification_inputs" && sha256sum -c SHA256SUMS) &&
ttHcc_calib/run_python.sh "$REF/verify_inputs.py" "$WORK/fit" "$REF/verification_inputs" &&
cmp "$WORK/fit/audit.json" "$REF/audit.json"
```

加入 JES/JER 时，用本次归档的独立脚本按第二遍 `*_tau030` 类别重做投影，和主拟合 ROOT 模板逐 bin 核对产额与统计方差。在仓库根目录执行，读入上文的 `$SHIFT`，写入新制卡目录的 `jet_yields.csv`。

```bash
ttHcc_calib/run_python.sh "/eos/user/h/hanw/ttHcc/mutag_data/2024/Dtqq_2024/fits/Dtqq_2024_official3_JESJER_20261221_v1/verify_jet_shapes.py" "$SHIFT" "$WORK/fit"
```
