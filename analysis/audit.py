"""Replay stored cutoff blocks and write the audit tables. No third-party imports."""
from pathlib import Path
from collections import defaultdict
from fractions import Fraction as F
import csv, json, argparse, heapq, bisect
from bounds import endpoints,replay

ROOT=Path(__file__).resolve().parent
NAMES=("scifact","nfcorpus","arguana","scidocs")
RIVALS=("b70","b50","tfidf")

def one(model, rel):
    f,a,A,_=model
    if not A: return f,f,F(f),f
    hits=len(rel.intersection(A))
    return (f+max(0,a+hits-len(A)), f+min(a,hits),
            f+F(a*hits,len(A)), f+len(rel.intersection(A[:a])))

def policy(lo,hi):
    if lo>0: return "+"
    if hi<0: return "-"
    if hi==lo: return "zero"
    if lo<0<hi: return "both"
    return "touch"

def certify(active,which):
    # Build a precedence graph with one auxiliary separator per mixed block.
    # Min-heap Kahn algorithm; a cycle is inconclusive for other local optima.
    edges=defaultdict(list)
    indeg=defaultdict(int)
    sep=0
    for A,B,a,b,rel,n,ol,oh in active:
        order=ol if which==0 else oh
        p={d:j for j,d in enumerate(order)}
        for s,cap in ((A,a),(B,b)):
            if not s: continue
            sep-=1
            for j,d in enumerate(sorted(s,key=p.get)):
                u,v=(d,sep) if j<cap else (sep,d)
                edges[u].append(v)
                indeg[u]+=0
                indeg[v]+=1
    todo=[d for d,v in indeg.items() if v==0]
    heapq.heapify(todo)
    pos={}
    acyclic=True
    unprocessed=set(range(sep,0))
    while todo or unprocessed:
        if not todo:
            acyclic=False
            u=min(unprocessed, key=lambda v:(indeg[v],-v))
            heapq.heappush(todo,u)
        u=heapq.heappop(todo)
        if u>=0: pos[u]=len(pos)
        else: unprocessed.remove(u)
        for v in edges[u]:
            if v<0 and v not in unprocessed: continue
            indeg[v]-=1
            if indeg[v]==0: heapq.heappush(todo,v)
    assert len(pos)==sum(d>=0 for d in indeg)
    val=F(0)
    for A,B,a,b,rel,n,ol,oh in active:
        val += F(len(rel.intersection(sorted(A,key=pos.get)[:a]))
                 -len(rel.intersection(sorted(B,key=pos.get)[:b])), n)
    return val, int(acyclic), list(pos)

def improve(active,direction,initial):
    """Find an explicit global order by exact single-document reinsertions."""
    order=initial[:]
    pos={d:i for i,d in enumerate(order)}
    incident=defaultdict(list)
    mobile=set()
    for A,B,a,b,rel,n,ol,oh in active:
        for s,cap,sgn in ((A,a,1),(B,b,-1)):
            if not s: continue
            record=(sorted(s,key=pos.get),cap,rel,F(sgn*direction,n))
            mobile.update(rel.intersection(s))
            for d in s: incident[d].append(record)
    for sweep in range(3):
        changed=False
        for d in sorted(mobile,reverse=(sweep==1)):
            # Increment when d moves from just before to just after pivot.
            event=defaultdict(F)
            for group,cap,rel,wt in incident[d]:
                pivot=group[cap-1] if pos[d]>pos[group[cap-1]] else group[cap]
                if (pivot in rel)!=(d in rel):
                    event[pivot]+=wt if pivot in rel else -wt
            current=sum(v for u,v in event.items() if pos[u]<pos[d])
            value=best=0
            anchor=None
            for u in sorted(event,key=pos.get):
                value+=event[u]
                if value>best:
                    best,anchor=value,u
            if best<=current: continue
            changed=True
            order.pop(pos[d])
            idx=0 if anchor is None else pos[anchor]+int(pos[anchor]<pos[d])
            order.insert(idx,d)
            pos={v:i for i,v in enumerate(order)}
            for group,cap,rel,wt in incident[d]:
                group.remove(d)
                bisect.insort(group,d,key=pos.get)
        if not changed: break
    val=F(0)
    for A,B,a,b,rel,n,ol,oh in active:
        val+=F(len(rel.intersection(sorted(A,key=pos.get)[:a]))
               -len(rel.intersection(sorted(B,key=pos.get)[:b])),n)
    return val,order

def audit(data, name, mode, bits, k, rival, log, witnesses):
    sums=[F(0)]*12
    split=mixed=shared=shrunk=both=identical=0
    fixed=F(0)
    active=[]
    for q,n,rel,models in data:
        ma,mb=models[0],models[rival]
        fa,a,A,sa=ma
        fb,b,B,sb=mb
        la,ua,ea,da=one(ma,rel)
        lb,ub,eb,db=one(mb,rel)
        il,iu=la-ub,ua-lb
        split+=bool(sa or sb)
        mixed+=bool(A or B)
        both+=bool(A and B)
        same=A==B and a==b
        identical+=bool(A and same)
        overlap=bool(A and B and (same or not set(A).isdisjoint(B)))
        shared+=overlap
        if same:
            lo=hi=0
        else:
            lo,hi,ol,oh=endpoints(A,B,a,b,rel.__contains__,True)
            for v,w in ((lo,ol),(hi,oh)):
                assert len(w)==len(set(w))==len(set(A)|set(B))
                assert replay(w,A,B,a,b,rel.__contains__)==v
        if lo==hi:
            fixed+=F(fa-fb+lo,n)
        else:
            fixed+=F(fa-fb,n)
            active.append((A,B,a,b,rel,n,ol,oh))
        lo+=fa-fb; hi+=fa-fb
        assert il<=lo<=ea-eb<=hi<=iu and lo<=da-db<=hi
        shrunk+=hi-lo<iu-il
        for j,v in enumerate([il,iu,lo,hi,ea,eb,da,db,ea-eb,da-db,
                              lo if same else il,hi if same else iu]):
            sums[j]+=F(v,n)
        if (iu>il or fa!=fb) and log is not None:
            log.writerow([mode,name,bits,k,RIVALS[rival-1],q,n,il,iu,lo,hi,str(ea-eb),da-db,sa,sb])
    N=len(data)
    il,iu,lo,hi,ea,eb,da,db,mean,doc,cl,cu=[v/N for v in sums]
    cert=[]
    for t,end in enumerate((lo,hi)):
        part,dag,order=certify(active,t)
        achieved=(fixed+part)/N
        assert lo<=achieved<=hi and (not dag or achieved==end)
        cert.append((achieved,dag,order))
        witnesses.write(json.dumps([mode,name,bits,k,RIVALS[rival-1],t,str(achieved),dag,order],
                                   separators=(",",":"))+"\n")
    gl=min(doc,cert[0][0],cert[1][0])
    gh=max(doc,cert[0][0],cert[1][0])
    before=int(gl<0<gh)
    initial_exact=int(gl==lo and gh==hi)
    if lo<0<hi and not before:
        direction=-1 if gl>=0 else 1
        part,order=improve(active,direction,cert[int(direction>0)][2])
        achieved=(fixed+part)/N
        assert lo<=achieved<=hi
        witnesses.write(json.dumps([mode,name,bits,k,RIVALS[rival-1],2,str(achieved),0,order],
                                   separators=(",",":"))+"\n")
        gl=min(gl,achieved); gh=max(gh,achieved)
    return dict(mode=mode,dataset=name,bits=bits,k=k,rival=RIVALS[rival-1],queries=N,
        split=split,mixed=mixed,both=both,overlap=shared,same=identical,shrink=shrunk,
        variable=len(active),ind_lo=float(il),ind_hi=float(iu),pair_lo=float(lo),pair_hi=float(hi),
        expectation_A=float(ea),expectation_B=float(eb),mean=float(mean),doc_A=float(da),
        doc_B=float(db),doc=float(doc),ind_width=float(iu-il),pair_width=float(hi-lo),
        cancel_width=float(cu-cl),cancel_sign=policy(cl,cu),ind_sign=policy(il,iu),
        pair_sign=policy(lo,hi),global_lo_seen=float(gl),
        global_hi_seen=float(gh),global_low_exact=int(gl==lo),global_high_exact=int(gh==hi),
        dag_low=cert[0][1],dag_high=cert[1][1],initial_both=before,initial_exact=initial_exact,
        global_both_seen=int(gl<0<gh),
        pair_lo_fraction=str(lo),pair_hi_fraction=str(hi))

def run(blocks,out):
    out.mkdir(exist_ok=True,parents=True)
    rows=[]
    with (out/"queries.csv").open("w",newline="",encoding="utf-8") as detail, \
         (out/"witnesses.jsonl").open("w",newline="\n",encoding="utf-8") as witnesses:
        log=csv.writer(detail,lineterminator="\n")
        log.writerow("mode dataset bits k rival index denominator ind_lo ind_hi pair_lo pair_hi expectation doc split_A split_B".split())
        for name in NAMES:
            for mode in ("all","positive"):
                src=blocks/(name+("_positive" if mode=="positive" else "")+".jsonl")
                groups=defaultdict(list)
                with src.open() as f:
                    for line in f:
                        q,bits,k,n,rel,models=json.loads(line)
                        groups[bits,k].append((q,n,set(rel),models))
                for (bits,k),data in groups.items():
                    assert [x[0] for x in data]==list(range(len(data)))
                    for rival in range(1,4):
                        rows.append(audit(data,name,mode,bits,k,rival,log,witnesses))
                print("checked",name,mode,flush=True)
    with (out/"summary.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator="\n")
        w.writeheader(); w.writerows(rows)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--blocks",type=Path,default=ROOT/"blocks")
    p.add_argument("--out",type=Path,default=ROOT/"results")
    args=p.parse_args()
    run(args.blocks,args.out)
