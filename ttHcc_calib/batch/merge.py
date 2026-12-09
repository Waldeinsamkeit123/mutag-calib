"""Merge complete, raw D_tqq partitions, then normalize the full datasets once."""
import argparse
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from coffea.processor import accumulate
from coffea.util import load, save
import pyarrow.parquet as pq
from ttHcc_calib.configs.reweighting import make_config


def merge(manifest):
    folder = Path(manifest["output"])
    output = folder / "output_all.coffea"
    if output.exists():
        raise FileExistsError(output)
    jobs = manifest["jobs"]
    paths = {key: folder / "parts" / (key + ".coffea") for key in jobs}
    missing = [key for key, path in paths.items() if not path.is_file()]
    if missing:
        raise ValueError("Missing partitions: " + " ".join(missing))

    def results():
        for key, path in paths.items():
            part = load(str(path))
            job = jobs[key]
            if part["cutflow"]["initial"] != {job["dataset"]: job["events"]} or part.get("datasets_metadata"):
                raise ValueError(f"{path}: incorrect coverage or already postprocessed")
            if manifest.get("probe_tables"):
                table = folder / "probes" / f"{key}.parquet"
                if pq.read_metadata(table).num_rows != part["selection_cutflow"][job["dataset"]]["x2p_window"]["jets"]:
                    raise ValueError(f"{table}: row count differs from the probe cutflow")
            yield part

    total = accumulate(results())
    cfg = make_config()
    cfg.load()
    expected = {name: int(entry["metadata"]["nevents"]) for name, entry in cfg.filesets.items()}
    if total["cutflow"]["initial"] != expected:
        raise ValueError("Merged event counts differ from the frozen annual catalog")
    normalized = cfg.processor_instance.postprocess(total)
    with NamedTemporaryFile(dir=folder, prefix=".merge-", delete=False) as stream:
        tmp = Path(stream.name)
    try:
        save(normalized, str(tmp))
        os.replace(tmp, output)
    finally:
        tmp.unlink(missing_ok=True)
    print(output)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("manifest", type=Path)
    args = cli.parse_args()
    merge(json.loads(args.manifest.read_text()))
