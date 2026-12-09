#!/usr/bin/env bash
set -euo pipefail
package=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$package/.." && pwd)
image=/cvmfs/unpacked.cern.ch/.flat/5c/5c8cfb098c441b7694f7fa6ec0c88c511d5b7a1fd943afa7625cdc15c16ce8e7
python="$(dirname "$repo")/calibration_env_20261029/bin/python"
binds=(--bind /afs --bind /eos --bind /cvmfs/cms.cern.ch --bind /cvmfs/cms-griddata.cern.ch)
if [[ -n ${XDG_RUNTIME_DIR:-} && -d $XDG_RUNTIME_DIR ]]; then binds+=(--bind "$XDG_RUNTIME_DIR"); fi
if [[ -e /etc/sysconfig/ngbauth-submit ]]; then binds+=(--bind /etc/sysconfig/ngbauth-submit); fi
export APPTAINERENV_PYTHONPATH="$repo" PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
exec apptainer exec "${binds[@]}" "$image" env -u PYTHONHOME "$python" -B "$@"
