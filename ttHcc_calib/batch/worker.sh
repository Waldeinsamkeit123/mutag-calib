#!/usr/bin/env bash
set -euo pipefail
cd "${_CONDOR_SCRATCH_DIR:?}"
job=$1
destination=$2
tar -xzf analysis.tar.gz
bash ttHcc_calib/batch/python.sh -m ttHcc_calib.batch.process "$job.json" result.coffea --probes probes.parquet
env -u XrdSecPROTOCOL KRB5CCNAME=FILE:/dev/null \
    xrdcp --nopbar --posc --force --cksum adler32 probes.parquet "${destination%/parts}/probes/$job.parquet"
env -u XrdSecPROTOCOL KRB5CCNAME=FILE:/dev/null \
    xrdcp --nopbar --posc --cksum adler32 result.coffea "$destination/$job.coffea"
