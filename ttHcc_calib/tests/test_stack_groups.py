import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ttHcc_calib.plot import FLAVORS, PROCESSES, plot_stacks


class StackGroupsTest(unittest.TestCase):
    def test_three_views_partition_the_same_ttHcc_samples(self):
        samples = [f"{p}__{f}" for p in PROCESSES for f in FLAVORS]
        with tempfile.TemporaryDirectory() as out, patch("ttHcc_calib.plot.PlotManager") as manager:
            plot_stacks({"FatJetGood_pt": {}}, {}, Path(out))
        self.assertEqual(len(manager.call_args_list), 3)
        for call in manager.call_args_list:
            style = call.kwargs["style_cfg"]
            self.assertCountEqual(samples, [s for members in style.samples_groups.values() for s in members])
            self.assertEqual(style.opts_mc.flow, "none")
            if Path(call.kwargs["plot_dir"]).name == "by_flavor":
                self.assertCountEqual(style.samples_groups.b, [s for s in samples if s.endswith(("_b", "_bb"))])
                self.assertCountEqual(style.samples_groups.c, [s for s in samples if s.endswith(("_c", "_cc"))])
                self.assertEqual(dict(style.colors_mc), {"l": "CMS_red", "c": "CMS_orange", "b": "CMS_blue"})
