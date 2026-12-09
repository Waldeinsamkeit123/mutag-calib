import unittest

from ttHcc_calib.batch.split import split_filesets


class BatchSplitTest(unittest.TestCase):
    def test_file_coverage_and_normalization_groups(self):
        sample = {
            "qcd": {"metadata": {"nevents": "400", "xsec": 1.5}, "files": list("abcde")},
            "data": {"metadata": {"nevents": "60"}, "files": ["f"]},
        }
        jobs = split_filesets(sample, 4)
        self.assertEqual([list(job) for job in jobs], [["qcd"], ["qcd"], ["qcd"], ["data"]])
        for name, entry in sample.items():
            pieces = [job[name] for job in jobs if name in job]
            self.assertCountEqual([f for piece in pieces for f in piece["files"]], entry["files"])
            self.assertTrue(all(piece["metadata"] == entry["metadata"] for piece in pieces))

    def test_balances_events_across_files_of_different_sizes(self):
        info = {"/store/" + name: {"events": n} for name, n in zip("abcd", (8, 3, 6, 1))}
        pfns = ["root://host//site" + key for key in info]
        entry = {"metadata": {"nevents": "18"}, "files": pfns}
        jobs = split_filesets({"data": entry}, 2, info)
        self.assertEqual([job["data"]["files"] for job in jobs], [[pfns[0], pfns[3]], [pfns[2], pfns[1]]])
