"""First PocketCoffea pass for the 2024 D_tqq control sample."""
from importlib.resources import files
from pathlib import Path

from omegaconf import OmegaConf
from pocket_coffea.lib.cut_definition import Cut
from pocket_coffea.lib.cut_functions import eventFlags, get_HLTsel, get_nObj_min, get_nPVgood, goldenJson
from pocket_coffea.lib.hist_manager import Axis, HistConf
from pocket_coffea.lib.weights.common.common import common_weights
from pocket_coffea.parameters.cuts import passthrough
from pocket_coffea.parameters.histograms import fatjet_hists
from pocket_coffea.utils.configurator import Configurator

from mutag_calib.configs.fatjet_base.custom.cuts import get_flavor, get_nObj_minmsd, get_tau21
from mutag_calib.configs.fatjet_base.custom.weights import SF_trigger_prescale
from mutag_calib.lib.calibrators import FixedJetsSoftdropMassCalibrator
from ttHcc_calib.calibration import PepperAK8Calibrator
from ttHcc_calib.processors.reweighting import DtqqReweightProcessor

HERE = Path(__file__).resolve().parent
DATASETS = HERE.parent / "datasets"
PT_PLOT_EDGES = range(250, 1010, 10)


def region_mask(events, params, **kwargs):
    return events.FatJetGood.region == params["code"]


def histograms(binning):
    def axis(field, label, edges):
        return Axis(field=field, coll="FatJetGood", name=f"FatJetGood_{field}",
                    label=label, type="variable", bins=list(edges))

    position = Axis(field="pos", coll="FatJetGood", name="FatJetGood_pos",
                    label="Pre-tag jet position", type="int", start=0, stop=2)
    pt = axis("pt", r"$p_T$ [GeV]", binning.pt)
    eta = axis("eta", r"$\eta$", binning.eta)
    tau = axis("tau21", r"$\tau_{21}$", binning.tau21)
    fine_tau = axis("tau21", r"$\tau_{21}$", binning.tau21_fine)
    score_edges = [i / 50 for i in range(51)]
    components = ["globalParT3_" + name for name in ("Xbb", "Xcc", "QCD", "TopbWqq")]
    return {
        **fatjet_hists(coll="FatJetGood", fields=["phi", "mass"]),
        "FatJetGood_pt_eta": HistConf([position, pt, eta]),
        "FatJetGood_pt_eta_tau21": HistConf([position, pt, eta, tau]),
        "FatJetGood_pt_eta_tau21_bintau05": HistConf([position, pt, eta, fine_tau]),
        "FatJetGood_pt": HistConf([axis("pt", r"FatJet $p_T$ [GeV]", PT_PLOT_EDGES)]),
        "FatJetGood_eta": HistConf([eta]),
        "FatJetGood_tau21": HistConf([fine_tau]),
        "FatJetGood_mreg_X2p": HistConf([axis("mreg_X2p", "X2p mass [GeV]", range(40, 221, 5))]),
        "FatJetGood_msoftdrop": HistConf([axis("msoftdrop", "Soft-drop mass [GeV]", range(0, 411, 10))]),
        "FatJetGood_msoftdrop_raw": HistConf([axis("msoftdrop_raw", "Soft-drop mass before calibration [GeV]", range(0, 401, 10))]),
        "FatJetGood_Dtqq": HistConf([axis("Dtqq", r"$D_{tqq}$", score_edges)]),
        "FatJetGood_ptrel_leadmuon": HistConf([Axis(name="FatJetGood_ptrel_leadmuon", coll="FatJetGood",
            field="ptrel_leadmuon", label=r"Leading muon $p_{T}^{rel}$ [GeV]", bins=80, start=0, stop=40)]),
        "FatJetGood_D0": HistConf([axis("D0", r"$D_0$", score_edges)]),
        "FatJetGood_BBvsCC": HistConf([axis("BBvsCC", "BB vs CC", score_edges)]),
        **{f"FatJetGood_{name}": HistConf([axis(name, name, score_edges)]) for name in components},
    }


def make_config(filesets=None, *, signal_response=False, probe_table=False):
    """Construct the analysis config; pass PocketCoffea filesets to run an explicit subset."""
    local = OmegaConf.load(HERE / "2024.json")
    upstream = [OmegaConf.load(files("mutag_calib") / name) for name in local.pop("mutag_parameter_files")]
    params = OmegaConf.merge(*upstream, local, OmegaConf.load(HERE / "jme_2024.json"))
    style = OmegaConf.load(files("pocket_coffea.parameters") / "plotting_style.yaml").plotting_style
    style.plot_upper_label.by_year = {"2024": params.lumi.picobarns["2024"].tot / 1000}
    params.plotting_style = style
    cuts = params.ttHcc.skim
    skim = [
        get_nPVgood(cuts.good_pv), eventFlags, goldenJson,
        get_nObj_min(1, cuts.fatjet_pt, "FatJet"),
        get_nObj_minmsd(1, cuts.fatjet_msoftdrop, "FatJet"),
        get_nObj_min(1, cuts.muon_pt, "Muon"),
    ]
    if signal_response:
        catalog = "signal_response_2024.json"
        samples = ["ttHcc", "ttHbb"]
        weights = params.ttHcc.signal_response_weights
    else:
        catalog = "2024.json"
        samples = ["QCD_MuEnriched", "VJets", "TTto4Q", "TTbar", "SingleTop"]
        weights = params.ttHcc.weights
        skim.append(get_HLTsel())

    categories = {"inclusive": [passthrough], "tau030": [get_tau21(params.ttHcc.tau21_wp)]}
    for name, code in DtqqReweightProcessor.region_codes.items():
        categories[name] = [Cut(name=name, params={"code": code}, function=region_mask, collection="FatJetGood")]
    cfg = Configurator(
        workflow=DtqqReweightProcessor,
        workflow_options={"probe_table": probe_table},
        parameters=params,
        datasets={
            "jsons": [str(DATASETS / catalog)],
            "subsamples": {sample: {flavor: [get_flavor(flavor)] for flavor in ("l", "c", "b", "cc", "bb")}
                           for sample in samples},
        },
        skim=skim,
        preselections=[get_nObj_min(1, coll="Probe")],
        categories=categories,
        calibrators=[PepperAK8Calibrator, FixedJetsSoftdropMassCalibrator],
        weights_classes=common_weights + [SF_trigger_prescale],
        weights={"common": {"inclusive": list(weights)}},
        variations={"weights": {"common": {"inclusive": []}}, "shape": {"common": {"inclusive": []}}},
        variables=histograms(params.ttHcc.binning),
    )
    if filesets is not None:
        cfg.set_filesets_manually(filesets)
    return cfg


cfg = make_config()
