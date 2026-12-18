"""Reconstruct numerical comparisons and counts from the experiment summary."""
import csv
from statistics import mean
from pathlib import Path
from collections import Counter
from fractions import Fraction
root=Path(__file__).resolve().parent
path=root/"results"/"summary.csv"
if not path.exists(): path=root/"summary.csv"
with path.open() as f: rows=list(csv.DictReader(f))
assert len(rows)==288
for mode in ("all","positive"):
    sub=[r for r in rows if r["mode"]==mode]
    assert len(sub)==144
    print("\nPolicy",mode)
    print("Independent to paired",Counter((r["ind_sign"],r["pair_sign"]) for r in sub))
    assert all(r["pair_sign"]==r["cancel_sign"] for r in sub)
    print("group    comparisons  widths in pp (separate/equal/paired)  narrower (vs separate/equal)  reversals (separate/paired)  first/final  exact")
    for kind,v in ([("dataset",x) for x in ("scifact","nfcorpus","arguana","scidocs")]+
                   [("bits",x) for x in ("0","8","6","4")]+[("mode",mode)]):
        g=[r for r in sub if r[kind]==v]
        widths=[100*mean(float(r[c+"_width"]) for r in g) for c in ("ind","cancel","pair")]
        nar=[sum(float(r[c+"_width"])>float(r["pair_width"]) for r in g) for c in ("ind","cancel")]
        flips=[sum(r[c+"_sign"]=="both" for r in g) for c in ("ind","pair")]
        seen=[sum(int(r[c]) for r in g) for c in ("initial_both","global_both_seen")]
        exact=sum(int(r["global_low_exact"])*int(r["global_high_exact"]) for r in g)
        print(v,len(g),[round(w,6) for w in widths],nar,flips,seen,exact)
    assert nar==([91,60] if mode=="all" else [82,60])
    assert flips==([84,65] if mode=="all" else [70,65])
    assert seen==[58,65] and exact==104
    print("Opposite ID and expected signs",sum(float(r["mean"])*float(r["doc"])<0 for r in sub))
    print("Tighter queries",sum(int(r["shrink"]) for r in sub),
          "beyond exact cancellation",sum(int(r["shrink"])-int(r["same"]) for r in sub))
    print("ArguAna raw/8/6/4-bit hit differences")
    for r in sub:
        if (r["dataset"],r["rival"],r["k"])==("arguana","b70","1"):
            print(r["bits"],[str(1406*Fraction(r[c])) for c in ["pair_lo_fraction","pair_hi_fraction"]])
