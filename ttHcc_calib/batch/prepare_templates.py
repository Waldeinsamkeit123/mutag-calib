"""Prepare a manual second-pass Condor campaign using the frozen first-pass shards."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import re
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from .prepare import CONTROL, OUTPUT as FIRST_PASS, PACKAGE, REPO, SCHEDD, freeze

FIRST = "Dtqq_2024_20261204_gpart"
TEMPLATES = FIRST_PASS.parent / "templates"
EOS = "root://eoshome-h.cern.ch"
SETTINGS = "ttHcc_calib/configs/templates_2024.json"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def freeze_inputs(scratch, source, mode, shape_map):
    files, hashes = {}, {}

    def embed(path, folder):
        path = Path(path)
        name = f"ttHcc_calib/configs/{folder}/{path.name}"
        files[name] = path
        hashes[str(path)] = digest(path)
        return name

    templates = json.loads(source.read_text())
    maps = templates["maps"]
    if mode != "map_shapes":
        if shape_map is not None:
            maps["shapes"] = str(shape_map.resolve())
        for key in ("nominal", "original", "fine", "groups", "shapes"):
            if key in maps and maps[key]:
                src = source.parent / maps[key]
                dst = embed(src, "template_maps")
                maps[key] = str(Path(dst).relative_to("ttHcc_calib/configs"))

    params = json.loads((PACKAGE / "configs/2024.json").read_text())
    pu = params["pileupJSONfiles"]["2024"]
    pu["file"] = embed(pu["file"], "template_payloads")
    jme = json.loads((PACKAGE / "configs/jme_2024.json").read_text())
    for jets in jme["jets_calibration"]["jet_types"].values():
        jet = jets["2024"]
        jet["json_path"] = embed(jet["json_path"], "template_payloads")
    jet_ids = jme["jet_scale_factors"]["jet_id"]
    jet_ids["2024"] = embed(jet_ids["2024"], "template_payloads")

    for name, data in (("templates_2024.json", templates), ("2024.json", params), ("jme_2024.json", jme)):
        path = scratch / name
        write_json(path, data)
        files[f"ttHcc_calib/configs/{name}"] = path
    for path in PACKAGE.glob("*.py"):
        files[str(path.relative_to(REPO))] = path
    return files, hashes


def scripts(stage, control, output, archive_sha, mode, proxy, memory, flavour):
    batch = "ttHcc_calib.batch.template_ops"
    preamble = "#!/usr/bin/env bash\nset -euo pipefail\ncd \"$(dirname \"$0\")\"\n"
    for name, action in (("status", "status"), ("prepare-retry", "prepare-retry"),
                         ("dry-run", "dry-run"), ("submit", "submit")):
        (stage / f"{name}.sh").write_text(preamble +
            f'exec python3 -B template_ops.py {action} "$@"\n')
    for name, action in (("merge", f'-m {batch} merge "$work/manifest.json"'),
                         ("plot", f'-m ttHcc_calib.plot templates "{output}/output_all.coffea" --output "{output}/plots" "$@"')):
        if name == "plot" and mode != "templates":
            continue
        (stage / f"{name}.sh").write_text(preamble + f"""work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
tar -xzf '{output}/analysis.tar.gz' -C "$work"
cp manifest.json "$work/manifest.json"
export MUTAG_OUTPUT_DIR='{output.parent if name == "plot" else output}'
bash "$work/ttHcc_calib/batch/python.sh" {action}
""")
    shutil.copyfile(PACKAGE / "batch/template_ops.py", stage / "template_ops.py")
    (stage / "jobs.sub").write_text(f"""universe = vanilla
executable = worker.sh
arguments = $(part) {EOS}/{output} {archive_sha} {mode}
transfer_input_files = jobs/$(part).json
transfer_output_files = ""
should_transfer_files = YES
when_to_transfer_output = ON_EXIT
output = logs/$(ClusterId).$(ProcId).out
error = logs/$(ClusterId).$(ProcId).err
log = events.log
use_x509userproxy = true
x509userproxy = {proxy}
request_cpus = 1
request_memory = {memory}MB
request_disk = 6500MB
+JobFlavour = "{flavour}"
+SendCredential = True
+JobBatchName = "{control.name}"
+MutagProduction = "{control.name}"
+MutagJob = "$(part)"
queue part from $(joblist:queue.txt)
""")


def prepare(campaign, *, mode, shape_map=None, cfg=None, memory=3000, flavour="tomorrow"):
    control = CONTROL / campaign
    output = (FIRST_PASS if mode == "map_shapes" else TEMPLATES) / campaign
    if control.exists() or output.exists():
        raise FileExistsError(f"Choose a fresh campaign id: {campaign}")
    parent = CONTROL / FIRST
    manifest = json.loads((parent / "manifest.json").read_text())
    source = Path(cfg or REPO / SETTINGS).resolve()
    proxy = subprocess.check_output(["voms-proxy-info", "-path"], text=True).strip()

    with TemporaryDirectory() as temp, TemporaryDirectory(dir=CONTROL) as tmp_control:
        scratch = Path(temp)
        stage = Path(tmp_control) / campaign
        (stage / "jobs").mkdir(parents=True)
        (stage / "logs").mkdir()
        files, hashes = freeze_inputs(scratch, source, mode, shape_map)
        archive = scratch / "analysis.tar.gz"
        freeze(archive, extra=files)
        archive_sha = digest(archive)

        jobs, catalog = {}, {}
        counts = Counter()
        for key, expected in manifest["jobs"].items():
            path = parent / "jobs" / f"{key}.json"
            job = json.loads(path.read_text())
            metadata = job["metadata"]
            if mode != "templates" and metadata["isMC"] != "True":
                continue
            ds = job["dataset"]
            n_files = len(job["files"])
            n_events = sum(item["events"] for item in job["files"])
            if (ds, n_files, n_events) != (expected["dataset"], expected["files"], expected["events"]):
                raise ValueError(f"Frozen shard {key} disagrees with parent manifest")
            shutil.copyfile(path, stage / "jobs" / path.name)
            jobs[key] = {**expected, "input_sha256": digest(path)}
            counts[ds] += n_events
            catalog[ds] = metadata
        if any(counts[ds] != int(metadata["nevents"]) for ds, metadata in catalog.items()):
            raise ValueError("Frozen jobs do not cover their whole datasets")

        shutil.copyfile(PACKAGE / "batch/template_worker.sh", stage / "worker.sh")
        (stage / "worker.sh").chmod(0o755)
        (stage / "queue.txt").write_text("".join(key + "\n" for key in jobs))
        write_json(stage / "manifest.json", {
            "campaign": campaign, "mode": mode, "parent": FIRST, "schedd": SCHEDD,
            "output": str(output), "probe_tables": mode == "templates", "parent_output": manifest["output"],
            "archive_sha256": archive_sha, "payload_sha256": hashes,
            "git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip(),
            "git_status": subprocess.check_output(["git", "--no-optional-locks", "status", "--porcelain"],
                                                 cwd=REPO, text=True).splitlines(),
            "resources": {"request_cpus": 1, "request_memory_mb": memory,
                          "request_disk_mb": 6500, "job_flavour": flavour},
            "catalog": catalog, "jobs": jobs,
        })
        scripts(stage, control, output, archive_sha, mode, proxy, memory, flavour)
        (output / "parts").mkdir(parents=True)
        if mode == "templates":
            (output / "probes").mkdir()
        copy_args = ["xrdcp", "--nopbar", "--posc", "--cksum", "adler32", "--retry", "2"]
        subprocess.run([*copy_args, str(archive), f"{EOS}/{output}/analysis.tar.gz"], check=True)
        shutil.copyfile(stage / "manifest.json", output / "manifest.json")
        stage.rename(control)
    print(f"{control}\n{output}\n{len(jobs)} jobs, {sum(j['files'] for j in jobs.values())} files, {sum(counts.values())} events")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("campaign")
    kind = cli.add_mutually_exclusive_group()
    kind.add_argument("--shape-inputs", action="store_true", help="Produce JES/JER map inputs from frozen MC")
    kind.add_argument("--shape-map", type=Path, help="Run the second pass with validated JES/JER maps, MC only")
    cli.add_argument("--config", type=Path)
    cli.add_argument("--memory", type=int, default=3000)
    cli.add_argument("--flavour", choices=("tomorrow", "nextweek"), help="Default: tomorrow for nominal, nextweek for shapes")
    args = cli.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", args.campaign):
        cli.error("Supply a directory name")
    mode = "map_shapes" if args.shape_inputs else "templates_shapes" if args.shape_map else "templates"
    flavour = args.flavour or ("tomorrow" if mode == "templates" else "nextweek")
    prepare(args.campaign, mode=mode, shape_map=args.shape_map, cfg=args.config,
            memory=args.memory, flavour=flavour)
