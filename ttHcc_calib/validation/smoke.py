"""PocketCoffea config for two whole 2024 NanoAOD files with the production selection."""
import json
import os
from pathlib import Path

from ttHcc_calib.configs.reweighting import DATASETS, make_config

catalog = json.loads((DATASETS / "2024.json").read_text())
inputs = json.loads(Path(__file__).with_name("files.json").read_text())
cache = os.getenv("TTHCC_NANO_CACHE")
filesets = {}
for dataset, source in inputs.items():
    url = source["url"]
    path = str(Path(cache) / url.rsplit("/", 1)[-1]) if cache else url
    metadata = dict(catalog[dataset]["metadata"], nevents=str(source["events"]), size=str(source["size_bytes"]))
    filesets[dataset] = {"metadata": metadata, "files": [path]}

cfg = make_config(filesets)
