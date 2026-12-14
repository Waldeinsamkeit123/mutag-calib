"""Freeze the 2024 D_tqq control campaign and generate a manual CERN submit file."""
import argparse
import gzip
import hashlib
import json
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path

from .runtime import add_runtime
from .split import lfn, split_filesets

PACKAGE = Path(__file__).resolve().parents[1]
REPO = PACKAGE.parent
CONTROL = Path("/afs/cern.ch/user/h/hanw/.mutag-condor")
OUTPUT = Path("/eos/user/h/hanw/ttHcc/mutag_data/2024/Dtqq_2024/pocketcoffea")
SCHEDD = "bigbird08.cern.ch"


def freeze(archive_path, *, extra=None):
    upstream = subprocess.check_output(
        ["git", "ls-files", "mutag_calib/*.py"], cwd=REPO, text=True).splitlines()
    sources = [REPO / name for name in upstream] + [PACKAGE / "__init__.py", PACKAGE / "calibration.py"]
    for subdir in ("configs", "processors", "batch"):
        sources.extend(p for p in (PACKAGE / subdir).iterdir() if p.suffix in (".py", ".json", ".sh"))
    config = json.loads((PACKAGE / "configs/2024.json").read_text())
    sources.extend(REPO / "mutag_calib" / name for name in config["mutag_parameter_files"])
    # The official Run 3 histogram module loads both files at import time.
    sources.extend(REPO / "mutag_calib/configs/params" / name
                   for name in ("jets_calibration.yaml", "plotting_style.yaml"))
    sources.append(PACKAGE / "datasets/2024.json")
    files = {str(path.relative_to(REPO)): path for path in sources}
    files.update(extra or {})
    with tarfile.open(archive_path, "w:gz", compresslevel=3) as archive:
        for name, path in sorted(files.items()):
            archive.add(path, arcname=name, recursive=False)
        add_runtime(archive, REPO.parent / "calibration_env_20261029")


def prepare(campaign):
    folder = CONTROL / campaign
    output = OUTPUT / campaign
    if folder.exists() or output.exists():
        raise FileExistsError(f"Campaign already exists: {campaign}")
    datasets = PACKAGE / "datasets"
    catalog = json.loads((datasets / "2024.json").read_text())
    with gzip.open(datasets / "control_file_metadata_2024.json.gz", "rt") as f:
        files = json.load(f)
    chunks = split_filesets(catalog, 300, files)
    proxy = subprocess.check_output(["voms-proxy-info", "-path"], text=True).strip()
    with tempfile.TemporaryDirectory(dir=CONTROL) as temporary:
        stage = Path(temporary) / campaign
        (stage / "jobs").mkdir(parents=True)
        (stage / "logs").mkdir()
        archive = stage / "analysis.tar.gz"
        freeze(archive)
        shutil.copy2(PACKAGE / "batch/worker.sh", stage / "worker.sh")
        (stage / "worker.sh").chmod(0o755)
        totals = {}
        for i, piece in enumerate(chunks):
            ds, entry = next(iter(piece.items()))
            key = f"j{i:04d}"
            inputs = [{"url": p, **files[lfn(p)]} for p in entry["files"]]
            job = {"dataset": ds, "metadata": entry["metadata"], "files": inputs}
            (stage / "jobs" / f"{key}.json").write_text(json.dumps(job) + "\n")
            totals[key] = {"dataset": ds, "files": len(inputs), "events": sum(v["events"] for v in inputs)}
        (stage / "queue.txt").write_text("\n".join(totals) + "\n")
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        manifest = {"campaign": campaign, "schedd": SCHEDD, "output": str(output),
                    "archive_sha256": digest, "probe_tables": True, "jobs": totals}
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        (stage / "merge.sh").write_text(f"""#!/usr/bin/env bash
set -euo pipefail
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
tar -xzf '{folder}/analysis.tar.gz' --wildcards 'ttHcc_calib/*' 'mutag_calib/*'
'{REPO}/ttHcc_calib/run_python.sh' -m ttHcc_calib.batch.merge '{folder}/manifest.json'
""")
        (stage / "submit.sh").write_text(f"""#!/usr/bin/env bash
set -euo pipefail
cd '{folder}'
if [[ -s submitted.txt ]]; then
    echo "This campaign was already submitted: $(cat submitted.txt)" >&2
    exit 1
fi
condor_submit -name {SCHEDD} -terse jobs.sub | tee submitted.txt
""")
        (stage / "jobs.sub").write_text(f"""universe = vanilla
executable = worker.sh
arguments = $(part) root://eoshome-h.cern.ch/{output}/parts
transfer_input_files = analysis.tar.gz,jobs/$(part).json
transfer_output_files = ""
should_transfer_files = YES
when_to_transfer_output = ON_EXIT
output = logs/$(ClusterId).$(ProcId).out
error = logs/$(ClusterId).$(ProcId).err
log = events.log
use_x509userproxy = true
x509userproxy = {proxy}
request_cpus = 1
request_memory = 3000MB
request_disk = 6500MB
+JobFlavour = "tomorrow"
+SendCredential = True
+JobBatchName = "{campaign}"
+MutagProduction = "{campaign}"
+MutagJob = "$(part)"
queue part from $(joblist:queue.txt)
""")
        (output / "parts").mkdir(parents=True)
        (output / "probes").mkdir()
        stage.rename(folder)
    print(f"{folder}\n{output}\n{len(totals)} jobs, {sum(x['files'] for x in totals.values())} files")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("campaign", help="A new campaign directory name")
    args = cli.parse_args()
    if Path(args.campaign).name != args.campaign or args.campaign in (".", ".."):
        cli.error("Supply a directory name")
    prepare(args.campaign)
