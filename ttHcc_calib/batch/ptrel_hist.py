"""Fill the inclusive pTrel histogram with the frozen campaign's probe weights."""
import argparse
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import awkward as ak
import hist
import numpy as np
import pyarrow.parquet as pq
from coffea.util import load, save

from pocket_coffea.lib.hist_manager import get_hist_axis_from_config

from mutag_calib.configs.fatjet_base.custom.functions import flavor_mask
from ttHcc_calib.batch.ptrel import FIELD, KEYS
from ttHcc_calib.configs.reweighting import cfg
from ttHcc_calib.processors.probe_table import FLAVORS, TRUTH

NAME = "FatJetGood_" + FIELD


def aligned_batches(old, extra_file, columns):
    """Attach the historical pTrel supplement only to its original probe rows."""
    new = pq.ParquetFile(extra_file)
    if old.num_row_groups != new.num_row_groups:
        raise ValueError(f"{extra_file}: different number of row groups")
    for i in range(old.num_row_groups):
        probe = old.read_row_group(i, columns=[*KEYS, *columns])
        extra = new.read_row_group(i)
        if not probe.select(KEYS).equals(extra.select(KEYS)):
            raise ValueError(f"{extra_file}: probe keys disagree in row group {i}")
        yield probe.select(columns).append_column(FIELD, extra[FIELD])


def build(original, partitions, output):
    baseline = original["variables"]["FatJetGood_pt"]
    by_sample = {}
    for sample, datasets in baseline.items():
        axes = [hist.axis.StrCategory(["inclusive"], name="cat")]
        if "variation" in next(iter(datasets.values())).axes.name:
            axes.append(hist.axis.StrCategory(["nominal"], name="variation"))
        axes.append(get_hist_axis_from_config(cfg.variables[NAME].axes[0]))
        by_sample[sample] = {ds: hist.Hist(*axes, storage=hist.storage.Weight()) for ds in datasets}

    for ds, probe_file, extra_file in partitions:
        sample = original["datasets_metadata"]["by_dataset"][ds]["sample"]
        mc = original["datasets_metadata"]["by_dataset"][ds]["isMC"] == "True"
        for probe in aligned_batches(pq.ParquetFile(probe_file), extra_file, ["weight_before_sumgen", *TRUTH]):
            values = probe[FIELD].to_numpy()
            weights = probe["weight_before_sumgen"].to_numpy()
            if mc:
                weights = weights / original["sum_genweights"][ds]
                truth = ak.Array({"FatJetGood": {k: probe[k].to_numpy() for k in TRUTH}})
                for flavor in FLAVORS:
                    mask = ak.to_numpy(flavor_mask(truth, {"flavor": flavor}))
                    by_sample[f"{sample}__{flavor}"][ds].fill("inclusive", "nominal", values[mask], weight=weights[mask])
            else:
                by_sample[sample][ds].fill("inclusive", values, weight=weights)

    for sample, datasets in by_sample.items():
        for ds, h in datasets.items():
            old = baseline[sample][ds][{"cat": "inclusive"}].sum(flow=True)
            new = h.sum(flow=True)
            np.testing.assert_allclose([new.value, new.variance], [old.value, old.variance],
                                       rtol=2e-8, atol=1e-10, err_msg=f"{sample}/{ds}")
    with NamedTemporaryFile(dir=output.parent, suffix=".coffea", delete=False) as stream:
        tmp = Path(stream.name)
    try:
        save({"variables": {NAME: by_sample}, "datasets_metadata": original["datasets_metadata"]}, str(tmp))
        tmp.replace(output)
    finally:
        tmp.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    base = Path(manifest["output"])
    pairs = [(j["dataset"], base / "probes" / (k + ".parquet"), base / "ptrel/parts" / (k + ".parquet"))
             for k, j in manifest["jobs"].items()]
    missing = [extra.stem for _, _, extra in pairs if not extra.is_file()]
    if missing:
        parser.exit(1, "Missing pTrel partitions: " + " ".join(missing) + "\n")
    build(load(str(base / "output_all.coffea")), pairs, base / "ptrel/output_ptrel.coffea")
