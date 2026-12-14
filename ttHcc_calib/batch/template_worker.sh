#!/usr/bin/env bash
set -euo pipefail
cd "${_CONDOR_SCRATCH_DIR:?}"
job=$1
destination=$2
archive_sha=$3
mode=$4

stage() {
    env -u XrdSecPROTOCOL KRB5CCNAME=FILE:/dev/null xrdcp --nopbar --retry 2 "$@"
}

stage "$destination/analysis.tar.gz" analysis.tar.gz
sha256sum -c <<< "$archive_sha  analysis.tar.gz"
tar -xzf analysis.tar.gz
args=(--mode "$mode")
if [[ $mode == templates ]]; then
    args+=(--probes probes.parquet)
fi
bash ttHcc_calib/batch/python.sh -m ttHcc_calib.batch.process "$job.json" result.coffea "${args[@]}"
if [[ $mode == templates ]]; then
    stage --posc --force --cksum adler32 probes.parquet "$destination/probes/$job.parquet"
fi
stage --posc --force --cksum adler32 result.coffea "$destination/parts/$job.coffea"
