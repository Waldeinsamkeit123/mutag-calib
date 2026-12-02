import numpy as np

def lepton_selection_noniso(events, Lepton, params):

    leptons = events[Lepton]
    cuts = params.object_preselection[Lepton]
    # Requirements on pT and eta
    passes_eta = (np.abs(leptons.eta) < cuts["eta"])
    passes_pt = (leptons.pt > cuts["pt"])

    if Lepton == "Electron":
        # Requirements on SuperCluster eta, isolation and id
        etaSC = np.abs(leptons.deltaEtaSC + leptons.eta)
        passes_SC = np.invert((etaSC >= 1.4442) & (etaSC <= 1.5660))
        passes_iso = leptons.pfRelIso03_all < cuts["iso"]
        passes_id = (leptons[cuts['id']] == True)

        good_leptons = passes_eta & passes_pt & passes_SC & passes_iso & passes_id

    elif Lepton == "Muon":
        # Requirements on isolation and id
        # N.B.: INVERTED ISOLATION REQUIREMENT FOR MUON TAGGING !!!
        passes_iso = leptons.pfRelIso04_all > cuts["iso"]
        passes_id = (leptons[cuts['id']] == True)

        good_leptons = passes_eta & passes_pt & passes_iso & passes_id

    return leptons[good_leptons]

def get_ptrel(lepton, jet):
    '''Momentum of the lepton transverse to the jet axis (pTrel):

        ptrel = |p_lep x p_jet| / |p_jet| = |p_lep| sin(theta(lep, jet))

    as in the pTrel workflow of BTVNanoCommissioning. The jet axis includes the lepton,
    whose momentum is not subtracted from the jet.

    `lepton` and `jet` are arrays of Lorentz vectors (px, py, pz) of compatible shape.
    The jet array may have one dimension less than the lepton array, e.g. leptons of
    shape (event, jet, lepton) and jets of shape (event, jet): each jet is then
    broadcast to the leptons associated to it.
    '''
    jet_px, jet_py, jet_pz = jet.px, jet.py, jet.pz
    if lepton.ndim == jet.ndim + 1:
        # Add the lepton axis to the numeric arrays: slicing the jet records themselves
        # with [..., None] fails when they hold nested collections (e.g. FatJet subjets)
        jet_px, jet_py, jet_pz = jet_px[..., None], jet_py[..., None], jet_pz[..., None]
    cross_x = lepton.py * jet_pz - lepton.pz * jet_py
    cross_y = lepton.pz * jet_px - lepton.px * jet_pz
    cross_z = lepton.px * jet_py - lepton.py * jet_px
    cross = np.sqrt(cross_x**2 + cross_y**2 + cross_z**2)
    jet_p = np.sqrt(jet_px**2 + jet_py**2 + jet_pz**2)
    return cross / jet_p
