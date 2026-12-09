"""Process whole files sequentially on worker scratch, keeping a raw accumulator."""
import argparse
import json
import subprocess
from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory

from coffea import processor
from coffea.nanoevents import NanoAODSchema
from coffea.util import save
import pyarrow as pa
import pyarrow.parquet as pq

from ttHcc_calib.batch.split import lfn
from ttHcc_calib.configs.reweighting import make_config
from ttHcc_calib.processors.probe_table import ROW_TYPE


def copy_input(source, checksum, local):
    routes = [source]
    if source.startswith("root://"):
        routes += [site + lfn(source) for site in
                   ("root://cms-xrd-global.cern.ch/", "root://cmsxrootd.fnal.gov/")]
    for route in dict.fromkeys(routes):
        print(f"Reading {route}", flush=True)
        try:
            subprocess.run(["xrdcp", "--nopbar", "--force", "--cksum", f"adler32:{checksum}",
                            route, str(local)], check=True, timeout=1200)
            return
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
            print(exc, flush=True)
    raise OSError(f"Could not stage {source}")


def run_part(job, probe_path=None):
    dataset = job["dataset"]
    metadata = job["metadata"]
    cfg = make_config({dataset: {"metadata": metadata, "files": [f["url"] for f in job["files"]]}},
                      probe_table=probe_path is not None)
    cfg.do_postprocessing = False
    cfg.load()
    runner = processor.Runner(
        executor=processor.IterativeExecutor(status=False), schema=NanoAODSchema,
        chunksize=5000, skipbadfiles=False,
    )

    schema = pa.schema([("dataset", pa.string()), ("source_lfn", pa.string()),
                        *[(name, pa.from_numpy_dtype(ROW_TYPE[name])) for name in ROW_TYPE.names]])

    def results(writer):
        for item in job["files"]:
            with TemporaryDirectory(dir=".") as scratch:
                local = Path(scratch, item["url"].rsplit("/", 1)[-1]).resolve()
                copy_input(item["url"], item["adler32"], local)
                fileset = {dataset: {"metadata": metadata, "files": [str(local)]}}
                result = runner(fileset, "Events", cfg.processor_instance)
                found = result["cutflow"]["initial"][dataset]
                if found != item["events"]:
                    raise ValueError(f"{local.name}: processed {found} events, expected {item['events']}")
                if writer is not None:
                    batch = result.pop("probe_rows", None)
                    count = result["selection_cutflow"][dataset]["x2p_window"]["jets"]
                    if (len(batch.value) if batch is not None else 0) != count:
                        raise ValueError(f"{local.name}: probe table and cutflow disagree")
                    if count:
                        cols = [pa.repeat(dataset, count), pa.repeat(lfn(item["url"]), count)]
                        cols.extend(batch.value[name] for name in ROW_TYPE.names)
                        writer.write_table(pa.Table.from_arrays(cols, schema=schema))
            yield result

    # Write at most one input file's rows at a time, including a typed empty
    # partition for jobs with no probes. The merged coffea holds histograms alone.
    with (pq.ParquetWriter(probe_path, schema, compression="zstd") if probe_path is not None
          else nullcontext()) as writer:
        return processor.accumulate(results(writer))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("job", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--probes", type=Path)
    args = cli.parse_args()
    save(run_part(json.loads(args.job.read_text()), args.probes), str(args.output))
