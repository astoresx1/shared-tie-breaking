"""Independent binary count enumeration and replay of every saved global witness.
Does not import audit or bounds. Run with asserts enabled.
"""
import csv,json
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def enumerate_bounds(A,B,a,b,rel):
    X,Y,C=A-B,B-A,A&B
    x,y,c=len(X),len(Y),len(C)
    rx,ry,rc=len(X&rel),len(Y&rel),len(C&rel)
    def low(n,r,t): return max(0,t-(n-r))
    lower,upper=a+1,-b-1
    for i in range(max(0,a-x),min(a,c)+1):
        for j in range(max(0,b-y),min(b,c)+1):
            p,q=a-i,b-j
            d=i-j
            left=low(x,rx,p)-min(q,ry)
            right=min(p,rx)-low(y,ry,q)
            if d>=0:
                left+=low(c,rc,d); right+=min(rc,d)
            else:
                left-=min(rc,-d); right-=low(c,rc,-d)
            lower=min(lower,left); upper=max(upper,right)
    return lower,upper

def verify():
    if not __debug__: raise ValueError("Remove -O")
    orders=defaultdict(list)
    for line in (ROOT/"results"/"witnesses.jsonl").open():
        mode,name,bits,k,rival,t,value,dag,seq=json.loads(line)
        pos={d:i for i,d in enumerate(seq)}
        assert len(pos)==len(seq)
        orders[mode,name,bits,k,rival].append((F(value),pos))
    byset=defaultdict(list)
    detail={}
    with (ROOT/"results"/"queries.csv").open() as f:
        for r in csv.DictReader(f):
            sig=(r["mode"],r["dataset"],int(r["bits"]),int(r["k"]),r["rival"],int(r["index"]))
            assert sig not in detail
            detail[sig]=(int(r["pair_lo"]),int(r["pair_hi"]))
    with (ROOT/"results"/"summary.csv").open() as f:
        for r in csv.DictReader(f): byset[r["mode"],r["dataset"]].append(r)
    total=cases=perms=0
    for (mode,name),rows in byset.items():
        groups=defaultdict(list)
        for line in (ROOT/"blocks"/(name+("_positive" if mode=="positive" else "")+".jsonl")).open():
            idx,bits,k,n,R,ms=json.loads(line)
            groups[bits,k].append((n,set(R),ms))
        for r in rows:
            bits,k,rival=int(r["bits"]),int(r["k"]),r["rival"]
            data=groups[bits,k]
            saved=orders[mode,name,bits,k,rival]
            N=len(data)
            assert N==int(r["queries"]) and 2<=len(saved)<=3
            low=high=F(0)
            vals=[F(0)]*(1+len(saved))
            for idx,(n,R,ms) in enumerate(data):
                f,a,A,_=ms[0]; g,b,B,_=ms[("ref","b70","b50","tfidf").index(rival)]
                l,h=enumerate_bounds(set(A),set(B),a,b,R)
                assert (f-g+l,f-g+h)==detail.pop((mode,name,bits,k,rival,idx),(0,0))
                low+=F(f-g+l,n); high+=F(f-g+h,n)
                for i,(_,pos) in enumerate([(None,{})]+saved):
                    key=lambda d:pos.get(d,len(pos)+d)
                    diff=f-g+sum(d in R for d in sorted(A,key=key)[:a])-sum(d in R for d in sorted(B,key=key)[:b])
                    assert l<=diff-f+g<=h
                    vals[i]+=F(diff,n)
            assert low/N==F(r["pair_lo_fraction"]) and high/N==F(r["pair_hi_fraction"])
            assert [v/N for v in vals[1:]]==[v for v,_ in saved]
            assert float(vals[0]/N)==float(r["doc"])
            assert int(min(vals)<0<max(vals))==int(r["global_both_seen"])
            assert float(min(vals)/N)==float(r["global_lo_seen"])
            assert float(max(vals)/N)==float(r["global_hi_seen"])
            total+=1; cases+=N; perms+=len(saved)
        print("verified",name,mode,len(rows),flush=True)
    assert not detail
    print(total,"cells,",cases,"query comparisons,",perms,"saved global orders")

if __name__=="__main__": verify()
