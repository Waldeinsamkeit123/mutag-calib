# ttHcc calibration development

Treat `mutag_calib/` as read-only upstream code when working on ttHcc. Keep analysis-specific changes in `ttHcc_calib/` and call the published μ-tag interfaces directly where they fit.

If a ttHcc change genuinely requires modifying the official workflow, explain the exact files, the effect on official runs, and why a ttHcc-local solution is insufficient. Wait for the user’s approval before editing the official implementation.

Use `python -m ttHcc_calib.plot` for ttHcc plotting commands.
