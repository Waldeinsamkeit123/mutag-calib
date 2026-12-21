import unittest

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from ttHcc_calib.plot import draw_flavor_stack


class FlavorStackTest(unittest.TestCase):
    def test_saved_flavor_names_determine_both_stack_orders(self):
        from ttHcc_calib.flavor_plots import from_arrays
        from ttHcc_calib.template_plots import stack_views

        flavors = ("l", "c", "b", "cc", "bb")
        values = np.array([[100.], [9.], [2.], [4.], [-1.], [3.]])
        hists = from_arrays([0., 1.], "test", flavors, values, values**2)
        stacks = stack_views(hists)
        truth = {name: pair for name, _, pair in stacks["flavor5"]}
        grouped = {name: pair for name, _, pair in stacks["flavor3"]}
        self.assertEqual(list(truth), ["l", "c", "cc", "b", "bb"])
        np.testing.assert_array_equal(grouped["light"], truth["l"])
        np.testing.assert_array_equal(grouped["c + cc"], [[1.], [5.]])
        np.testing.assert_array_equal(grouped["b + bb"], [[7.], [25.]])

    def test_signed_mc_sum_variance_and_undefined_ratios(self):
        fig, (ax, ratio_ax) = plt.subplots(2)
        self.addCleanup(plt.close, fig)
        components = [
            ("light", "red", (np.array([5., 1., 1.]), np.array([4., 1., 1.]))),
            ("b", "blue", (np.array([-2., -1., -3.]), np.array([1., 2., 9.]))),
        ]
        data = (np.array([6., 3., 1.]), np.array([4., 1., 1.]))
        total = draw_flavor_stack(ax, ratio_ax, np.arange(4.), components, data)
        np.testing.assert_array_equal(total, [3., 0., -2.])
        band = ax.patches[-1].get_data()
        error = np.sqrt([5., 3., 10.])
        np.testing.assert_allclose(band.values, total + error)
        np.testing.assert_allclose(band.baseline, total - error)
        np.testing.assert_allclose(ratio_ax.lines[0].get_ydata(), [2., np.nan, np.nan])
        ratio_band = ratio_ax.patches[-1].get_data()
        np.testing.assert_allclose(ratio_band.values, [1 + error[0] / 3, np.nan, np.nan])
        np.testing.assert_allclose(ratio_band.baseline, [1 - error[0] / 3, np.nan, np.nan])
