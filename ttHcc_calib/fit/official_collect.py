"""Read the official-style fit_s and check the nominal-reference compensation."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
import ROOT

ROOT.gROOT.SetBatch(True)


def deviance(y, v):
    positive = y > 0
    assert np.all(v[positive] > 0)
    return float(2*((v-y).sum() + (y[positive]*np.log(y[positive]/v[positive])).sum()))


def read(folder, stage):
    m = json.loads((folder/"model.json").read_text())
    pair = folder.name=="pair"
    regions = ("Pass", "Fail") if pair else ("Rcc", "Rbb", "RF")
    file = ROOT.TFile.Open(str(folder/f"fitDiagnostics.{stage}.root"))
    fit = file.Get("fit_s")
    pars = list(fit.floatParsFinal())
    pois = [p for p in pars if p.GetName().startswith("SF_")]
    names = [p.GetName() for p in pois]
    values = {p.GetName():p.getVal() for p in pois}
    corr = [[fit.correlation(a.GetName(),b.GetName()) for b in pois] for a in pois]
    m.update(stage=stage, mode=folder.name, status=fit.status(), covQual=fit.covQual(), edm=fit.edm(),
             badNLL=fit.numInvalidNLL(), names=names, values=values, corr=corr,
             errors={p.GetName():[p.getErrorLo(),p.getErrorHi()] for p in pois},
             symmetric={p.GetName():p.getError() for p in pois},
             boundary=[p.GetName() for p in pois if min(p.getVal()-p.getMin(),p.getMax()-p.getVal())<.001],
             pulls={p.GetName():[p.getVal(),p.getError()] for p in pars if p not in pois})
    m["channels"]=dict(zip(regions,m["channels"].values()))
    # The model is linear in the scale factors, evaluated at the unshifted reference.
    sf, fractions = {}, {}
    for f in m["groups"]:
        coeff = np.atleast_1d(m["ratios"][f+"_2024"])
        ref = np.r_[coeff,1.] / (1+sum(coeff))
        a = np.array([values.get("SF_"+f+("" if pair else "_"+r),1.) for r in regions[:-1]])
        k = np.r_[a,1 + (1-a)@coeff]
        assert min(k)>=0
        sf[f]=k.tolist()
        fractions[f]=dict(mc=ref.tolist(), fitted=(ref*k).tolist())
        np.testing.assert_allclose(ref@k,1.)
    m.update(sf=sf, fractions=fractions)
    if stage in ("asimov","inject"):
        truth = dict(SF_c_Rcc=.85,SF_b_Rcc=1.15,SF_c_Rbb=1.20,SF_b_Rbb=.90)
        if stage=="asimov":
            truth = dict.fromkeys(names,1.)
        m["truth"]=truth
        m["max_error"]=max(abs(values[k]-v) for k,v in truth.items())
        assert m["max_error"] < .005
    for r,c in m["channels"].items():
        n = len(c["data"])
        def array(key, method="GetBinContent"):
            h = file.Get("shapes_fit_s/"+r+"/"+key)
            # FitDiagnostics pads unequal channel binnings to the largest number of bins.
            assert h.GetNbinsX()>=n and abs(h.Integral(n+1,h.GetNbinsX()+1))<1.e-4, (key,r,n,h.GetNbinsX(),h.Integral(n+1,h.GetNbinsX()+1))
            return np.array([getattr(h,method)(i+1) for i in range(n)])
        mc = np.array([array(f+"_2024") for f in m["groups"]])
        total = array("total")
        c.update(postfit=mc.tolist(),total_postfit=total.tolist(),total_error=array("total","GetBinError").tolist(),
                 max_component_gap=float(np.max(abs(mc.sum(0)-total))))
        if stage in ("observed","bound"):
            y=np.asarray(c["data"])
            c.update(prefit_deviance=deviance(y,np.sum(c["prefit"],axis=0)),postfit_deviance=deviance(y,total))
    m["postfit_yields"] = np.array([np.sum(c["postfit"],axis=1) for c in m["channels"].values()]).T.tolist()
    file.Close()
    return m


def collect(out):
    recs, rows = [], []
    for pt in (300,350,425):
        for mode in ("nominal","reweight","pair"):
            if pt!=350 and mode=="pair":
                continue
            folder=out/f"pt{pt}"/mode
            for stage in ("observed","asimov","inject","bound"):
                if stage!="observed" and not (folder/f"fitDiagnostics.{stage}.root").exists():
                    continue
                m=read(folder,stage)
                recs.append(m)
                print(pt,mode,stage,m["status"],m["covQual"],m["values"],m["boundary"],flush=True)
                for k,v in m["values"].items():
                    lo,hi=m["errors"][k]
                    rows.append(dict(pt=pt,mode=mode,stage=stage,poi=k,value=v,err_down=lo,err_up=hi,
                                     status=m["status"],covQual=m["covQual"],boundary=" ".join(m["boundary"])))
    (out/"results.json").write_text(json.dumps(recs,allow_nan=False)+"\n")
    with (out/"results.csv").open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("output",type=Path)
    collect(p.parse_args().output)
