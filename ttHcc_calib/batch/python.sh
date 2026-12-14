#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
image=/cvmfs/unpacked.cern.ch/.flat/5c/5c8cfb098c441b7694f7fa6ec0c88c511d5b7a1fd943afa7625cdc15c16ce8e7
if [[ ! -L "$root/runtime/bin/python" ]]; then
    python3 -B "$root/ttHcc_calib/batch/runtime.py"
fi
mkdir -p "$root/tmp"
args=(--cleanenv --no-home --bind "$root" --pwd "$root"
      --bind /cvmfs/cms-griddata.cern.ch --bind /cvmfs/cms.cern.ch
      --env "PYTHONPATH=$root" --env PYTHONNOUSERSITE=1 --env "TMPDIR=$root/tmp"
      --env OPENBLAS_NUM_THREADS=1 --env OMP_NUM_THREADS=1)
if [[ -n ${MUTAG_OUTPUT_DIR:-} ]]; then
    args+=(--bind "$MUTAG_OUTPUT_DIR")
    # On lxplus the EOS mount uses the login session's runtime directory.
    if [[ -d "${XDG_RUNTIME_DIR:-}" ]]; then args+=(--bind "$XDG_RUNTIME_DIR"); fi
fi
if [[ -n ${X509_USER_PROXY:-} ]]; then
    proxy=$(realpath "$X509_USER_PROXY")
    args+=(--bind "$proxy:$proxy:ro" --env "X509_USER_PROXY=$proxy")
fi
exec apptainer exec "${args[@]}" "$image" "$root/runtime/bin/python" -B "$@"
