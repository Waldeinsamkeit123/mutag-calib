"""Ship the installed analysis wheels and link the remaining packages to the pinned image."""
import csv
import json
from pathlib import Path


SITE = Path("lib/python3.11/site-packages")
LOCAL_WHEELS = (
    "coffea-0.7.29", "pocket_coffea-0.9.13", "correctionlib-2.7.0",
    "cffi-2.1.1", "cryptography-50.0.2", "click_didyoumean-0.3.1",
    "humanize-4.16.0", "watchdog-6.0.0", "setuptools-65.5.0",
)


def add_runtime(archive, env_root):
    """Add the pinned venv to the common worker archive, using wheel file manifests."""
    env = Path(env_root)
    for name in ("pyvenv.cfg", "profile.json"):
        archive.add(env / name, arcname=f"runtime/{name}", recursive=False)
    for wheel in LOCAL_WHEELS:
        record = env / SITE / f"{wheel}.dist-info/RECORD"
        with record.open(newline="") as stream:
            for filename, _, _ in csv.reader(stream):
                path = Path(filename)
                if ".." in path.parts or path.suffix == ".pyc":
                    continue
                archive.add(env / SITE / path, arcname=Path("runtime") / SITE / path, recursive=False)


def link_image_packages(env):
    """Create container symlinks locally on the worker, without archiving their targets."""
    profile = json.loads((env / "profile.json").read_text())
    for name in set(profile["linked_entries"]) - set(profile["excluded_packages"]):
        (env / SITE / name).symlink_to(Path("/usr/local") / SITE / name)
    (env / "bin").mkdir(exist_ok=True)
    (env / "bin/python").symlink_to("/usr/local/bin/python3.11")


if __name__ == "__main__":
    link_image_packages(Path(__file__).resolve().parents[2] / "runtime")
