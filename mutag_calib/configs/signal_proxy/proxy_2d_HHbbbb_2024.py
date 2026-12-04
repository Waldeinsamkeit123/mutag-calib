# Signal-proxy study, step 1 (proxy side).
# Fill the (mSV, tagger score, tau21 cut) histograms of the mu-tagged proxy MC (split by flavor) and of data,
# after the 3D (pt, eta, tau21) reweighting, in the pass+fail inclusive pt bins of the calibration.
# The output is used, together with the output of signal_target_HHbbbb_2024.py, by:
#   - scripts/compute_signal_proxy_reweighting.py : 2D reweighting map of the b+bb MC to the signal
#   - scripts/signal_proxy_correlation.py         : correlation between mSV and tagger score
from pocket_coffea.utils.configurator import Configurator
from pocket_coffea.lib.cut_functions import get_nObj_min, get_HLTsel, get_nPVgood, goldenJson, eventFlags
from pocket_coffea.parameters.cuts import passthrough
from pocket_coffea.lib.categorization import CartesianSelection, MultiCut

from pocket_coffea.lib.calibrators.common.common import JetsCalibrator
from mutag_calib.lib.calibrators import FixedJetsSoftdropMassCalibrator as JetsSoftdropMassCalibrator
from pocket_coffea.lib.weights.common.common import common_weights
from pocket_coffea.parameters.histograms import *
import mutag_calib
from mutag_calib.configs.fatjet_base.custom.cuts import get_nObj_minmsd, get_flavor, get_ptbin, get_msdbin
from mutag_calib.configs.fatjet_base.custom.weights import SF_trigger_prescale
from mutag_calib.configs.fatjet_base.custom.signal_proxy import signal_proxy_hists, msv_axis
import mutag_calib.workflows.mutag_oneMuAK8_processor as workflow
from mutag_calib.workflows.mutag_oneMuAK8_processor import mutagAnalysisOneMuonInAK8Processor
import numpy as np
import os

localdir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Directory of the dataset definitions. The default files point to the internal PSI T3 door:
# to run from outside PSI (e.g. lxplus) set MUTAG_DATASETS_DIR=datasets/t3se01 (same files, external door t3se01.psi.ch)
datasets_dir = os.environ.get("MUTAG_DATASETS_DIR", "datasets")

# Loading default parameters
from pocket_coffea.parameters import defaults
default_parameters = defaults.get_default_parameters()
defaults.register_configuration_dir("config_dir", localdir+"/params")

parameters = defaults.merge_parameters_from_files(default_parameters,
                                                f"{localdir}/params/object_preselection_HHbbbb.yaml",
                                                f"{localdir}/params/jets_calibration.yaml",
                                                f"{localdir}/params/triggers_run3.yaml",
                                                f"{localdir}/params/triggers_prescales_run3.yaml",
                                                f"{localdir}/params/ptetatau21_reweighting_HHbbbb.yaml",
                                                f"{localdir}/params/mutag_calibration_HHbbbb_2024.yaml",
                                                f"{localdir}/params/plotting_style.yaml",
                                                update=True)

samples = [
    "QCD_Madgraph",
    "QCD_MuEnriched",
    "DATA_BTagMu",
    "VJets",
    "TTto4Q",
    "SingleTop",
]

subsamples = {}
for s in filter(lambda x: 'DATA_BTagMu' not in x, samples):
    subsamples[s] = {f"{s}_{f}" : [get_flavor(f)] for f in ['l', 'c', 'b', 'cc', 'bb']}

year = "2024"
taggers = parameters["mutag_calibration"]["taggers"]
pt_binning = parameters["mutag_calibration"]["pt_binning"][year]
msd_binning = parameters["mutag_calibration"]["msd_binning"][year]
wp_dict = parameters["mutag_calibration"]["wp"][year]

coll = "FatJetGood"
variables = {}
variables[f"{coll}_pt"] = HistConf([Axis(name=f"{coll}_pt", coll=coll, field="pt",
                                         label=r"FatJet $p_{T}$ [GeV]", bins=list(range(250, 1010, 10)))])
variables[f"{coll}_msoftdrop"] = HistConf([Axis(name=f"{coll}_msoftdrop", coll=coll, field="msoftdrop",
                                                label=r"FatJet $m_{SD}$ [GeV]", bins=list(range(0, 410, 10)))])
variables[f"{coll}_tau21"] = HistConf([Axis(name=f"{coll}_tau21", coll=coll, field="tau21",
                                            label=r"FatJet $\tau_{21}$", bins=np.round(np.linspace(0, 1, 21), 2).tolist())])
variables[f"{coll}_logsumcorrSVmass"] = HistConf([msv_axis(42, coll)])
for tagger in taggers:
    variables[f"{coll}_{tagger}"] = HistConf([Axis(name=f"{coll}_{tagger}", coll=coll, field=tagger,
                                                   label=f"FatJet {tagger} score", bins=np.linspace(0, 1, 101).tolist())])
    # (mSV, score, tau21 cut) histograms in the different binnings
    variables.update(**signal_proxy_hists(tagger, wp_dict[tagger], coll=coll))

# All the jet histograms are corrected by the 3D (pt, eta, tau21) reweighting (QCD only)
workflow_options = {
    "histograms_to_reweigh" : {
        "by_pos" : {
            "all" : [name for name in variables.keys() if name.startswith("FatJetGood_")]
        }
    }
}

# Categories: pass+fail inclusive bins in msoftdrop and pt (no tagger cut).
# The tau21 cut is applied offline on the coarse tau21 axis of the histograms.
cuts_pt, cuts_names_pt = [], []
for pt_low, pt_high in pt_binning:
    cuts_pt.append(get_ptbin(pt_low, pt_high))
    cuts_names_pt.append(f'Pt-{pt_low}to{pt_high}')

cuts_msd, cuts_names_msd = [], []
for msd_low, msd_high in msd_binning:
    cuts_msd.append(get_msdbin(msd_low, msd_high))
    cuts_names_msd.append(f'msd-{msd_low}to{msd_high}')

multicuts = [
    MultiCut(name="msd", cuts=cuts_msd, cuts_names=cuts_names_msd),
    MultiCut(name="pt", cuts=cuts_pt, cuts_names=cuts_names_pt),
]

common_cats = {
    "inclusive" : [passthrough],
}

cfg = Configurator(
    parameters = parameters,
    datasets = {
        "jsons": [f"{datasets_dir}/skimmed_dataset_definition_madgraph.json",
                  f"{datasets_dir}/skimmed_dataset_definition_VJets2024.json",
                  f"{datasets_dir}/skimmed_dataset_definition_2024.json",
                  f"{datasets_dir}/skimmed_dataset_definition.json"],
        "filter" : {
            "samples": samples,
            "samples_exclude" : [],
            "year": [year]
        },
        "subsamples": subsamples
    },

    workflow = mutagAnalysisOneMuonInAK8Processor,
    workflow_options = workflow_options,

    skim = [get_nPVgood(1),
            eventFlags,
            goldenJson,
            get_nObj_min(1, 200., "FatJet"),
            get_nObj_minmsd(1, 30., "FatJet"),
            get_nObj_min(1, 3., "Muon"),
            get_HLTsel()],

    preselections = [get_nObj_min(1, parameters.object_preselection["FatJet"]["pt"], "FatJetGood")],
    categories = CartesianSelection(multicuts=multicuts, common_cats=common_cats),

    weights_classes = common_weights + [SF_trigger_prescale],
    weights = {
        "common": {
            "inclusive": ["genWeight","lumi","XS","sf_trigger_prescale",
                          "pileup"],
            "bycategory" : {
            }
        },
        "bysample": {
        }
    },

    calibrators = [JetsCalibrator, JetsSoftdropMassCalibrator],
    # No systematic variations: only the nominal shapes are needed to derive the map
    variations = {
        "weights": {
            "common": {
                "inclusive": [],
                "bycategory" : {
                }
            },
            "bysample": {
            }
        },
    },

    variables = variables,

    columns = {}
)

# Registering custom functions
import cloudpickle
cloudpickle.register_pickle_by_value(workflow)
cloudpickle.register_pickle_by_value(mutag_calib)
