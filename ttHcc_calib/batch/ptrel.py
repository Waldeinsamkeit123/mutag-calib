"""Attach the upstream leading-muon pTrel to the original nominal probes."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import awkward as ak
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from coffea.nanoevents import NanoEventsFactory, NanoAODSchema
from pocket_coffea.lib.jets import jet_selection

from mutag_calib.lib.deltar_matching import run_deltar_matching
from mutag_calib.lib.leptons import get_ptrel, lepton_selection_noniso
from mutag_calib.workflows.fatjet_base import fatjetBaseProcessor
from ttHcc_calib.batch.process import copy_input
from ttHcc_calib.batch.split import lfn
from ttHcc_calib.configs.reweighting import make_config

FIELD = "ptrel_leadmuon"
KEYS = ["source_lfn", "source_entry", "jet_index"]
READ = KEYS + ["run", "luminosityBlock", "event", "pt", "eta", "phi"]


def matched_values(events, table, processor):
    entries, evt = np.unique(table["source_entry"].to_numpy(), return_inverse=True)
    events = events[entries - events.metadata["entrystart"]]
    index = table["jet_index"].to_numpy()
    for name in ("run", "luminosityBlock", "event"):
        np.testing.assert_array_equal(ak.to_numpy(events[name])[evt], table[name].to_numpy())
    jets = ak.with_field(events.FatJet, ak.local_index(events.FatJet.pt, axis=1), "jet_index")
    events["FatJet"] = jets
    target = jets[evt, index]
    for name in ("eta", "phi"):
        np.testing.assert_array_equal(ak.to_numpy(target[name]), table[name].to_numpy())
    target = ak.with_field(target, table["pt"].to_numpy(), "pt")
    muons = lepton_selection_noniso(events, "Muon", processor.params)
    # A muon in just one input cone has the same assignment for any subset of good jets.
    overlap = ak.to_numpy(ak.any(ak.sum(jets.metric_table(muons) < 0.8, axis=1) > 1, axis=1))
    values = np.empty(len(table), dtype="f4")
    for contested in (False, True):
        rows = np.flatnonzero(overlap[evt] == contested)
        if not len(rows):
            continue
        event_rows, local_event = np.unique(evt[rows], return_inverse=True)
        chunk = events[event_rows]
        collection = chunk.FatJet
        counts = ak.to_numpy(ak.num(collection))
        offsets = np.cumsum(counts) - counts
        target_id = offsets[local_event] + index[rows]
        if contested:
            # Rebuild *all* eligible competitors, including jets outside the first two/X2p window.
            processor.events = chunk
            processor.load_metadata()
            fatjetBaseProcessor.process_extra_after_skim(processor)
            processor.initialize_calibrators()
            next(processor.loop_over_variations())
            calibrated = processor.events.FatJet
            _, good = jet_selection(processor.events, "FatJet", processor.params, processor._year)
            known = np.zeros(counts.sum(), dtype=bool)
            known[target_id] = True
            stored = ak.unflatten(known, counts)[calibrated.jet_index]
            collection = calibrated[good | stored]
        matched = run_deltar_matching(collection, muons[event_rows], radius=0.8)
        leading = ak.flatten(ak.firsts(matched, axis=2), axis=1)
        ids = np.repeat(offsets, ak.to_numpy(ak.num(collection))) + ak.to_numpy(ak.flatten(collection.jet_index))
        lookup = np.full(counts.sum(), -1, dtype=np.int64)
        lookup[ids] = np.arange(len(ids))
        locations = lookup[target_id]
        if np.any(locations < 0) or ak.any(ak.is_none(leading[locations], axis=0)):
            raise ValueError("Could not match the original mu-tagged probe in " + table["source_lfn"][0].as_py())
        values[rows] = ak.to_numpy(get_ptrel(leading[locations], target[rows]), allow_missing=False)
    if not np.isfinite(values).all() or (values < 0).any():
        raise ValueError("Invalid leading-muon pTrel")
    return values


def supplement(job, probes, output):
    ds = job["dataset"]
    meta = job["metadata"]
    files = {lfn(f["url"]): f for f in job["files"]}
    cfg = make_config({ds: {"metadata": meta, "files": [f["url"] for f in job["files"]]}})
    cfg.load()
    pf = pq.ParquetFile(probes)
    schema = pa.schema([pf.schema_arrow.field(k) for k in KEYS] + [pa.field(FIELD, pa.float32())])
    with pq.ParquetWriter(output, schema, compression="zstd") as writer, TemporaryDirectory(dir=".") as temp:
        previous = None
        for group in range(pf.num_row_groups):
            rows = pf.read_row_group(group, columns=READ)
            if not len(rows):
                continue
            source = rows["source_lfn"][0].as_py()
            if len(rows["source_lfn"].unique()) != 1:
                raise ValueError("Expected a single input file per source row group")
            item = files[source]
            local = Path(temp, "input.root").resolve()
            if source != previous:
                copy_input(item["url"], item["adler32"], local)
                previous = source
            entries = rows["source_entry"].to_numpy()
            values = np.empty(len(rows), dtype="f4")
            blocks = entries // 50000
            for block in np.unique(blocks):
                start = int(block) * 50000
                indices = np.flatnonzero(blocks == block)
                metadata = dict(meta, dataset=ds, filename=source, entrystart=start)
                events = NanoEventsFactory.from_root(str(local), schemaclass=NanoAODSchema,
                    entry_start=start, entry_stop=min(start + 50000, item["events"]), metadata=metadata).events()
                values[indices] = matched_values(events, rows.take(indices), cfg.processor_instance)
            writer.write_table(rows.select(KEYS).append_column(FIELD, pa.array(values)))
    if pq.read_metadata(output).num_rows != pf.metadata.num_rows:
        raise ValueError("Supplement row count differs from original probes")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("job", type=Path)
    cli.add_argument("probes", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    supplement(json.loads(args.job.read_text()), args.probes, args.output)
