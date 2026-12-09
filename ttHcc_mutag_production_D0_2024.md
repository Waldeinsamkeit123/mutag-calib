# 2024 D0 μ-tag：全年数据与 MC 生产准备、独立 Condor 作业及手动提交入口

## 任务目标与执行范围

请在现有 μ-tag 项目中实际完成本任务需要的代码、配置、全年输入清单、存储预算和提交脚本，不要只返回一份实施计划。用户已经确认以下选择，无需重新询问：

- 目标是全部可用、经过认证的 **2024 BTagMu 数据**，以及与其相适配的 2024 MC；不再把生产限制在 run 380005。
- 使用已经验证的 **D0** 定义，只做公共的 **cc pass/fail** 控制样本；不按 Pepper 的 0L、1L 分别生产。
- 保留当前 `tightlepveto`、X2p 质量、μ 匹配和前两个候选规则。
- 采用 **独立 HTCondor jobs**，整批以 **约 300 个作业**为切分目标，**由用户手动提交**。
- 输出为 **直方图＋精简 probe 表＋必要的归一化及覆盖记录**。
- 大型产物写入 **`/eos/user/h/hanw/ttHcc/mutag_data`**，不写 AFS。
- 截面优先使用 **`/afs/cern.ch/user/h/hanw/pepper/pepper-tth/data/crosssections_run3.json`**。

**本次完成到“可由用户手动提交的生产准备”即可。不要实际提交任何 Condor 作业，包括测试作业；不要自动重提、启动 Dask 集群或后台全年处理。** 可以执行只读查询、输入清单构建、配置与脚本生成、无提交 dry-run，以及确有必要的有限本地验证。

本次不执行 QCD 重加权 map 推导、模板拟合、Combine、系统学扫描、SF payload 发布或 Pepper SF 接入。这些步骤将在正式生产结果完成后另行开展。

## 1. 项目、参考文件和已有成果

项目根目录：

`/eos/user/h/hanw/Fatjet_Calib/mutag-calib`

已经验收的第一阶段目录：

`/eos/user/h/hanw/Fatjet_Calib/mutag-calib/ttHcc_stage1_D0_2024`

先读取该目录中的 `README.md`、`specification.md`、`datasets.json`、`stage1_report.md`、`stage1_status.json`、`process.py`、`summarize.py`，以及 `runs/20261130T105312Z/` 下成功使用的 worker 包装、提交文件和环境记录。Jet ID 对照参考：

`/eos/user/h/hanw/Fatjet_Calib/mutag-calib/ttHcc_stage1_D0_2024/jetid_check/runs/20261130T115619Z/report.md`

Pepper 仅作为只读参考：

- `/afs/cern.ch/user/h/hanw/pepper/pepper-tth/data/2024/config_0L_boost.json`
- `/afs/cern.ch/user/h/hanw/pepper/pepper-tth/data/2024/config_1L_boost.json`
- `/afs/cern.ch/user/h/hanw/pepper/pepper-tth/data/crosssections_run3.json`
- `/afs/cern.ch/user/h/hanw/pepper/pepper-tth/data/flav_tagging_wps_boost.json`

已知第一阶段实际处理了 14 个文件、370,897 个事件。数据无 τ cut 时 836 个 probes、cc pass/fail=14/822；τ₂₁<0.30 时 33 个 probes、pass/fail=5/28。两组成功 Condor 作业使用 1 CPU、3000 MB 内存请求，耗时约 80/93 秒，处理进程峰值约 394/489 MiB。这些是现有小样本的实测参考，不直接当作全年耗时或磁盘大小。

Jet ID 对照已完成：数据两种 ID 均为 836/33 个 probes；QCD 中 tight→tightlepveto 只损失 7 个 probes，没有 Rcc 损失。本轮不再重做这项研究。pilot 文件没有 `FatJet_jetId`，实际已使用经核实的官方 2024 AK8PUPPI 判据；不要改回依赖不存在的 bit 分支。

### 实施原则

1. 记录当前 commit、git status、所用配置和小型源码文件哈希；保留现有未提交改动。
2. 优先扩展已经成功的 `process.py` 与 worker 包装，仅补充生产所需的输入管理、分组、精简输出和提交入口。可以按需复用公共函数，不要求迁移到另一套框架。
3. 新的生产配置与工具建议放在 `/eos/user/h/hanw/Fatjet_Calib/mutag-calib/ttHcc_production_D0_2024`；已有等价目录或入口可复用，并在 README 中写清实际路径。
4. 不修改 Pepper nominal、不更改其他分析作业，不改上游 HH 默认配置；不重新清理已经归档的旧 ttHcc 工作，不删除第一阶段及 Jet ID 对照结果。
5. 使用已安装 CMS 技能包中与本任务相关的 `lxplus-htcondor`、`eos-xrootd`、`nanoaod-skimming`；处理触发配置时按需参考 `trigger-efficiency`。以实际安装内容和本地环境为准，不为本任务升级工作环境。技能中的“先提交测试作业”等一般建议，不能覆盖本任务“用户手动提交”的明确要求。

## 2. 冻结当前物理定义

以第一阶段实现和 specification 为依据，确认以下定义一致后沿用，不重新优化选择。

### 2.1 D0 与三区域

令 `H = Xbb + Xcc`、`D0 = H / (H + QCD)`、`B = Xbb / H`，使用当前 GlobalParT3 原始分支：

- `Rcc`：`D0 > 0.843` 且 `0 <= B <= 0.80`；
- `Rbb`：`D0 > 0.843` 且 `B > 0.80`；
- `RF`：有效 `D0 <= 0.843`；包括 `H=0、QCD>0` 的对象，此时不要求 B 有效；
- `cc pass = Rcc`，`cc fail = Rbb ∪ RF`。

保留原始分数和有效性标志。异常值沿用现有处理并单独计数，不能为了计数闭合而强行归为 RF 或 light。

### 2.2 AK8 和 μ

1. 对 AK8 做现有中央校准，要求修正后 `pT > 300 GeV`、`|eta| < 2.4`、`tightlepveto`。
2. 在该集合上按修正 pT 排序并固定前两个候选。
3. 对这两个候选逐个要求 `50 <= mreg_X2p <= 200 GeV`，其中：

   `mreg_X2p = FatJet_globalParT3_massCorrX2p * FatJet_mass * (1 - FatJet_rawFactor)`。

4. 合格 μ 要求 `pT > 5 GeV`、`|eta| < 2.4`、`tightId`、`pfRelIso04_all > 0.15`。
5. 将每个合格 μ 分配给质量合格候选中 ΔR 最近且 `ΔR < 0.8` 的一个；至少匹配一个 μ 的候选成为 probe。
6. 保留原 leading/subleading 位置和原 jet index；第三名不递补。

不添加 msoftdrop 切选。保留无 D0-tag 的事件、全部 fail probes 和 no-SV probes。继续同时输出无 τ cut 与 `tau21 < 0.30` 的诊断；持久化的 probe 表以无 τ cut 的共同分母为基础。τ 的计算与非法值标记沿用现有定义。

该控制样本使用 BTagMu 的触发与公共质量要求，不加入 Pepper 0L/1L 的额外 lepton、AK4、HT、NN、SR/CR 或 `HasTargetFatJet` 事件选择。

## 3. 建立全年 2024 输入清单

### 3.1 Data

- 以原 μ-tag 仓库的 2024 BTagMu dataset definitions 和已验收输入为起点，查询全部可用的目标时期，选择兼容的 NanoAOD processing/campaign。
- 对同一数据范围选择明确的 processing，处理重复 LFN、重复 reprocessing 或重叠输入；不要简单拼接多个版本。
- 使用适用的 2024 认证 JSON，记录来源和哈希。覆盖缺口按时期列出，不因为某一期暂时缺失就停止其他可准备的输入。
- 生产计划使用完整文件，不沿用 pilot 的“每文件前 N 个事件”限制。

### 3.2 MC

- Nominal QCD 使用对应的 QCD MuEnriched；补全相关生成 pT bins。不要用重建 `pT>300` 作为删掉全部低于 300 的生成分箱的理由。
- 补全控制区需要的 ttbar、single-top、W/Z+jets 衰变道与分箱，不把 pilot 中的一个 tW⁻ 或一个高 HT 区间当成完整过程。优先参考原 μ-tag recipe，再核对 Pepper 中可用的对应样本。
- 该控制区没有复制 0L lepton veto，因此不能仅因分析通道叫 0L 就自动排除可能进入控制区的 top 衰变道。实际纳入范围在清单中明确，不在本任务开展新的背景优化研究。
- ttHcc、ttHbb 作为单独的响应对照类别；沿用其已验证的来源和选择约定。若不要求 BTagMu HLT，应明确标注，不能混入中央背景预测。
- USER 信号的模型身份等已有待确认项继续登记；不凭 AK4 NoPID 改动推断 AK8 模型，也不让仅影响信号迁移的问题阻止中央 BTagMu/QCD 输入准备。
- 替代 QCD 和后续系统学样本不叠加进 nominal；本轮不主动扩展为所有系统学生产。

### 3.3 清单与查询规模

生成一份可冻结的 dataset registry 和文件 manifest，至少记录 dataset/sample/process、data/MC、campaign/时期、DAS 名称、LFN/ROOT URL、文件事件数、可用的文件大小及校验标识、计划处理范围、归一化组与用途。

MC extension 若属于同一个归一化组，应明确联合分母；不同生成分箱、过滤定义或不兼容生产不能仅按简化 sample 名合并。

复用已有清单、DAS/Rucio 元数据和已核实资料；新增 campaign/结构只做代表性分支检查。不为“准备生产”提前读遍全部 Events，不为计算 SHA256 下载全部大型 ROOT。归一化和实际覆盖的逐文件记录由正常生产积累。

## 4. 全年触发配置、曝光与处理覆盖

1. 将已核实的 BTagMu recipe 扩展为按时期/run 段适用的配置；记录实际路径、必要的 NanoAOD 分支映射、有效范围及已有 prescale/曝光资料。
2. run 380005 的路径版本、prescale 和曝光只用于对应范围，不自动扩展成全年配置。
3. 若采用 trigger OR，保留参与路径的触发位或可恢复的 bitmask 和映射；事件按 OR 选中一次，不逐路径重复填图。
4. MC 使用的 HLT/接受策略应写清与哪些数据时期对应。缺少必要 HLT 分支不能静默当成通过；实际触发选择无法确定的分组明确列为待处理。
5. 曝光资料尚未齐全不妨碍保存已定义选择的 raw counts/probes；暂不具备物理归一化条件的分组清楚标记。本阶段不开发新的全年触发曝光服务或把触发平台测量作为所有输入准备的前置任务。
6. Data 基础计数权重保留为 1；曝光/prescale 信息单独保存，不把未经说明的加权 data 当普通 Poisson 计数。
7. 保存输入文件覆盖的认证 run/LS，包括没有任何选中 probe 的 LS；实际完成范围来自成功完成的输入。LS 分布在多个文件时，不能仅因某个文件出现该 LS 就宣称该 LS 事件覆盖完整。

区分“全年计划清单已建立”“输入已实际处理”“认证/触发曝光已核实”。本次只完成准备，不提前把后两项标为完成。

## 5. 截面与 MC 归一化

### 5.1 截面来源优先级

先精确匹配 Pepper 的 `/afs/cern.ch/user/h/hanw/pepper/pepper-tth/data/crosssections_run3.json`，记录使用的 key、数值、单位、对应生成样本和文件哈希。

确认有效截面中 filter efficiency、分支比、k-factor 是否已经包含。QCD MuEnriched 不能随意套用 QCD HT/4Jets 的截面。仅对缺失或存在具体矛盾的条目补查原仓库、McM 或官方资料；不重做已解决项的全链搜索。

### 5.2 权重与分母

物理 MC 权重使用有符号 `genWeight`。不能继承训练用 `abs(weight)`、class balance、抽样概率或质量点人为缩放。

对定义明确的归一化组，后续统一使用：

`event_weight = genWeight * effective_xsec_pb * lumi_pb_inverse / sumgenweights * validated_corrections`。

此式只在对应截面、完整分母和数据曝光定义成立时用于物理预测。生产首先保留未乘截面/luminosity 的基础权重与直方图；已有验证过的校正分量单独保存，缺失项明确登记。

- 每个完整原始 MC 文件的 `Runs.genEventSumw` 等记录只统计一次；保留事件数、sumw、可获得的 sumw2/负权重统计和实际读取范围。
- 合并后按 dataset/归一化组取得统一分母。**不能每个 job 各自归一化成一份完整截面再相加。**
- 不使用选中 probes 的 sumw 作为生成分母；同一事件贡献两个 probes 时，生成分母仍只按原始事件统计。
- 同一 MC 用于多个数据时期时，可以有不同曝光因子，但输入覆盖和生成分母不能重复累计。
- 失败或缺失作业必须标记结果不完整；不能通过缩小分母，悄悄把缺失输入重新放大成“完整样本”。
- 截面修订应可以在后处理中完成，无需重新读全部 NanoAOD。

## 6. 精简产物：直方图与 probe 表

### 6.1 直方图

复用第一阶段已有直方图体系，至少保留：

- 逐 dataset/时期的 event cutflow 与 jet/probe cutflow；
- AK8 pT、eta、X2p 质量、msoftdrop 诊断、τ₂₁、D0、B、匹配 μ pT、nSV；
- 按原 leading/subleading 分开的 `(pT, eta, tau21)` 直方图；
- 无 τ cut 与 `tau21 < 0.30` 下的 Rcc/Rbb/RF、cc pass/fail 和五种 truth 计数；
- raw counts、基础 signed sumw、sumw2，保留各 dataset 归属，不能直接把不同 MC 的 raw counts 当物理组成。

继续使用已有合理的轴与边界处理，不在本轮以稀疏 pilot 决定最终拟合分箱。不通过 300 份输出重复存储大量空的全局样本轴；每份输出仅含该 job 实际负责的分组。

### 6.2 精简 probe 表

优先使用现有成熟的紧凑列式输出；如现有格式不适合规模化，采用压缩 Parquet 等简单格式即可。每行对应无 D0 cut、无 τ cut 的合格 μ-tag probe。至少能恢复：

| 类别 | 必须保留的信息 |
|---|---|
| 来源和关联 | production/job/dataset 标识或其分区映射、file ID、原 entry、run/lumi/event、原 jet index、原 leading/subleading 位置 |
| AK8 | 校准后 pT/eta/phi、mreg_X2p、必要质量输入、msoftdrop 诊断、τ₁/τ₂/τ₂₁及有效性 |
| Tagger | Xbb/Xcc/QCD 原始分数、D0/B 或可精确重算它们的列、Rcc/Rbb/RF/异常标志 |
| μ | 匹配数量、必要的匹配 μ 运动学和 ΔR；采用紧凑关联列，不保存整事件无关 μ 集合 |
| SV | nSV/no-SV、现有 μ-tag recipe 所需的 SV 拟合变量及有效性；具体表达式与代码来源明确 |
| MC | 原五类 truth（bb、b、cc、c、light）、signed genWeight、已使用的权重分量与必要 PU 输入 |
| 触发 | 所用路径的触发信息或 bitmask，以及恢复其含义的配置映射 |

先查看现有 SV 变量计算代码。若后续 nominal 模板使用 `logsumcorrSVmass`，就在生产中计算并保存该量及其状态；只有计划中的重算确实需要时，才附带匹配 SV 的少量必要列。不默认保存所有 SV/PF candidates，不自创 corrected-SV-mass 公式。

no-SV 与变量计算异常分开标记，不能因缺少 SV 把该 probe 从共同分母删除。各变量必须保持逐 probe 的关联，以便后续先施加三维权重，再生成 SV mass×τ₂₁ 模板。

同一事件可以合法地贡献两个 probes，不得按 `(run,lumi,event)` 直接删除第二行。MC 关联还必须含 dataset/file/entry 等上下文。

第一阶段为核验保存的全量 event、pretag-candidate 和逐匹配调试表不默认扩展到全年；用 cutflow/诊断直方图保留早期统计。不得复制完整原始 NanoAOD 到输出目录。

**保存范围说明：**这一精简表支持其保留信息范围内的重加权、τ/WP 切选和模板重建。它不能恢复基线之外的 jets，也不能完整重现 JEC/JER 引起的阈值迁移、候选重排序或改变 μ 选择。此类后续研究可重新读取原输入；本轮不为此扩大成全事件/全系统学缓存。

## 7. EOS 目录与空间预算

所有大型及长期结果统一在：

`/eos/user/h/hanw/ttHcc/mutag_data/2024/<production_id>/`

按实际需要组织配置/manifest、job 状态、hist、probes 和 summary。每次新的生产定义使用唯一 production ID；冻结源代码和配置快照，已排队任务使用同一固定 payload，不随工作区修改漂移。

用户估计当前 EOS 剩余约 300 GB。先查询实际剩余额度，并按本项目**新增峰值约 200 GB**做工作预算：

1. 利用现有 pilot 的实际落盘结果，测量目标紧凑格式的压缩大小；必要时离线转换现有表，而不是再次跑全套 pilot。
2. 按 data/MC 及不同生成区间估计每保留 probe 的字节数，结合全年输入 metadata 和接受率给出区间估计。注明 pilot 的 run 限制和前缀读取对外推的影响。
3. 区分输入数据总量、最终保留量和生产/合并的峰值占用。输入通过远程 ROOT URL 读取，不把输入体积算作必须复制到个人 EOS 的产物。
4. 不按 job 在 EOS 上重复放置 300 份环境；使用一个冻结 payload，在 worker 本地解包。
5. probe 文件可直接作为一个分区数据集使用，避免为了“合并”再复制一套完整 probe 表。直方图和小型账本可正常合并。
6. 若估算超过工作预算，优先减少冗余列和重复副本，并给出实际占用及分批处理方案；不擅自删旧结果、减少全年范围、丢 fail/no-SV 或收紧物理选择来省空间。

200 GB 是设计预算，不是凭空声称产物一定足够小。最终报告给出测量依据和不确定范围；实际剩余空间不足时，提交前检查应明确说明需要多少空间。

## 8. 独立 Condor jobs 与手动入口

### 8.1 约 300 个作业的含义

将本次选择的全年 data 和 MC 统一登记，**整批以约 300 个独立 jobs 为目标**，不是每个 dataset 或每个 sample 各生成 300 个。

优先按完整文件分组，结合事件数和实测吞吐平衡工作量，尽量让一个 job 保持清楚的 dataset 归属。300 可以因 dataset/文件边界略有变化，不为凑数制造微任务。

尽量避免拆文件；只有实际单文件大小或 walltime 明确需要时才使用互不重叠的 entry ranges，并保证 Runs 分母只累计一次。若全年工作量与合理 walltime 明显不能兼容一批约 300 个 jobs，准备少量明确批次，报告原因和每批规模，不自动提交后续批次。

### 8.2 保留当前执行后端

先确认成功 pilot 实际调用的是 PocketCoffea runner 还是自定义处理脚本。若原生手动作业 executor 已可用，可以复用；若当前已有可工作的自定义 `.sub`/wrapper，就继续使用。不要为了参数名称统一而重写 processor 或切换 Dask/LAW/CRAB。

采用实际安装版本支持的接口。不能假定自定义脚本支持 `--scaleout`，也不能照抄公开文档中的新参数而不检查本地帮助。

### 8.3 提交目录与 worker

- 复用 pilot 已成功的 CERN schedd 和提交模式。大型输出、NanoAOD 缓存、环境和合并产物不进入 AFS。
- 若成功模式使用普通 schedd，AFS 只允许保留必要的 KB/MB 级 `.sub`、小 wrapper/manifest 和有限短日志；不在 AFS 新建大型环境或缓存。先检查该控制区所需空间。
- 若实际已使用 EosSubmit，沿用并核对其 shell 初始化、submit 路径及单 cluster 事件 log 约定。不为“所有路径都在 EOS”额外开发双后端。
- worker 在 `$_CONDOR_SCRATCH_DIR` 中运行。沿用已成功的依赖分发，不能再次直接执行 EOS 上的 venv 解释器。
- 输入通过现有可用 ROOT URL 读取。输出在本地完成后，通过已验证的 `xrdcp` 或受支持的传输方式写至 EOS；处理和传输均成功后才标记完成。
- 明确设置 Condor 的回传文件范围，避免已经传到 EOS 的大产物又默认回传 AFS，也不把 credential/cache 当作分析输出保存。
- 沿用有限的网络重试；失败返回非零，保留对应日志。不引入后台自动重提服务。

### 8.4 资源参数

以成功 pilot 的 1 CPU/3000 MB 及实际耗时为起点，结合紧凑输出的新增成本设置 chunksize、memory、disk、queue/walltime；这些参数放在用户可编辑的运行配置中。

按 chunk 流式处理，不因一个 job 包含更多文件就把它们全部读入内存。不要照搬上游较大的默认内存，也不要为未经观察的风险增加大量 CPU/内存。现有随机校准应继续按事件身份可复现，不改成按 Condor job ID 设随机种子。

### 8.5 必须交付的操作入口

可以扩展一份 Python CLI 加少量 shell 包装，不要求每项另写一套程序。以下名称为建议，允许沿用等价现有入口，但最后必须给出真实存在、参数明确的命令：

| 入口 | 行为 |
|---|---|
| `prepare.sh` 或等价命令 | 构建/读取输入清单，生成约 300 个 job 的 manifest、固定 payload 和 `.sub`，默认不提交 |
| `submit.sh` | **由用户手动调用**后提交指定 production/batch；记录本批 cluster ID 与 job 映射 |
| `status.sh` | 只读查看本批队列状态和 EOS 产物完整性，不自动重提 |
| `prepare_resubmit.sh` | 为确需重跑的失败/缺失逻辑 jobs 生成新的提交清单，排除仍在运行/排队的作业；不自动提交 |
| `merge.sh` | 按冻结 manifest 汇总直方图、记账和 probe 分区索引，生成覆盖与统计报告 |

提交脚本应把工作目录、环境初始化、必要凭据检查、配置和目标路径处理清楚，让用户不必手动修改十几个文件。不把“准备”和“正式提交”混在默认自动执行流程中。

## 9. 完成记录、失败重提和合并

采用现有结构实现最小必要记账，不开发新的通用工作流系统。

每个逻辑 job 记录稳定 job ID、production/config ID、输入文件/范围和期望输出。运行后写简短结果，包括实际 entries、选中数、归一化信息、覆盖、输出位置和退出状态。

- 完成判断以对应 manifest 的必要输出可读、记账完整为依据；不能只看文件存在、队列消失或退出码为 0。
- **零个选中 probe 可以是成功结果**：仍需保存该 job 的 cutflow、输入覆盖和 MC Runs 分母。
- 同一逻辑 job 的重试只选一个成功结果参与合并，不能把多个 attempt 累加。
- 合并严格按 manifest 取输入，不对一个混有历史文件的目录做无限定通配合并。
- 默认完整汇总要求计划作业齐全；可以生成明确标注的部分诊断结果，但不能称全年完整产额。
- 检查 raw counts、sumw、sumw2、区域计数、hist 与 probe 表的一致性；归一化后的 sumw2 使用正确的因子平方。
- 输入重叠应在 dataset/manifest 层解决，不能在 histogram 已相加后仅删除 probe 行补救。
- probe 表保持分区读取；合并时不把全年所有表一次性装入内存，也不强制生成一份巨大单文件。

## 10. 本次允许且需要的验证

复用已经完成的物理核验，不重跑整套第一阶段和 Jet ID 研究。本次主要验证新增的生产接口：

1. 全部计划输入在 jobs 之间唯一分配、范围不重叠，输出路径不冲突；给出实际 job 总数和各过程分配。
2. 新增 campaign 的代表性分支与校准配置检查；已有通过项直接引用记录。
3. 对脚本做语法检查，检查本地 CLI 和生成 `.sub`。使用当前 `condor_submit` 支持的**无提交 dry-run**检查 job ads，或原生 executor 明确不会提交的准备模式。
4. 利用已有 pilot 输出验证新 probe 表、汇总和记账。若处理逻辑确有必要修改，仅对受影响的一小段已有输入做有限、本地、单进程对照；不要为覆盖所有分支而重新读取全年或提交测试作业。
5. 对新增合并逻辑做一次有意义的小规模验证，覆盖重复 attempt 不重复合并、缺失 job 不能冒充完整、零 probe 的成功 job 仍贡献分母。能用已有产物验证就不另造复杂测试框架。

本次不调用真正的 `condor_submit`、`condor_submit_dag`、自动 submit/resubmit 或会隐式提交的 PocketCoffea run。不要把“准备入口能运行”报告成“全年生产已完成”。

## 11. 最终交付与用户操作说明

完成已授权的准备工作后一次性交付，不逐阶段停下来询问。真实访问或资料缺口只影响对应输入，继续完成其他独立部分，并把缺口写成可操作条目。

交付内容至少包括：

1. 新增/修改的代码和配置清单，说明如何复用了第一阶段实现。
2. 全年 dataset registry、完整文件清单、实际 job 分配；列出待补时期、过程或分箱。
3. 截面来源/匹配表、归一化组定义、触发配置及尚缺的曝光资料。
4. 已生成的 `.sub`、worker、固定 payload、运行配置，以及手动提交/查看/准备重提/合并脚本。
5. 目标 probe schema 和直方图说明，包含 no-SV、fail、事件关联与后续重算范围。
6. EOS 当前空间、最终产物和峰值占用估算、估算依据与资源设置。
7. 本次实际执行的检查及结果。明确列出：准备完成范围、尚未提交、尚未生产、尚未物理验证的范围。
8. 一份中文 README，解释“哪些代码处理物理、哪些配置定义样本/触发、哪些脚本负责提交和合并”。

**最后的聊天答复必须给出用户能够直接复制的实际命令，至少包括：**

- 进入正确环境和目录；
- 正式提交本次已准备批次（预计约 300 个 jobs）；
- 查看这批作业及产物状态；
- 生成失败/缺失作业的重提清单，并由用户手动提交；
- 作业完成后的合并和摘要生成。

上述命令应引用本次真实生成的路径和 production ID，不只提供 `YOUR_CONFIG`、`YOUR_OUTPUT` 等占位符。实际提交动作保留给用户。全程不改变 Pepper 分析、不接入 SF。

## 公开参考资料

以下资料用于理解框架和核对接口；执行以本地冻结版本、已验收源码与用户本任务的明确要求为准：

- μ-tag 上游：<https://github.com/mmarchegiani/mutag-calib>
- PocketCoffea runner 与手动作业 executor：<https://pocketcoffea.readthedocs.io/en/stable/running.html>
- PocketCoffea recipes：<https://pocketcoffea.readthedocs.io/en/stable/recipes.html>
- CMS 技能包：<https://github.com/cms-ml/marketplace>
- CERN batch 文档：<https://batchdocs.web.cern.ch/>
- 方法背景 CMS BTV-22-001：<https://arxiv.org/html/2510.10228v2#S6.SS2>

这份任务书只覆盖本轮生产准备。前期旧端到端任务书中自动推进到拟合、系统学和 payload 的要求不适用于本任务。
