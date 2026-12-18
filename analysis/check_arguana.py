"""Check the five absent positives and the raw mixed pairs using the original archive."""
import argparse,json,hashlib,zipfile,csv,re
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument("--data",type=Path,default=ROOT/"data")
folder=p.parse_args().data
file=folder/"arguana.zip"
assert hashlib.sha256(file.read_bytes()).hexdigest()=="cfdf79adce27a401b3cd3ea267903134dbfab2c6afeb95d7fe5724a00bf7557b"
with zipfile.ZipFile(file) as z:
    docs={d["_id"]:(d.get("title") or "")+" "+d["text"] for d in map(json.loads,z.open("arguana/corpus.jsonl"))}
    ids=sorted(docs)
    judged=sorted(line.decode().split() for line in list(z.open("arguana/qrels/test.tsv"))[1:])
assert len(judged)==len(set(q for q,_,_ in judged))==1406
missing={i for i,(q,d,s) in enumerate(judged) if d not in docs}
assert missing=={312,438,1060,1305,1318}
checked=0
pairs=Counter()
for line in (ROOT/"blocks"/"arguana.jsonl").open():
    i,b,k,n,r,ms=json.loads(line)
    if i in missing:
        assert not r and all(m[0]==0 and m[1]==0 for m in ms)
        checked+=1
    if b==0 and k==1 and (ms[0][2] or ms[1][2]):
        assert ms[0][1:3]==ms[1][1:3] and len(ms[0][2])==2
        x,y=[docs[ids[j]] for j in ms[0][2]]
        X,Y=[re.findall(r"\w+",s.lower()) for s in (x,y)]
        pairs["identical" if x==y else "distinct"]+=1
        assert len(X)==len(Y)
assert checked==60 and pairs=={"identical":10,"distinct":4}
print("Five missing positives have zero contribution in every primary cell.")
print("Of 14 raw mixed query pairs at rank one, 10 have identical title-plus-text.")
print("Dropping the five queries multiplies all ArguAna gaps by",1406/1401)
