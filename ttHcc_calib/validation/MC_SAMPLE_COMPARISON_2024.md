# 2024 MC sample comparison for D_tqq

The reference is the 2024 MC input of the first mutag pT-reweighting step on upstream main at `64764f3`. The D_tqq column describes the frozen `Dtqq_2024_20261202_v1` control sample. Counts refer to complete DAS dataset paths, so extensions count separately.

| MC process | Official DAS datasets | D_tqq DAS datasets | Official files | D_tqq files | Samples added in D_tqq |
|---|---:|---:|---:|---:|---|
| QCD MuEnriched | 7 | 12 | 4,699 | 8,337 | Five generator pT bins: 15–20, 20–30, 30–50, 50–80 and 80–120 GeV |
| V+jets | 10 | 16 | 10,379 | 20,605 | Six DY samples: ee, μμ and ττ in 10–50 and ≥50 GeV dilepton-mass bins |
| Single top | 8 | 14 | 2,618 | 4,197 | Leptonic t-channel top and antitop, dileptonic tW in both charge states, and both semileptonic tW ext1 samples |
| Fully hadronic ttbar | 1 | 3 | 773 | 3,371 | TTto4Q ext1 and ext2 |
| Other ttbar decays | 0 | 5 | 0 | 5,416 | Semileptonic and dileptonic central samples and their extensions |
| **Total** | **26** | **50** | **18,469** | **41,926** | **24 additions, including seven extensions** |

D_tqq includes all 26 official DAS datasets and 18,468 of their files. The excluded file belongs to the QCD MuEnriched 800–1000 GeV sample and has confirmed corrupt ROOT baskets. The 24 added DAS datasets account for 23,458 files. D_tqq uses 43 MC normalization groups. Each extension shares the cross section and the total generator-weight denominator of its parent process.

## Exact DAS primary names added in D_tqq

| MC process | Primary dataset | DAS processing | D_tqq files |
|---|---|---|---:|
| QCD MuEnriched | `QCD_Bin-PT-15to20_Fil-MuEnriched_TuneCP5_13p6TeV_pythia8` | `RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2` | 859 |
| QCD MuEnriched | `QCD_Bin-PT-20to30_Fil-MuEnriched_TuneCP5_13p6TeV_pythia8` | `RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2` | 657 |
| QCD MuEnriched | `QCD_Bin-PT-30to50_Fil-MuEnriched_TuneCP5_13p6TeV_pythia8` | `RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2` | 729 |
| QCD MuEnriched | `QCD_Bin-PT-50to80_Fil-MuEnriched_TuneCP5_13p6TeV_pythia8` | `RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2` | 714 |
| QCD MuEnriched | `QCD_Bin-PT-80to120_Fil-MuEnriched_TuneCP5_13p6TeV_pythia8` | `RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2` | 680 |
| V+jets | `DYto2E-2Jets_Bin-MLL-10to50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8` | `RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2` | 694 |
| V+jets | `DYto2E-2Jets_Bin-MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8` | `RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v4` | 2,990 |
| V+jets | `DYto2Mu-2Jets_Bin-MLL-10to50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8` | `RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2` | 1,015 |
| V+jets | `DYto2Mu-2Jets_Bin-MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8` | `RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v6` | 2,975 |
| V+jets | `DYto2Tau-2Jets_Bin-MLL-10to50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8` | `RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2` | 715 |
| V+jets | `DYto2Tau-2Jets_Bin-MLL-50_TuneCP5_13p6TeV_amcatnloFXFX-pythia8` | `RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v7` | 1,837 |
| Single top | `TBbarQtoLNu-t-channel-4FS_TuneCP5_13p6TeV_powheg-madspin-pythia8` | `RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v8` | 319 |
| Single top | `TWminusto2L2Nu_TuneCP5_13p6TeV_powheg-pythia8` | `RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2` | 176 |
| Single top | `TWminustoLNu2Q_TuneCP5_13p6TeV_powheg-pythia8` | `RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2_ext1-v2` | 506 |
| Single top | `TbarBQtoLNu-t-channel-4FS_TuneCP5_13p6TeV_powheg-madspin-pythia8` | `RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v8` | 152 |
| Single top | `TbarWplusto2L2Nu_TuneCP5_13p6TeV_powheg-pythia8` | `RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2` | 90 |
| Single top | `TbarWplustoLNu2Q_TuneCP5_13p6TeV_powheg-pythia8` | `RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2_ext1-v2` | 336 |
| Fully hadronic ttbar | `TTto4Q_TuneCP5_13p6TeV_powheg-pythia8` | `RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2_ext1-v2` | 1,170 |
| Fully hadronic ttbar | `TTto4Q_TuneCP5_13p6TeV_powheg-pythia8` | `RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2_ext2-v2` | 1,428 |
| Other ttbar decays | `TTto2L2Nu_TuneCP5_13p6TeV_powheg-pythia8` | `RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v3` | 780 |
| Other ttbar decays | `TTto2L2Nu_TuneCP5_13p6TeV_powheg-pythia8` | `RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2_ext1-v2` | 1,331 |
| Other ttbar decays | `TTtoLNu2Q_TuneCP5_13p6TeV_powheg-pythia8` | `RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2-v2` | 790 |
| Other ttbar decays | `TTtoLNu2Q_TuneCP5_13p6TeV_powheg-pythia8` | `RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2_ext1-v2` | 1,161 |
| Other ttbar decays | `TTtoLNu2Q_TuneCP5_13p6TeV_powheg-pythia8` | `RunIII2024Summer24NanoAODv15-150X_mcRun3_2024_realistic_v2_ext2-v2` | 1,354 |

The extra decay modes broaden background coverage in the BTagMu control region. The five additional QCD bins extend the generated-pT coverage. The extensions increase MC statistics. The six pending W, Z and s-channel single-top samples and the separate ttHcc and ttHbb response samples are outside this D_tqq control production.

[Official first-step configuration](https://github.com/mmarchegiani/mutag-calib/blob/64764f3ebf3f3e93c9ead9ad12035a0c35963d7f/mutag_calib/configs/pt_reweighting/ptreweighting_run3.py#L98-L115) · [Full dataset paths and cross sections](mc_samples_D0_Dtqq_2024.csv)
