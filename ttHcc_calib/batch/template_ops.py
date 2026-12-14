"""Inspect, retry, submit or merge one frozen second-pass Condor campaign."""
import argparse
from collections import Counter
from fcntl import flock, LOCK_EX
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import NamedTemporaryFile
from datetime import datetime, timezone


def queue_states(manifest):
    owner = os.environ["USER"]
    constraint = f'Owner == "{owner}" && MutagProduction == "{manifest["campaign"]}"'
    schedd = manifest["schedd"]
    try:
        result = subprocess.run(
            ["condor_q", "-name", schedd, "-constraint", constraint,
             "-attributes", "MutagJob,JobStatus", "-json"],
            capture_output=True, text=True, timeout=35)
    except subprocess.TimeoutExpired:
        raise SystemExit(f"condor_q timed out contacting {schedd} after 35 s. Queue state is unknown.") from None
    if result.returncode:
        detail = result.stderr.strip() or result.stdout.strip()
        raise SystemExit(f"condor_q failed on {schedd} (exit {result.returncode}). Queue state is unknown.\n{detail}")
    return {ad["MutagJob"]: ad["JobStatus"] for ad in json.loads(result.stdout or "[]")}


def status(manifest):
    out = Path(manifest["output"])
    done = {p.stem for p in (out / "parts").iterdir() if p.suffix == ".coffea"}
    if manifest["probe_tables"]:
        done.intersection_update(p.stem for p in (out / "probes").iterdir() if p.suffix == ".parquet")
    queue = queue_states(manifest)
    names = {1: "idle", 2: "running", 3: "removing", 4: "done_in_queue", 5: "held", 6: "transferring", 7: "suspended"}
    return {key: names[queue[key]] if key in queue else "complete" if key in done else "failed_or_missing"
            for key in manifest["jobs"]}


def prepare_retry(manifest):
    if not Path("events.log").exists() and not Path("submitted.txt").exists():
        print("No initial submission recorded for this campaign.")
        return
    missing = [key for key, state in status(manifest).items() if state == "failed_or_missing"]
    if not missing:
        print("No failed or missing partitions outside the active queue.")
        return
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    path = Path(f"retry-{stamp}.txt")
    path.write_text("".join(key + "\n" for key in missing))
    print(f"{path} ({len(missing)} jobs)")


def submit(manifest, queue, *, dry_run=False):
    if not re.fullmatch(r"(queue|retry-[0-9T]+Z)\.txt", queue):
        raise ValueError("Use queue.txt or a retry list prepared in this directory")
    receipt = Path("submitted.txt" if queue == "queue.txt" else queue.replace(".txt", ".submitted"))
    proxy = subprocess.check_output(["voms-proxy-info", "-path"], text=True).strip()
    command = ["condor_submit", "-name", manifest["schedd"], "-terse", "-append", f"x509userproxy = {proxy}"]
    tail = ["jobs.sub", f"joblist={queue}"]
    if dry_run:
        with NamedTemporaryFile(prefix="mutag-classads-") as ads:
            subprocess.run([*command, "-dry-run", ads.name, *tail], check=True, capture_output=True, text=True)
            count = len(re.findall(r"^ProcId\s*=", Path(ads.name).read_text(), flags=re.M))
        n = len(Path(queue).read_text().splitlines())
        if n != count:
            raise ValueError(f"Queued {n}, dry-run produced {count} job ClassAds")
        print(f"{count} job ClassAds, no Condor submission")
        return
    with Path(".submit.lock").open("w") as lock:
        flock(lock, LOCK_EX)
        if receipt.exists():
            raise FileExistsError(receipt)
        states = status(manifest)
        keys = Path(queue).read_text().splitlines()
        stale = [key for key in keys if states[key] != "failed_or_missing"]
        if stale:
            raise ValueError("Already active or complete, prepare a fresh retry list: " + " ".join(stale))
        result = subprocess.check_output([*command, *tail], text=True)
        receipt.write_text(result)
        print(result, end="")


def merge(manifest):
    from coffea.processor import accumulate
    from coffea.util import load, save
    import pyarrow.parquet as pq

    from ttHcc_calib.configs.templates import make_config

    output = Path(manifest["output"])
    merged = output / "output_all.coffea"
    if merged.exists():
        raise FileExistsError(merged)
    datasets = manifest["catalog"]

    def parts():
        seen = set()
        for key, job in manifest["jobs"].items():
            ds = job["dataset"]
            path = output / "parts" / f"{key}.coffea"
            part = load(str(path))
            records = part["file_ledger"]
            events = sum(entry["entrystop"] - entry["entrystart"] for entry in records.values())
            if (part.get("datasets_metadata") or part["cutflow"]["initial"] != {ds: job["events"]}
                    or len(records) != job["files"] or events != job["events"] or seen.intersection(records)):
                raise ValueError(f"{path}: incomplete, duplicate or already normalized")
            seen.update(records)
            if datasets[ds]["isMC"] == "True":
                # Replay the worker's ordered float32 reduction, including its rounding.
                per_file = accumulate(record["sum_genweights"] for record in records.values())
                if per_file != part["sum_genweights"][ds]:
                    raise ValueError(f"{path}: normalization ledger does not sum to the MC denominator")
            if manifest["probe_tables"]:
                table = output / "probes" / f"{key}.parquet"
                if pq.read_metadata(table).num_rows != part["selection_cutflow"][ds]["x2p_window"]["jets"]:
                    raise ValueError(f"{table}: row count differs from the nominal probe cutflow")
            yield part

    raw = accumulate(parts())
    counts = {ds: int(meta["nevents"]) for ds, meta in datasets.items()}
    if raw["cutflow"]["initial"] != counts:
        raise ValueError("Merged event counts differ from the frozen dataset totals")
    # Only metadata is needed by Configurator.load and postprocess. Use one
    # original LFN per dataset, without loading the NanoAOD again.
    representative = {rec["dataset"]: lfn for lfn, rec in raw["file_ledger"].items()}
    filesets = {ds: {"metadata": meta, "files": [representative[ds]]} for ds, meta in datasets.items()}
    cfg = make_config(filesets, mode=manifest["mode"])
    cfg.load()
    normalized = cfg.processor_instance.postprocess(raw)
    with NamedTemporaryFile(dir=output, prefix=".merge-", delete=False) as stream:
        temp = Path(stream.name)
    try:
        save(normalized, str(temp))
        os.replace(temp, merged)
    finally:
        temp.unlink(missing_ok=True)
    print(merged)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("status", "prepare-retry", "submit", "dry-run", "merge"))
    cli.add_argument("argument", nargs="?", help="Queue filename for submit/dry-run, manifest for merge")
    cli.add_argument("--details", action="store_true", help="List individual shard states")
    args = cli.parse_args()
    manifest_path = Path(args.argument if args.action == "merge" and args.argument else "manifest.json")
    manifest = json.loads(manifest_path.read_text())
    if args.action == "merge":
        merge(manifest)
    elif args.action == "status":
        states = status(manifest)
        if (not Path("events.log").exists() and not Path("submitted.txt").exists()
                and set(states.values()) == {"failed_or_missing"}):
            states = dict.fromkeys(states, "not_submitted")
        print(json.dumps(states if args.details else Counter(states.values()), indent=2))
    elif args.action == "prepare-retry":
        prepare_retry(manifest)
    else:
        submit(manifest, args.argument or "queue.txt", dry_run=args.action == "dry-run")
