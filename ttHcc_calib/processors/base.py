"""The common muon-tagged probe selection for ttHcc calibration."""
import awkward as ak

from mutag_calib.configs.fatjet_base.custom.functions import mutag_fatjet
from mutag_calib.workflows.fatjet_base import fatjetBaseProcessor


class MuTagProbeProcessor(fatjetBaseProcessor):
    """Make the denominator once, before applying a channel's tagging working point."""

    jet_steps = ("genjet_inputs", "ak8_pt_eta", "softdrop_mass", "tight_lepton_veto",
                 "first_two", "muon_tag", "x2p_window")

    def _record(self, step, events, jets):
        flow = self.output.setdefault("selection_cutflow", {}).setdefault(self._dataset, {})
        flow[step] = {"events": int(events), "jets": int(jets)}

    def _count_jets(self, step, jets, variation):
        if variation == "nominal":
            counts = ak.num(jets, axis=1)
            self._record(step, ak.sum(counts > 0), ak.sum(counts))

    def skim_events(self):
        # PocketCoffea retains the individual masks after applying the combined skim.
        njet = ak.num(self.events.FatJet.pt, axis=1)
        self._record("input", len(njet), ak.sum(njet))
        super().skim_events()
        passed = []
        for cut in self._skim:
            passed.append(cut.id)
            selected = njet[self._skim_masks.all(*passed)]
            self._record(cut.name, len(selected), ak.sum(selected))
        # PocketCoffea returns early when no event survives skim or preselection.
        for step in self.jet_steps:
            self._record(step, 0, 0)

    def process_extra_after_skim(self):
        # Upstream supplies MC hadron counts and drops unmatched jets when required.
        super().process_extra_after_skim()
        self._count_jets("genjet_inputs", self.events.FatJet, "nominal")

    def apply_object_preselection(self, variation):
        jets = self.events.FatJet
        cuts = self.params.object_preselection.FatJet
        if variation == "nominal":
            kinematic = (jets.pt > cuts.pt) & (abs(jets.eta) < cuts.eta)
            self._count_jets("ak8_pt_eta", jets.pt[kinematic], variation)
            self._count_jets("softdrop_mass", jets.pt[kinematic & (jets.msoftdrop > cuts.msd)], variation)

        # Upstream builds FatJetGood with the configured Jet ID and uniquely assigns
        # each nonisolated muon to its nearest jet in that entire collection.
        super().apply_object_preselection(variation)
        good = self.events.FatJetGood
        self._count_jets("tight_lepton_veto", good, variation)

        first_two = good[:, :2]
        self.events["FatJetGood"] = ak.with_field(first_two, ak.local_index(first_two, axis=1), "pos")
        self._count_jets("first_two", first_two, variation)
        tagged = self.events.FatJetGood[mutag_fatjet(self.events, {"nmu": cuts.nmu})]
        self._count_jets("muon_tag", tagged, variation)

        mass = tagged.mass_raw * tagged.globalParT3_massCorrX2p
        low, high = self.params.ttHcc.mass_window
        in_window = (mass >= low) & (mass <= high)
        tagged = ak.with_field(tagged, mass, "mreg_X2p")
        self.events["FatJetGood"] = ak.with_field(tagged, in_window, "inX2pWindow")
        self.events["nProbe"] = ak.sum(in_window, axis=1)
        if variation == "nominal":
            self._count_jets("x2p_window", tagged.pt[in_window], variation)

    def define_common_variables_after_presel(self, variation):
        # Match SVs to all surviving muon-tagged jets, even if a neighbour fails X2p.
        super().define_common_variables_after_presel(variation)
        tagged = self.events.FatJetGood
        self.events["FatJetGood"] = tagged[tagged.inX2pWindow]
        self.events["nFatJetGood"] = self.events.nProbe
