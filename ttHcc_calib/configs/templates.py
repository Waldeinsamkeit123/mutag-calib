"""Second PocketCoffea pass and MC-only JES/JER map inputs."""
import json
from pathlib import Path

from omegaconf import OmegaConf
from pocket_coffea.lib.hist_manager import Axis, HistConf

from ttHcc_calib.configs import reweighting
from ttHcc_calib.calibration import PepperAK8Calibrator
from ttHcc_calib.processors.templates import DtqqTemplateProcessor, MAP_DIAGNOSTICS, SHAPE_LABELS

CONFIG = Path(__file__).with_name("templates_2024.json")
COLL = "FatJetGood"


def _variables(variables, tpl):
    def field(name, label, bins, start=None, stop=None, *, axis_name=None):
        return Axis(name=axis_name or name, field=name, coll=COLL, label=label,
                    bins=bins, start=start, stop=stop)

    def sliced(name, label, edges, col):
        return field(col, label, [float(x) for x in edges], axis_name=name)

    def integer(name, label, stop):
        return Axis(name=name, field=name, coll=COLL, label=label, type="int", start=0, stop=stop)

    pos = integer("pos", "Pre-tag jet position", 2)
    pt = sliced("template_pt", r"$p_T$ [GeV]", tpl.pt, "pt")
    msd = sliced("msoftdrop_slice", r"$m_{SD}$ [GeV]", tpl.msoftdrop, "msoftdrop")
    tau = field("tau21", r"$\tau_{21}$", list(tpl.tau21))
    logsv = field("logsumcorrSVmass", r"$\log(m(\sum p^{\mathrm{corr}}_{\mathrm{SV}})/\mathrm{GeV})$",
                  *tpl.sv_logmass)
    status = integer("sv_status", "SV status", 5)
    tail = integer("pt_tail", "AK8 high pT tail", 2)
    stats_axes = [pos, pt, msd, status, tail]
    fields = (
        tau, logsv,
        field("globalParT3_XbbVsQCDTopW", r"GloParT3 $X_{bb}$ vs QCD+Top+W", [i / 50 for i in range(51)]),
        field("globalParT3_mass", "GloParT3 generic regressed mass [GeV]", 41, 0, 410),
        integer("nSVMatchedToFatJetGood", "Matched SV count", 14),
        integer("nMuonGoodMatchedToFatJetGood", "Matched muon count", 8),
        field("muon_pt", r"Leading matched muon $p_T$ [GeV]", 60, 0, 120),
        field("muon_eta", r"Leading matched muon $\eta$", 48, -2.4, 2.4),
    )
    for axis in fields:
        variables[f"{COLL}_{axis.field}"] = HistConf([axis], variations=False)
    for name, conf in variables.items():
        conf.variations = False
        if name.removeprefix(f"{COLL}_") in reweighting.MAP_FIELDS:
            conf.only_categories = ["inclusive"]
    variables[f"{COLL}_logsumcorrSVmass_tau21"] = HistConf([pos, pt, logsv, tau])
    variables[f"{COLL}_probe_count"] = HistConf(
        stats_axes, no_weights=True, only_variations=[PepperAK8Calibrator.name],
    )
    variables[f"{COLL}_probe_stats"] = HistConf(stats_axes)
    # Nominal objects with alternative QCD corrections, consumed as QCD-only templates.
    for key in MAP_DIAGNOSTICS:
        variables[f"{COLL}_logsumcorrSVmass_tau21_{key}"] = HistConf(
            [pos, pt, logsv, tau], variations=False, only_samples=["QCD_MuEnriched"],
        )
    return variables


def make_config(filesets=None, *, probe_table=False, mode="templates", config_path=None, ps_datasets=()):
    """Use the existing common denominator and replace histograms and weights for step two."""
    path = Path(config_path or CONFIG).resolve()
    raw = json.loads(path.read_text())
    maps = raw["maps"]
    for key in ("nominal", "original", "fine", "groups", "shapes"):
        if maps.get(key):
            maps[key] = str(path.parent / maps[key])
    tpl = OmegaConf.create(raw["templates"])
    if mode not in ("templates", "map_shapes", "templates_shapes"):
        raise ValueError(mode)
    shapes = mode != "templates"
    if mode == "templates_shapes" and not maps.get("shapes"):
        raise ValueError("templates_shapes requires a correction with all four JES/JER shape keys")
    if mode == "templates_shapes":
        from ttHcc_calib.processors.templates import correction
        corr = correction(maps["shapes"], maps["key"])
        for label in SHAPE_LABELS:
            corr.evaluate("inclusive", label, "nominal", 0, 400., 0., 0.25)

    datasets = set(ps_datasets or tpl.ps_datasets)
    if filesets is None and datasets:
        catalog = json.loads((reweighting.DATASETS / "2024.json").read_text())
    else:
        catalog = filesets or {}
    ps_samples = {catalog[key]["metadata"]["sample"] for key in datasets & catalog.keys()}
    if mode == "map_shapes":
        ps_samples = set()

    def configure(options):
        params = options["parameters"]
        params.ttHcc_templates = tpl
        params.ttHcc_ak8_shapes = shapes
        options["variations"]["shape"]["common"]["inclusive"] = [PepperAK8Calibrator.name] if shapes else []
        if mode == "map_shapes":
            options["variables"] = {f"{COLL}_pt_eta_tau21": options["variables"][f"{COLL}_pt_eta_tau21"]}
            options["variables"][f"{COLL}_pt_eta_tau21"].only_categories = ["inclusive"]
            options["categories"] = {"inclusive": options["categories"]["inclusive"]}
            return
        options["workflow"] = DtqqTemplateProcessor
        options["workflow_options"].update(maps=maps, ps_datasets=sorted(datasets))
        options["variables"] = _variables(options["variables"], tpl)
        tau = options["categories"].pop("tau030")
        options["categories"].update({f"{key}_tau030": [*cuts, *tau]
                                      for key, cuts in list(options["categories"].items())})
        ps = ["sf_partonshower_isr", "sf_partonshower_fsr"]
        options["weights"]["bysample"] = {s: {"inclusive": ps} for s in sorted(ps_samples)}
        options["variations"]["weights"]["bysample"] = {s: {"inclusive": ps} for s in sorted(ps_samples)}
        options["variations"]["weights"]["common"]["inclusive"] = ["pileup"] if tpl.pileup else []

    return reweighting.make_config(filesets, probe_table=probe_table, configure=configure)


cfg = make_config()
