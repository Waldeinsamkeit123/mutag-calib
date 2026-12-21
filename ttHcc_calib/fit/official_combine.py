"""Local FitDiagnostics driver for the three-region and upstream pass/fail cards."""
import argparse
import subprocess
from pathlib import Path

import ROOT

ROOT.gROOT.SetBatch(True)


def execute(folder, name, cmd, output=None):
    print(folder.name, *cmd, flush=True)
    with (folder/(name+".log")).open("w") as log:
        log.write(" ".join(cmd)+"\n")
        log.flush()
        if output:
            with (folder/output).open("w") as out:
                subprocess.run(cmd, cwd=folder, check=True, stdout=out, stderr=log)
        else:
            subprocess.run(cmd, cwd=folder, check=True, stdout=log, stderr=subprocess.STDOUT)


def fit(folder, stage):
    pair = folder.name == "pair"
    regions = {"Pass":"dt-pass", "Fail":"dt-fail"} if pair else {r:r for r in ("Rcc","Rbb","RF")}
    inputs = [f"{r}={sub}/datacard.txt" for r,sub in regions.items()]
    if stage == "observed" or not (folder/"workspace.root").exists():
        execute(folder, "combineCards", ["combineCards.py", *inputs], "combined.txt")
        execute(folder, "workspace", ["text2workspace.py", "combined.txt", "-m", "125", "-o", "workspace.root"])
    suffixes = [""] if pair else ["_Rcc", "_Rbb"]
    pois = ["SF_"+f+s for s in suffixes for f in ("c","b")]
    fixed = ["r", *["SF_light"+s for s in suffixes]]
    settings = [f"{x}=1" for x in fixed]
    extra = []
    if stage == "bound":
        extra = ["--setParameterRanges", "SF_b_Rcc=0,10"]
    elif stage != "observed":
        extra = ["-t", "-1", "--expectSignal", "1"]
        truth = [1.]*len(pois) if stage=="asimov" else [.85,1.15,1.2,.90]
        settings.extend(f"{p}={v}" for p,v in zip(pois,truth))
    cmd = ["combine", "-M", "FitDiagnostics", "-d", "workspace.root", "-m", "125",
           "--name", "."+stage, "--skipBOnlyFit", "--saveWorkspace", "--saveShapes",
           "--saveWithUncertainties", "--saveOverallShapes", "--redefineSignalPOIs", ",".join(pois),
           "--setParameters", ",".join(settings), "--freezeParameters", ",".join(fixed),
           "--ignoreCovWarning", "--cminFallbackAlgo", "Minuit2,Simplex,0:0.1",
           "--cminFallbackAlgo", "Minuit2,Migrad,1:0.1", *extra]
    for strategy in (0,1):
        execute(folder, stage+str(strategy), cmd+["--cminDefaultMinimizerStrategy",str(strategy)])
        file = ROOT.TFile.Open(str(folder/f"fitDiagnostics.{stage}.root"))
        result = file.Get("fit_s")
        if result:
            print("Fit",folder,stage,result.status(),result.covQual(),result.edm(),flush=True)
            for p in result.floatParsFinal():
                if not p.GetName().startswith("prop_bin"):
                    print(p.GetName(),p.getVal(),p.getError(),flush=True)
            if result.status()==0 and result.covQual()==3:
                break
        if strategy and not result:
            raise RuntimeError(f"No fit_s in {folder}")
        file.Close()


if __name__=="__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("output",type=Path)
    cli.add_argument("--pt",type=int,nargs="+",default=[350,300,425])
    cli.add_argument("--check-bound",action="store_true",help="Only repeat the existing nominal workspaces with SF_b_Rcc <= 10")
    args = cli.parse_args()
    for pt in args.pt:
        path = args.output / f"pt{pt}"
        if args.check_bound:
            fit(path/"nominal","bound")
            continue
        fit(path/"nominal","observed")
        if pt==350:
            fit(path/"nominal","asimov")
            fit(path/"nominal","inject")
            fit(path/"pair","observed")
        fit(path/"reweight","observed")
