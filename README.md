# Analysis workflow for calibration of boosted jets with the mu-tagged method
Repository for the calibration of large-radius jets with the mu-tagged method based on the [PocketCoffea](https://pocketcoffea.readthedocs.io/en/latest/index.html) analysis workflow.

## Installation
This package requires PocketCoffea >=0.9.8 as specified in the requirements.
The recommended running mode is to use the PocketCoffea singularity image available in `/cvmfs/unpacked.cern.ch/gitlab-registry.cern.ch/cms-analysis/general`.
In order to run the mu-tagged method analysis written in PocketCoffea, we create a virtual environment and install both the `PocketCoffea` and `mutag-calib` packages,
by running the following commands:

```bash

# Clone locally the mutag-calib repository
git clone git@github.com:mmarchegiani/mutag-calib.git

#Enter the Singularity image
apptainer shell --bind /afs -B /cvmfs/cms.cern.ch -B /cvmfs/cms-griddata.cern.ch \
         --bind /tmp  --bind /eos/cms/ -B /etc/sysconfig/ngbauth-submit \
         -B ${XDG_RUNTIME_DIR}  --env KRB5CCNAME="FILE:${XDG_RUNTIME_DIR}/krb5cc"  \
         /cvmfs/unpacked.cern.ch/gitlab-registry.cern.ch/cms-analysis/general/pocketcoffea:lxplus-el9-latest

# Create a local virtual environment using the packages defined in the apptainer image
python -m venv --system-site-packages myenv

# Activate the environment
source myenv/bin/activate

# Install mutag-calib in EDITABLE mode
cd mutag-calib
pip install -e .

# Set the PYTHONPATH to make sure the editable mutag-calib installation is picked up
export PYTHONPATH=`pwd`
```

Now the environment is setup. In order to use this environment in the future, just run:
```bash
# Enter the Singularity image
apptainer shell --bind /afs -B /cvmfs/cms.cern.ch -B /cvmfs/cms-griddata.cern.ch \
         --bind /tmp  --bind /eos/cms/ -B /etc/sysconfig/ngbauth-submit \
         -B ${XDG_RUNTIME_DIR}  --env KRB5CCNAME="FILE:${XDG_RUNTIME_DIR}/krb5cc"  \
         /cvmfs/unpacked.cern.ch/gitlab-registry.cern.ch/cms-analysis/general/pocketcoffea:lxplus-el9-latest
# Activate the environment
source myenv/bin/activate

# Set the PYTHONPATH to make sure the editable mutag-calib installation is picked up
cd mutag-calib  # enter the mutag-calib to pick up the installation
export PYTHONPATH=`pwd`
```


> [!TIP]
> 
> To avoid typing the long `apptainer shell` command every time, you can create an alias in your `~/.bashrc` file:
>
> ```bash
> alias sing='apptainer shell --bind /afs -B /cvmfs/cms.cern.ch -B /cvmfs/cms-griddata.cern.ch --bind /tmp --bind /eos/cms/ -B /etc/sysconfig/ngbauth-submit -B ${XDG_RUNTIME_DIR} --env KRB5CCNAME="FILE:${XDG_RUNTIME_DIR}/krb5cc" /cvmfs/unpacked.cern.ch/gitlab-registry.cern.ch/cms-analysis/general/pocketcoffea:lxplus-el9-latest'
> ```
>
> After adding this alias, you can simply type `sing` to enter the Singularity image!

## Workflows
The folder `workflows` contains different PocketCoffea workflows that are needed to perform the analysis.
Here is their description:

- `pt_reweighting.py`: defines the `ptReweightProcessor` to compute the MC-to-data reweighting based on the 3D map in jet ($p_T$, $\eta$, $\tau_{21}$). It needs to be run once to compute the 3D reweighting map, that is then saved and used as a parameter for the next workflows.
- `fatjet_base.py`: defines the `fatjetBaseProcessor` that applies the custom object preselection needed for the calibration, creates all the branches that are counting the number of muons within the AK8 jet and creates branches specific to the taggers.
- `mutag_processor.py`: defines the `mutagAnalysisProcessor` on top of `fatjetBaseProcessor`. It applies the $p_T$ and $M_{SD}$ cuts on the AK8 jet collection and applies the 3D reweighting to MC.
- `mutag_oneMuAK8_processor.py`: defines the `mutagAnalysisOneMuonInAK8Processor` on top of `mutagAnalysisProcessor`. It applies the selection on AK8 jets based on the number of soft muons contained in the AK8 jet (>=1 soft muon within the AK8 jet).

## Analysis steps
### Step 0: produce datasets definitions
The folder `datasets` contains the `datasets_definitions_*.json` files which contain the metadata of all the Run 3 datasets used for the calibration, including DAS names, dataset and sample names, data/MC flag and cross-sections.
These files can be generated using the interactive `dataset-discovery-cli` command of PocketCoffea to query and select datasets interactively directly from DAS.

Datasets to be included for Run 3:

- [x] 2022+2023
- [x] 2024 (`RunIII2024Summer24NanoAODv15` MC, `MINIv6NANOv15` data)
  - MC
    - [x] QCD_MuEnriched
    - [x] V+jets (new HT binning: `Wto2Q-3Jets_Bin-HT-*`, `Zto2Q-4Jets_Bin-HT-*`)
    - [x] Single top fully hadronic and semileptonic
    - [x] ttbar fully hadronic
  - Data
    - [x] BTagMu (eras C to I)
  - MC for systematics
    - [x] QCD_HT
  - Signal (for the signal-shape systematic and validations)
    - [x] ggF HH(4b) (`datasets_definitions_signal_HHbbbb.json`)
    - [ ] ggF HH(bbγγ) and HH(bbττ)
    - [ ] ggH(bb) and ggH(cc)
- [ ] 2025
  - Data
    - [x] BTagMu (eras C to G, `PromptBTVNano`, in `datasets_definitions_DATA_BTagMu_2025.json`)
  - MC
    - [ ] QCD_MuEnriched
    - [ ] V+jets
    - [ ] Single top fully hadronic and semileptonic
    - [ ] ttbar fully hadronic
  - MC for systematics
    - [ ] QCD_HT
  - Signal
    - [ ] HH signals
- [ ] 2026
  - Data
    - [ ] BTagMu
  - MC
    - [ ] QCD_MuEnriched
    - [ ] V+jets
    - [ ] Single top fully hadronic and semileptonic
    - [ ] ttbar fully hadronic
  - MC for systematics
    - [ ] QCD_HT
  - Signal
    - [ ] HH signals

> [!NOTE]
>
> No dedicated 2025 MC is available yet. The 2025 configurations (`mutag_calib/configs/pt_reweighting/ptreweighting_2025.py`, `mutag_calib/configs/fit_templates/fit_templates_HHbbgg_2025_glopart.py`) run the 2025 data against the 2024 MC, reweighted to the 2025 pileup profile. The datacards for this setup are built with the `--combined-years` option of `create_datacards.py`.

⚠️ **Warning:** before entering in the singularity image, you need to run the command to get the GRID certificate:
```bash
voms-proxy-init --rfc --voms cms -valid 192:00
```
Now the GRID certificate is setup and you can enter in the singularity image.

To create json datasets, run the `build-datasets` command for each dataset definition file in the `datasets` folder:
```bash
pocket-coffea build-datasets --cfg datasets/datasets_definitions_DATA_BTagMu_run3.json -o
pocket-coffea build-datasets --cfg datasets/datasets_definitions_QCD_MuEnriched_run3.json -o
pocket-coffea build-datasets --cfg datasets/datasets_definitions_VJets_run3.json -o
pocket-coffea build-datasets --cfg datasets/datasets_definitions_TTto4Q_run3.json -o
pocket-coffea build-datasets --cfg datasets/datasets_definitions_singletop_semileptonic.json -o
pocket-coffea build-datasets --cfg datasets/datasets_definitions_singletop_fullyhadronic.json -o
pocket-coffea build-datasets --cfg datasets/datasets_definitions_singletop_s-channel.json -o
pocket-coffea build-datasets --cfg datasets/datasets_definitions_QCD_HT_run3.json -o
pocket-coffea build-datasets --cfg datasets/datasets_definitions_signal_HHbbbb.json -o
pocket-coffea build-datasets --cfg datasets/datasets_definitions_DATA_BTagMu_2025.json -o
```

Alternatively, the `build_datasets.sh` script in the root of the repository loops over all the `datasets/datasets_definitions*.json` files (note that it restricts the sites to `T[123]_CH_\w+`):
```bash
source build_datasets.sh
```

Restricting the dataset source in Europe (recommended for working from lxplus):
```bash
pocket-coffea build-datasets --cfg datasets/datasets_definitions_DATA_BTagMu_run3.json -o -rs 'T[123]_(FR|IT|DE|BE|CH|UK)_\w+'
pocket-coffea build-datasets --cfg datasets/datasets_definitions_QCD_MuEnriched_run3.json -o -rs 'T[123]_(FR|IT|DE|BE|CH|UK)_\w+'
pocket-coffea build-datasets --cfg datasets/datasets_definitions_VJets_run3.json -o -rs 'T[123]_(FR|IT|DE|BE|CH|UK)_\w+'
pocket-coffea build-datasets --cfg datasets/datasets_definitions_TTto4Q_run3.json -o -rs 'T[123]_(FR|IT|DE|BE|CH|UK)_\w+'
pocket-coffea build-datasets --cfg datasets/datasets_definitions_singletop_semileptonic.json -o -rs 'T[123]_(FR|IT|DE|BE|CH|UK)_\w+'
pocket-coffea build-datasets --cfg datasets/datasets_definitions_singletop_fullyhadronic.json -o -rs 'T[123]_(FR|IT|DE|BE|CH|UK)_\w+'
pocket-coffea build-datasets --cfg datasets/datasets_definitions_singletop_s-channel.json -o -rs 'T[123]_(FR|IT|DE|BE|CH|UK)_\w+'
```

It is recommended to re-run the `build-datasets` command once in a while to update the file list of the datasets, as files from specific sites that are available in a given moment might not be available later on.

For more detailed instructions on how to create datasets in PocketCoffea, please follow [this guide](https://pocketcoffea.readthedocs.io/en/latest/datasets.html#datasets-handling).

Once the json datasets are created, the configuration files have to be updated to run on the newly defined datasets.

### Step 0: update the trigger paths
In order to run the analysis on Run 3 data, the trigger paths specified in the `mutag_calib/configs/params/triggers_run3.yaml` file have to be updated with the Run 3 trigger paths. Trigger paths included:
- [x] `2022_preEE`
- [x] `2022_postEE`
- [x] `2023_preBPix`
- [x] `2023_postBPix`
- [x] `2024`
- [x] `2025`
- [ ] `2026`

### Step 1: compute 3D reweighting based on jet $p_T$, $\eta$, $\tau_{21}$
Run jobs on DATA, QCD, V+jets and top datasets:
```bash
pocket-coffea run --cfg mutag_calib/configs/pt_reweighting/ptreweighting_run3.py -o pt_reweighting -e dask@lxplus -ro mutag_calib/configs/params/run_options.yaml --process-separately 
```

> [!TIP]
> 
> The argument `--process-separately` will save one output .coffea file for each dataset. This is convenient because your processor will often crash on a specific dataset. In order to avoid losing precious CPU time for a single faulty dataset, it is better to save an output file for each dataset and then merge all the files into a single one after processing.
> It is possible to merge datasets belonging to a specific sample while still procesing separately the remaining datasets. This is possible by passing custom run options with the `-ro` argument. For instance, by adding these lines to the `mutag_calib/configs/params/run_options.yaml` file:
> ```yaml
> group-samples:
>   TTto4Q:
>     - "TTto4Q"
>   Vjets:
>     - "VJets"
>   SingleTop:
>     - "SingleTop"
> ```
> Single output files including all data-taking years will be saved: `output_TTto4Q.coffea`, `output_Vjets.coffea` and `output_SingleTop.coffea`. Instead for QCD and DATA, one output file for each dataset and data-taking year will be saved, for example: `output_QCD_PT-170to300_MuEnrichedPt5_Pt-170to300_2023_preBPix.coffea`.
> 

After merging the output files with the `merge-outputs` command, it is possible to plot all the histograms and produce the 3D reweighting map.

Produce the plots of all 1D histograms with:
```bash
cd pt_reweighting
make-plots -i output_all.coffea
```
The plots are saved in the `plots` subfolder. 

Produce 3D reweighting map with:
```bash
python mutag_calib/scripts/compute_3d_reweighting.py -i pt_reweighting/output_all.coffea -o pt_reweighting/3d_reweighting --test
```

### Step 2: Run jobs to produce fit templates in all the tagger categories
To apply the 3D reweighting to the QCD MC sample, it is necessary to include the 3D reweighting maps in the parameters.
For each data taking year, the corresponding file computed in Step 1 has to be specified in the `mutag_calib/configs/params/ptetatau21_reweighting.yaml` parameter file.
Dedicated parameter files can be found in the folder `mutag_calib/configs/params`.
For example, `mutag_calib/configs/params/mutag_calibration.yaml`, is used to specify all the parameters related to the mu-tagged calibration for the HHbbtt analysis. In this file are specified the AK8 taggers to calibrate, the $p_T$ and $M_{SD}$ binning and the tagger working points.
Example:
```yaml
mutag_calibration:
  taggers:
    - particleNet_XbbVsQCD
  pt_binning:
    2022_preEE:
      - [300, 'Inf']
      - [300, 350]
      - [350, 425]
      - [425, 'Inf']
  msd_binning:
    2022_preEE:
      - [40, 'Inf']
      - [80, 170]
  wp:
    2022_preEE:
      particleNet_XbbVsQCD:
        HHbbtt: 0.75
```

Launch jobs to produce fit templates including 3D reweighting of QCD sample (**command specific to the HHbbtt analysis**):
```bash
pocket-coffea run --cfg mutag_calib/configs/fit_templates/fit_templates_HHbbtt.py -o fit_templates_HHbbtt -e dask@lxplus --custom-run-options mutag_calib/configs/params/run_options.yaml --process-separately
```

Similarly for the **HHbbgg analysis**:
```bash
pocket-coffea run --cfg mutag_calib/configs/fit_templates/fit_templates_HHbbgg.py -o fit_templates_HHbbgg -e dask@lxplus --custom-run-options mutag_calib/configs/params/run_options.yaml --process-separately
```

Merge outputs and produce plots with similar commands as in Step 2.

### Step 3: Produce fit shapes and combine datacards
In order to produce the fit shapes and combine datacards for the fit, a dedicated script can be run with the following command:
```bash
python mutag_calib/scripts/create_datacards.py fit_templates/output_all.coffea --years 2022_preEE 2022_postEE 2023_preBPix 2023_postBPix
```
The script will create a folder `fit_templates/datacards` containing a system of subfolders organized by data-taking era, category, $\tau_{21}$ cut and pass/fail regions. The folder will have the following structure:
```bash
├── 2022_postEE
│   ├── msd-30to210_Pt-300toInf_particleNet_XbbVsQCD-HHbbgg
│   │   ├── tau21_0p15
│   │   │   ├── combine_cards.sh
│   │   │   ├── fail
│   │   │   │   ├── datacard.txt
│   │   │   │   └── shapes.root
│   │   │   ├── pass
│   │   │   │   ├── datacard.txt
│   │   │   │   └── shapes.root
│   │   │   └── passfail_ratio.yaml
│   │   ├── tau21_0p30
│   │   │   ├── combine_cards.sh
│   │   │   ├── fail
│   │   │   │   ├── datacard.txt
│   │   │   │   └── shapes.root
│   │   │   ├── pass
│   │   │   │   ├── datacard.txt
│   │   │   │   └── shapes.root
│   │   │   └── passfail_ratio.yaml
│   │   ├── tau21_0p30_reweight
│   │   └── tau21_1p00
```
The datacards for the pass and fail regions of the tagger are stored in separate subfolders of the $\tau_{21}$ folder, `pass` and `fail`.

Datacards are produced for three $\tau_{21}$ cuts: the nominal one (`tau21_0p30`) and the two variations `tau21_0p15` and `tau21_1p00` (no cut). The `tau21_0p30_reweight` folder contains the nominal datacards with the MC reweighted to data in the inclusive pass+fail region, used for the Data / MC reweighting systematic. Only the nominal datacards (`tau21_0p30` and `tau21_0p30_reweight`) contain the profiled $\tau_{21}$ nuisances, and only `tau21_0p30` contains the signal-shape nuisance (see [Systematic uncertainties](#systematic-uncertainties)).

The most relevant options of `create_datacards.py` are:

| Option | Description |
|--------|-------------|
| `--no-tau21-var` | Do not add the profiled `tau21_var_pass` / `tau21_var_fail` shape nuisances (use the external $\tau_{21}$ uncertainty instead). |
| `--sigsyst` | Add the profiled `signal_syst_pass` signal-shape nuisance (needs an HH signal sample in the input file). Disabled by default: it is replaced by the external [signal-proxy systematic uncertainty](#signal-proxy-systematic-uncertainty). `--no-sigsyst` is still accepted and does nothing. |
| `--signal-proxy-variable` | Histogram filled with the signal-proxy reweighting, used to build the alternative fits `tau21_0p30_sigrw` and `tau21_0p30_sigrw_datarw` (default: `<variable>_sigrw`). If it is not in the input file these fits are skipped. |
| `--rebin-max-relerr X` | Merge consecutive bins of each channel until the total MC at the nominal $\tau_{21}$ cut has a relative statistical uncertainty below `X`. The same binning is applied to all processes, data and $\tau_{21}$ points. |
| `-f`, `--filter-category` | Build only the categories whose name contains the given substring. |
| `--category-prefix` | Build only the categories whose name starts with the given prefix (default `msd`). |
| `--combined-years` | Treat all the years as a single measurement (e.g. 2025 data + 2024 MC). |

### Step 4: Run combine fit
In order to run the maximum likelihood fit to extract the AK8 jet scale factors, it is necessary to use the [Combine](https://cms-analysis.github.io/HiggsAnalysis-CombinedLimit/latest/) package. This package is based on RooFit and it runs outside of the Python environment used for the production of the fit templates. A dedicated CMSSW installation needs to be setup to use the Combine statistical tool.

Do a fresh login to a lxplus machine without entering in the PocketCoffea singularity image. If you are in the singularity image, type `exit` to exit the container.
In a clean environment, setup the combine tool following the recommendations in the [Combine documentation](https://cms-analysis.github.io/HiggsAnalysis-CombinedLimit/latest/#combine-v10-recommended-version). The same commands can be found in the `setup_combine.sh` script. You can run it with the following command:
```bash
source setup_combine.sh
```
This will setup a `CMSSW_14_1_0_pre4` installation and build the necessary packages. The installation might take a few minutes.

Once the installation is completed, you can use the newly installed CMSSW environment with the usual command:
```bash
cd CMSSW_14_1_0_pre4/src
cmsenv
cd -
```

Move to the folder of the category and $\tau_{21}$ cut that you are interested to calibrate. A bash script `combine_cards.sh` is provided to combine the datacards in the pass and fail regions. Run the `combine_cards.sh` script with the following command:
```bash
source combine_cards.sh
```
This script will create the Combine workspace file, `workspace.root`, and the combined datacard text file, `datacard_combined.txt`.

Now you can run the usual Combine commands to perform maximum likelihood fits and extract the Xbb scale factors!

Example Combine scripts to extract the SF can be found in the `mutag_calib/scripts/fit` folder. Example:
```bash
combine -M FitDiagnostics -d workspace.root --saveWorkspace \
--name .msd-80to170_Pt-300toInf_particleNet_XbbVsQCD-HHbbtt --cminDefaultMinimizerStrategy 2 \
--robustFit=1 --saveShapes --saveWithUncertainties --saveOverallShapes \
--redefineSignalPOIs=r,SF_c,SF_light --setParameters SF_light=1 --freezeParameters SF_light \
--robustHesse=1 --stepSize=0.001 --X-rtd=MINIMIZER_analytic --X-rtd MINIMIZER_MaxCalls=9999999 \
--cminFallbackAlgo Minuit2,Migrad,0:0.2 --X-rtd FITTER_NEW_CROSSING_ALGO --X-rtd FITTER_NEVER_GIVE_UP --X-rtd FITTER_BOUND
```

Note that the `--redefineSignalPOIs=r,SF_c,SF_light` is added to the combine command in order to perform a fit with 3 POIs to measure the b, c and light SFs simultaneously. For the calibration of bb taggers such as `ParticleNetXbbVsQCD`, it is sometimes necessary to freeze the light SF by adding `--setParameters SF_light=1 --freezeParameters SF_light`, since in the pass region of this tagger the light jets are negligible and the light SF cannot be measured.

#### Systematic uncertainties

The script create_datacards.py defines the following systematic uncertainties in the datacards:

| Systematic uncertainty       | Description                                                                                       |
|-----------------------------|---------------------------------------------------------------------------------------------------|
| lumi                        | Integrated luminosity uncertainty (lnN) applied to all MC processes, year-dependent value.       |
| pileup                      | Shape uncertainty associated to pileup reweighting of MC.                                         |
| QCD_MuEnriched_ratio        | Shape uncertainty accounting for the difference between QCD simulation in Pythia / Madgraph. |
| sf_partonshower_isr         | Shape uncertainty from initial-state radiation (ISR) parton-shower variations.                          |
| sf_partonshower_fsr         | Shape uncertainty from final-state radiation (FSR) parton-shower variations.                            |
| AK8PFPuppi_JER              | Shape uncertainty from AK8 PFPuppi jet energy resolution (JER) variations.                              |
| AK8PFPuppi_JES_Total        | Shape uncertainty from AK8 PFPuppi total jet energy scale (JES) variations.                             |
| tau21_var_pass, tau21_var_fail | Profiled shape uncertainty on the choice of the tau21 cut, one uncorrelated nuisance per region. Only in the nominal (tau21 < 0.3) datacards. Disabled with `--no-tau21-var`. |
| signal_syst_pass            | Shape uncertainty on the b process in the pass region, accounting for the shape difference between the signal and its proxy. Only in the nominal (tau21 < 0.3) datacards. Disabled by default, enabled with `--sigsyst`. |

The `light_norm` and `c_norm` lnN uncertainties are no longer included in the datacards.

**Profiled $\tau_{21}$ uncertainty (`tau21_var_pass`, `tau21_var_fail`).** The dependence of the SF on the $\tau_{21}$ cut is included in the fit as a shape nuisance, as an alternative to the external $\tau_{21}$ uncertainty described below. For each MC process, the Down and Up templates are the templates obtained with $\tau_{21}$ < 0.15 and $\tau_{21}$ < 1.0 (no cut), rescaled to the nominal yield of the process, so that the variation is shape-only. The pass and fail regions have separate nuisance parameters. In the reweighted datacards the same data/MC weights of the nominal cut are applied to the varied templates.

**Signal-shape uncertainty (`signal_syst_pass`).** The b-flavour QCD component is used as a proxy of the signal (e.g. HH→4b), and this nuisance covers the difference between the two shapes of the fit variable. The Up template is the b template reweighted bin by bin with the ratio of the normalized signal and proxy shapes, where the signal shape is taken without any $\tau_{21}$ cut. The Down template is the mirrored one (2 × nominal − Up, clipped at zero). Both are rescaled to the nominal yield. To limit the effect of MC fluctuations, the ratio is computed on groups of consecutive bins in which both the signal and the proxy have a relative statistical uncertainty below 30% (or below the value passed to `--rebin-max-relerr`). The nuisance is applied to the pass region only and is not included in the reweighted datacards. The signal samples are those with `HH` in the sample name, and they need to be in the input `.coffea` file.

In addition, the following "external" systematic uncertainties are summed in quadrature to the SF obtained from the Combine fit:

| External systematic uncertainty       | Description                                                                                       |
|-----------------------------|---------------------------------------------------------------------------------------------------|
| tau21                        | Maximum difference between the nominal SF (tau21 < 0.3) and any of the alternative SF (tau21 < 0.15, 1.0), to account for the dependence on the tau21 cut. Alternative to the profiled `tau21_var_pass` / `tau21_var_fail` nuisances: use one or the other, not both.        |
| Data / MC reweighting                        | Difference between the nominal SF (tau21 < 0.3) and the SF obtained by reweighting the fit variable in the inclusive pass+fail region, to account for the residual mismodelling in the fit variable. Always included.        |
| Signal-proxy                        | Largest difference between the nominal SF (tau21 < 0.3) and the SFs of the two alternative fits `sigrw` and `sigrw_datarw`, to account for the difference in shape between the signal and the proxy (see [Signal-proxy systematic uncertainty](#signal-proxy-systematic-uncertainty)). Included whenever the alternative fits are available.        |

The treatment of the $\tau_{21}$ uncertainty is chosen with the `--error-method` option of `make_SFs_plots.py` (see [Step 5](#step-5-save-the-scale-factors-in-a-json-file)):

- `internalised` (default): the $\tau_{21}$ uncertainty is the profiled nuisance, already contained in the fit error, and nothing is added. In this case only the nominal point needs to be fitted, and the `--only-nominal` option of `run_fit_results.py` and `run_all_combine_plots.py` skips the other $\tau_{21}$ folders.
- `tau21`: the external $\tau_{21}$ uncertainty is added in quadrature. The datacards should then be built with `--no-tau21-var`, all the $\tau_{21}$ points have to be fitted, and the varied cuts have to be listed in `TAU21_VALUES` at the top of `make_SFs_plots.py` (by default it contains only the nominal 0.30, which gives a zero external uncertainty).

### Step 5: Save the scale factors in a JSON file
Once the fits have run in all the categories (e.g. with `mutag_calib/scripts/run_fit_results.py`), the script `make_SFs_plots.py` collects the `fitResults.json` files, produces the SF plots and LaTeX tables, and saves the scale factors in a [correctionlib](https://cms-nanoaod.github.io/correctionlib/) JSON file:
```bash
python mutag_calib/scripts/make_SFs_plots.py fit_templates/datacards -o plots_SF --SF-type b \
    --error-method internalised \
    --wp-config mutag_calib/configs/params/mutag_calibration_HHbbbb_2024.yaml --config-year 2024
```
The categories to be combined into one set of SFs are defined in the `ALLOWED_CATEGORIES_SF_PLOT` dictionary in `mutag_calib/scripts/allowed_categories.py`: one JSON file is saved for each entry of the dictionary. The same file defines `ALLOWED_CATEGORIES`, the list of categories processed by `run_combine_cards.py`, `run_fit_results.py` and `run_all_combine_plots.py`.

The output file is `bbtag_AK8_scale_factors_for_<tagger>_<collection>_<error-method>.json` (a gzipped copy is saved next to it) and contains two corrections:

| Correction | Inputs | Output |
|------------|--------|--------|
| `<tagger>_<SF-type>_wp_values` | `working_point` | Lower edge of the tagger score window of the working point, read from the `--wp-config` file. |
| `<tagger>_<SF-type>_<collection>` | `systematic`, `working_point`, `pt` | Scale factor. |

The `systematic` input can be `central`, `up` / `down` (total uncertainty: fit, Data / MC reweighting, signal-proxy and the chosen $\tau_{21}$ method summed in quadrature), or one of the single components `up_rew` / `down_rew`, `up_sigproxy` / `down_sigproxy`, `up_tau21` / `down_tau21` and `up_internalised` / `down_internalised`. Outside the calibrated $p_T$ range and working points the SF is 1.0 with an uncertainty of 15% for the b SF and 40% for the c SF.


## Signal-proxy systematic uncertainty

The method assumes that the SFs measured on the g→bb proxy can be applied to a boosted signal (e.g. HH→4b), which holds if the tagger score has a similar shape in the signal and in the proxy. The residual difference is covered by an external systematic uncertainty, defined from two alternative fits at the nominal $\tau_{21}$ cut:

| Fit | Folder | MC | Data |
|-----|--------|----|------|
| nominal | `tau21_0p30` | nominal | nominal |
| `sigrw` | `tau21_0p30_sigrw` | b+bb jets of all the MC samples reweighted to the signal in the ($m_{SV}$, tagger score) plane | nominal |
| `sigrw_datarw` | `tau21_0p30_sigrw_datarw` | as `sigrw` | reweighted in $m_{SV}$ to the reweighted MC in the inclusive pass+fail region, so that data/MC = 1 before the fit and only the difference in tagging efficiency is measured |

The uncertainty is the envelope of the two, max(|SF(`sigrw`) − SF(nominal)|, |SF(`sigrw_datarw`) − SF(nominal)|), and is summed in quadrature with the other uncertainties by `make_SFs_plots.py`.

The 2D map is computed for each $p_T$ bin from **normalized** distributions,

$$w(m_{SV}, s) = \frac{S(m_{SV}, s)/\sum S}{P(m_{SV}, s)/\sum P},$$

where $S$ is the signal (no muon tagging, no trigger and no $\tau_{21}$ requirement) and $P$ is the b+bb MC after the 3D ($p_T$, $\eta$, $\tau_{21}$) reweighting, with muon tagging and $\tau_{21}$ < 0.30. It therefore corrects only the shape and conserves the number of b+bb jets in the pass+fail region. The jets without SV ($m_{SV}$ underflow) are a bin of the map. Where the proxy statistics is not sufficient the weight falls back to the 1D ratio in the tagger score, and the weights are clipped (`--max-weight`). The data weights of `sigrw_datarw` are 1D in $m_{SV}$ and are the same for pass and fail: a 2D reweighting of data would force SF = 1 by construction.

The configuration files are in `mutag_calib/configs/signal_proxy`:

```bash
# 1. (mSV, score, tau21 cut) histograms of the signal target and of the proxy MC + data, in several binnings
pocket-coffea run --cfg mutag_calib/configs/signal_proxy/signal_target_HHbbbb_2024.py -o signal_target -e dask@lxplus -ro mutag_calib/configs/params/run_options.yaml
pocket-coffea run --cfg mutag_calib/configs/signal_proxy/proxy_2d_HHbbbb_2024.py -o proxy_2d -e dask@lxplus -ro mutag_calib/configs/params/run_options.yaml --process-separately
pocket-coffea merge-outputs -i proxy_2d -o proxy_2d/output_all.coffea   # if needed

# 2. correlation between mSV and tagger score, and test of a 1D (mSV-only) reweighting
python mutag_calib/scripts/signal_proxy_correlation.py --proxy proxy_2d/output_all.coffea --signal signal_target/output_all.coffea -o signal_proxy_correlation

# 3. reweighting map (correctionlib), with the diagnostic and closure plots. The binning is chosen with --binning
#    (fine, binA, binB, binC, defined in mutag_calib/configs/fatjet_base/custom/signal_proxy.py) or by rebinning the
#    fine histogram with --rebin-msv / --score-edges
python mutag_calib/scripts/compute_signal_proxy_reweighting.py --proxy proxy_2d/output_all.coffea --signal signal_target/output_all.coffea \
    -o mutag_calib/configs/params/signal_proxy_reweighting/HHbbbb --binning binA

# 4. fit templates with the additional "_sigrw" histograms. The map is set in
#    mutag_calib/configs/params/signal_proxy_reweighting_HHbbbb.yaml
pocket-coffea run --cfg mutag_calib/configs/signal_proxy/fit_templates_HHbbbb_2024_signal_proxy.py -o fit_templates_signal_proxy -e dask@lxplus -ro mutag_calib/configs/params/run_options.yaml --process-separately

# 5. data/MC plots in all the categories: nominal, after the MC reweighting, after the MC + data reweighting
python mutag_calib/scripts/plot_signal_proxy_datamc.py fit_templates_signal_proxy/output_all.coffea -o plots_signal_proxy --year 2024

# 6. datacards (nominal + alternative fits), fits and scale factors as in Steps 3 to 5
python mutag_calib/scripts/create_datacards.py fit_templates_signal_proxy/output_all.coffea --years 2024
```

The 2D reweighting is applied in `mutagAnalysisProcessor` on top of the 3D reweighting, only to the histograms listed in the workflow option `histograms_to_reweigh_signal_proxy`: the nominal and the reweighted templates are stored in the same output file. Since the data of `sigrw_datarw` are weighted, the statistical uncertainty of that fit is only approximate: only its central value is used.


## Simultaneous fit of the Loose/Medium/Tight working points

Steps 3 to 5 above calibrate **one** working point at a time, with a two-region
pass/fail fit per WP. The simultaneous fit measures all three GloParT working
points in a single likelihood instead.

### The four exclusive score slices

The WP tiers are **exclusive** slices of the tagger score, so the six per-WP
regions contain only **four** distinct event samples:

| slice | score range | per-WP regions it appears in |
|-------|-------------|------------------------------|
| A     | `(-Inf, L)` | Loose-fail                   |
| B     | `[L, M)`    | Loose-pass  = Medium-fail    |
| C     | `[M, T)`    | Medium-pass = Tight-fail     |
| D     | `[T, Inf)`  | Tight-pass                   |

One channel is built per slice, with the WP dependence carried by the rate
parameters, so a single fit over the four channels picks up the correlations
between the regions.

### The model

With `f_A..f_D` the MC fractions of a flavour in the four slices, `SF_X` scales
the exclusive slice that WP X opens, and slice A absorbs the compensation that
keeps the total flavour yield fixed:

```
A: (1 - SF_L*f_B - SF_M*f_C - SF_T*f_D) / f_A     B: SF_L     C: SF_M     D: SF_T
```

Three scale factors per flavour float together, which is the point: slice D
feeds all three WPs, so only a simultaneous fit gives the **SF-to-SF
covariance**, and every nuisance is automatically correlated across the WPs
because there is a single card.

These are **not** the cumulative `eff(score >= X)` scale factors usually quoted.
The two bases are a linear reparametrisation of one another.

> **POI naming.** The b-flavour parameter is `SF_b`, never `r`. Combine's default
> physics model always creates its own POI named `r` and applies it to every
> signal process, so a datacard rate parameter also called `r` scales the signal
> twice. The generated `run_fit.sh` freezes `r` at 1 and redefines the POIs.

### Running it

Build the datacards from the same Step 2 output used by `create_datacards.py`:

```bash
python mutag_calib/scripts/create_datacards_simultaneousWP.py fit_templates/output_all.coffea \
    --years 2017 2018 -o fit_templates/datacards_simultaneousWP
```

Each leaf contains the four slice datacards plus `combine_cards.sh`,
`run_fit.sh`, `wp_efficiencies.yaml` and `pois.yaml`:

```bash
2017/globalParT3mass-80to170_Pt-300to400_globalParT3_XbbVsQCDTopW-simultaneousWP/tau21_0p30/
├── Loose-fail/{datacard.txt,shapes.root}
├── Loose-pass/{datacard.txt,shapes.root}
├── Medium-pass/{datacard.txt,shapes.root}
├── Tight-pass/{datacard.txt,shapes.root}
├── combine_cards.sh        # combineCards.py + text2workspace.py
├── run_fit.sh              # combine -M FitDiagnostics with the right POIs
├── wp_efficiencies.yaml    # MC slice fractions and cumulative efficiencies
└── pois.yaml               # SF definition and POI names
```

Then, from a `cmsenv` shell with Combine set up (see Step 4), drive the whole
tree and collect the results:

```bash
python mutag_calib/scripts/run_simultaneousWP_fits.py fit_templates/datacards_simultaneousWP
```

This runs `combine_cards.sh`, `run_fit.sh` and
`extract_fit_results_simultaneousWP.py` in every leaf, then concatenates the
per-category `fitResults.csv` into one summary table. Useful flags:
`--only <pattern>` to re-run a subset, `--missing-only` to resume, `--list` to
see what would run.

Fitted POIs are `SF_b_Loose`, `SF_b_Medium`, `SF_b_Tight` (and the c
equivalents); their correlations come from the `fitDiagnostics` covariance.

### Plots and final scale factors

```bash
# pre/post-fit distributions, four channels per category
python mutag_calib/scripts/run_all_combine_plots_simultaneousWP.py \
    fit_templates/datacards_simultaneousWP -o plots_simultaneousWP

# scale factors with the full uncertainty budget (fit + tau21 + reweighting)
python mutag_calib/scripts/make_SFs_plots_simultaneousWP.py \
    fit_templates/datacards_simultaneousWP -o plots_SF --SF-type b

# SF vs pT and vs the tau21 cut, from the summary CSV
python mutag_calib/scripts/plot_SFs_simultaneousWP.py ALL_FIT_RESULTS_simultaneousWP.csv \
    -o plots_SF --tau21 0.30
```

The uncertainty budget is the same as for the per-WP workflow (see the table in
Step 4), with one difference: the fit errors are MINOS profile-likelihood
intervals and genuinely asymmetric, so the up and down sides are propagated
separately all the way to the total.
