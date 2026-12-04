# Signal-proxy study, step 1 (signal side).
# Fill the (mSV, tagger score, tau21 cut) histograms of the signal jets WITHOUT muon tagging, trigger
# and tau21 requirements, in the same msoftdrop and pt bins of the calibration.
# This is the target shape of the signal-proxy reweighting (see proxy_2d_HHbbbb_2024.py).
from pocket_coffea.utils.configurator import Configurator
from pocket_coffea.lib.cut_functions import get_nObj_min, get_nPVgood, goldenJson, eventFlags
from pocket_coffea.parameters.cuts import passthrough
from pocket_coffea.lib.categorization import CartesianSelection, MultiCut

from pocket_coffea.lib.calibrators.common.common import JetsCalibrator
from mutag_calib.lib.calibrators import FixedJetsSoftdropMassCalibrator as JetsSoftdropMassCalibrator
from pocket_coffea.lib.weights.common.common import common_weights
from pocket_coffea.parameters.histograms import *
import mutag_calib
from mutag_calib.configs.fatjet_base.custom.cuts import get_nObj_minmsd, get_ptbin, get_msdbin
from mutag_calib.configs.fatjet_base.custom.signal_proxy import signal_proxy_hists, msv_axis
# Processor without the muon tagging requirement on the AK8 jets
import mutag_calib.workflows.mutag_processor as workflow
from mutag_calib.workflows.mutag_processor import mutagAnalysisProcessor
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
                                                f"{localdir}/params/mutag_calibration_HHbbbb_2024.yaml",
                                                f"{localdir}/params/plotting_style.yaml",
                                                update=True)

samples = [
    "GluGluHHto4B_Par-c2-0p00-kl-1p00-kt-1p00_TuneCP5_13p6TeV_powheg-pythia8",
]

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

# No histogram is reweighted: the 3D (pt, eta, tau21) reweighting is a data/MC correction of the QCD proxy
workflow_options = {
    "histograms_to_reweigh" : {
        "by_pos" : {}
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
        "jsons": [f"{datasets_dir}/signal_GluGluHHto4B_Par_boosted_skimmed_2024.json"],
        "filter" : {
            "samples": samples,
            "samples_exclude" : [],
            "year": [year]
        },
        "subsamples": {}
    },

    workflow = mutagAnalysisProcessor,
    workflow_options = workflow_options,

    skim = [get_nPVgood(1),
            eventFlags,
            goldenJson,
            get_nObj_min(1, 200., "FatJet"),
            get_nObj_minmsd(1, 30., "FatJet")],  # no muon and no trigger requirement on the signal

    preselections = [get_nObj_min(1, parameters.object_preselection["FatJet"]["pt"], "FatJetGood")],
    categories = CartesianSelection(multicuts=multicuts, common_cats=common_cats),

    weights_classes = common_weights,
    weights = {
        "common": {
            "inclusive": ["genWeight","lumi","XS","pileup"],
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
