"""Prepare a manual pTrel supplement to an existing, completed probe campaign."""
import argparse
import json
import shutil
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from .prepare import CONTROL, PACKAGE, REPO, freeze
from .ptrel import FIELD, KEYS


def prepare(parent_name, name):
    parent, control = CONTROL / parent_name, CONTROL / name
    manifest = json.loads((parent / "manifest.json").read_text())
    out = Path(manifest["output"])
    parts = out / "ptrel/parts"
    if control.exists() or parts.exists():
        raise FileExistsError("Choose a new control directory and a fresh pTrel parts directory")
    control.mkdir()
    (control / "logs").mkdir()
    parts.mkdir(parents=True)
    shutil.copytree(parent / "jobs", control / "jobs")
    shutil.copy2(parent / "manifest.json", control / "parent.json")
    shutil.copy2(PACKAGE / "batch/ptrel_worker.sh", control / "worker.sh")
    (control / "worker.sh").chmod(0o755)
    freeze(control / "analysis.tar.gz")

    queued = []
    sources = set()
    for key, job in manifest["jobs"].items():
        file = pq.ParquetFile(out / "probes" / (key + ".parquet"))
        if file.metadata.num_rows:
            queued.append(key)
            col = file.schema_arrow.get_field_index("source_lfn")
            for i in range(file.num_row_groups):
                stat = file.metadata.row_group(i).column(col).statistics
                if stat.min != stat.max:
                    raise ValueError(f"{key}: mixed sources in row group {i}")
                sources.add(stat.min)
        else:
            schema = pa.schema([file.schema_arrow.field(k) for k in KEYS] + [pa.field(FIELD, pa.float32())])
            with pq.ParquetWriter(parts / (key + ".parquet"), schema):
                pass
    (control / "queue.txt").write_text("".join(key + "\n" for key in queued))
    submit = (parent / "jobs.sub").read_text().replace(f'"{parent_name}"', f'"{name}"')
    submit = submit.replace(f"{out}/parts", str(out)).replace("6500MB", "10000MB").replace("3000MB", "4000MB")
    (control / "jobs.sub").write_text(submit)
    (control / "submit.sh").write_text((parent / "submit.sh").read_text().replace(str(parent), str(control)))
    (control / "merge_and_plot.sh").write_text(f"""#!/usr/bin/env bash
set -euo pipefail
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
tar -xzf '{control}/analysis.tar.gz' --wildcards 'ttHcc_calib/*' 'mutag_calib/*'
out='{out}'
py='{REPO}/ttHcc_calib/run_python.sh'
if [[ ! -s "$out/ptrel/output_ptrel.coffea" ]]; then
    "$py" -m ttHcc_calib.batch.ptrel_hist '{control}/parent.json'
fi
export MPLBACKEND=Agg
for pair in 'plot_parameters.yaml:.' 'plot_parameters_official_flavor.yaml:by_flavor' 'plot_parameters_five_flavor.yaml:by_five_flavor'; do
    "$py" -m pocket_coffea make-plots --cfg "$out/${{pair%:*}}" -i "$out/ptrel/output_ptrel.coffea" \\
        -o "$out/plots/${{pair#*:}}" -oc inclusive -oh '^FatJetGood_ptrel_leadmuon$' -ns -j 1 --overwrite
done
""")
    print(f"{len(queued)} jobs, {len(manifest['jobs'])-len(queued)} empty partitions, {len(sources)} input files")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent")
    parser.add_argument("campaign")
    args = parser.parse_args()
    prepare(args.parent, args.campaign)
