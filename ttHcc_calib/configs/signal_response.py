"""Signal-only shape check with the same AK8 selection and no BTagMu HLT requirement."""
from ttHcc_calib.configs.reweighting import make_config

cfg = make_config(signal_response=True)
