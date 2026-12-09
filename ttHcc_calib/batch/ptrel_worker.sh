#!/usr/bin/env bash
set -euo pipefail
cd "${_CONDOR_SCRATCH_DIR:?}"
job=$1
parent=$2
tar -xzf analysis.tar.gz
eos_copy=(env -u XrdSecPROTOCOL KRB5CCNAME=FILE:/dev/null xrdcp --nopbar --posc --cksum adler32)
"${eos_copy[@]}" "$parent/probes/$job.parquet" probes.parquet
bash ttHcc_calib/batch/python.sh -m ttHcc_calib.batch.ptrel "$job.json" probes.parquet extra.parquet
"${eos_copy[@]}" extra.parquet "$parent/ptrel/parts/$job.parquet"
