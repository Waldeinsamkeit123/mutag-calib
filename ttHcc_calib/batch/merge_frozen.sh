#!/usr/bin/env bash
# Run the corrected merge check on a campaign frozen before the float32 fix.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
cd "$1"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cp manifest.json "$work/"
output=$(python3 -B -c 'import json; print(json.load(open("manifest.json"))["output"])')
digest=$(python3 -B -c 'import json; print(json.load(open("manifest.json"))["archive_sha256"])')
echo "$digest  $output/analysis.tar.gz" | sha256sum -c -
tar -xzf "$output/analysis.tar.gz" -C "$work"
cp "$here/template_ops.py" "$here/python.sh" "$work/ttHcc_calib/batch/"
export MUTAG_OUTPUT_DIR="$output"
bash "$work/ttHcc_calib/batch/python.sh" -m ttHcc_calib.batch.template_ops merge "$work/manifest.json"
