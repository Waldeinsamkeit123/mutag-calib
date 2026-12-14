"""Replay the second pass on the local files listed in a finite pilot input JSON."""
import argparse
import json
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from coffea import processor
from coffea.nanoevents import NanoAODSchema
from coffea.util import load, save

from ttHcc_calib.batch.split import lfn
from ttHcc_calib.configs.templates import make_config
from ttHcc_calib.processors.reweighting import DtqqReweightProcessor
from ttHcc_calib.processors.templates import correction, map_cell, group_ids


def validate_rows(first, new, sample, maps, edges, wp):
    for name in ("run", "luminosityBlock", "event", "source_entry", "jet_index", "pos", "pt", "eta", "tau21"):
        np.testing.assert_array_equal(first[name], new[name], err_msg=name)
    np.testing.assert_allclose(first["weight_before_sumgen"], new["weight_before_sumgen"], rtol=1e-14)
    score = first["Dtqq"].astype("f8")
    bb = first["BBvsCC"].astype("f8")
    reg = np.where(score < 0, -1, np.where(score < wp.dtqq_wp, 0, np.where(bb > wp.bb_vs_cc_wp, 2, 1)))
    np.testing.assert_array_equal(reg, new["region"])
    if sample == "QCD_MuEnriched":
        coords = [new[name] for name in ("pos", "pt", "eta", "tau21")]
        expected = correction(maps["nominal"], maps["key"]).evaluate("inclusive", "nominal", "nominal", *coords)
        np.testing.assert_array_equal(new["map_factor"], expected)
        np.testing.assert_array_equal(new["map_cell"], map_cell(coords, edges))
        np.testing.assert_array_equal(new["map_group"], group_ids(maps["groups"], edges)[new["map_cell"]])
    else:
        np.testing.assert_array_equal(new["map_factor"], 1.)
    return new["weight_before_sumgen"] * new["map_factor"]


def pilot(files_json, firstpass_replay, dest):
    jobs = json.loads(files_json.read_text())
    dest.mkdir(parents=True)
    filesets = {ds: {"metadata": job["metadata"], "files": [
                    str(files_json.parent / f["url"].rsplit("/", 1)[-1]) for f in job["files"]]}
                for ds, job in jobs.items()}
    cfg = make_config(filesets, probe_table=True)
    cfg.do_postprocessing = False
    cfg.load()
    runner = processor.Runner(executor=processor.IterativeExecutor(status=False), schema=NanoAODSchema, chunksize=5000)
    parts, audit = [], {}
    maps = cfg.workflow_options["maps"]
    edges = tuple(tuple(cfg.parameters.ttHcc.binning[k]) for k in ("pt", "eta", "tau21"))
    for ds, record in jobs.items():
        part = runner({ds: filesets[ds]}, "Events", cfg.processor_instance)
        old = load(str(firstpass_replay / f"{ds}.coffea"))
        for cut in ("selection_cutflow", "sum_genweights"):
            assert part.get(cut) == old.get(cut), (ds, cut)
        assert part["cutflow"]["initial"] == old["cutflow"]["initial"]
        sample = record["metadata"]["sample"]
        assert len(record["files"]) == 1  # one complete pilot file per dataset
        probe_rows = part.pop("probe_rows", None)
        summary = {"sample": sample, "events": record["files"][0]["events"],
                   "sum_genweights": part.get("sum_genweights", {}).get(ds)}
        if summary["sum_genweights"] is not None:
            summary["sum_genweights"] = float(summary["sum_genweights"])
        if probe_rows is not None:
            rows = probe_rows.value
            weight = validate_rows(old["probe_rows"].value, rows, sample, maps, edges, cfg.parameters.ttHcc)
            table = pa.table({"dataset": [ds]*len(rows), "source_lfn": [lfn(record["files"][0]["url"])]*len(rows),
                              **{k: rows[k] for k in rows.dtype.names}})
            pq.write_table(table, dest / f"{ds}.parquet", compression="zstd")
            summary["regions"] = {}
            for name, code in DtqqReweightProcessor.region_codes.items():
                m = rows["region"] == code
                summary["regions"][name] = [int(m.sum()), float(weight[m].sum()), float((weight[m]**2).sum())]
            summary["probes"] = len(rows)
            summary["sv_status"] = np.bincount(rows["sv_status"], minlength=5).tolist()
        else:
            assert old["selection_cutflow"][ds]["x2p_window"]["jets"] == 0
            summary["probes"] = 0
        save(part, str(dest / f"{ds}.coffea"))
        parts.append(part)
        audit[ds] = summary
        print(ds, summary, flush=True)
    cfg.do_postprocessing = True
    result = cfg.processor_instance.postprocess(processor.accumulate(parts))
    save(result, str(dest / "output_all.coffea"))
    (dest / "pilot_audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    (dest / "inputs.json").write_text(json.dumps(jobs, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path)
    parser.add_argument("firstpass_replay", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    pilot(args.files, args.firstpass_replay, args.output)
