"""Exhaustive checks by Venn-class size and labels, plus extra weighted cases."""
import itertools as it
from random import Random
from bounds import endpoints, replay

def check(A,B,g,perms,capacities,binary):
    def get(x):
        return g[x]
    sa,sb = set(A),set(B)
    values = []
    for perm in perms:
        left = list(it.accumulate((g[x] for x in perm if x in sa), initial=0))
        right = list(it.accumulate((g[x] for x in perm if x in sb), initial=0))
        values.append((left,right))
    for a,b in capacities:
        lo,hi,ol,oh = endpoints(A,B,a,b,get,binary)
        exhaustive = [l[a]-r[b] for l,r in values]
        assert (lo,hi) == (min(exhaustive),max(exhaustive))
        for opt,o in [(lo,ol),(hi,oh)]:
            assert len(o)==len(set(o)) and set(o)==sa|sb
            assert replay(o,A,B,a,b,get)==opt
    return len(capacities),len(capacities)*len(perms)

if __name__ == "__main__":
    for mode in ("binary","weighted"):
        ncase=norder=0
        rng = Random(3317)
        for n in range(7 if mode=="binary" else 8):
            perms=list(it.permutations(range(n)))
            if mode=="binary":
                for x in range(n+1):
                    for y in range(n+1-x):
                        c=n-x-y
                        A=list(range(x+c))
                        B=list(range(x,n))
                        caps=list(it.product(range(len(A)+1),range(len(B)+1)))
                        # Within a class, label permutations are isomorphic.
                        for i,j,k in it.product(range(x+1),range(c+1),range(y+1)):
                            g=[1]*i+[0]*(x-i)+[1]*j+[0]*(c-j)+[1]*k+[0]*(y-k)
                            ct,ordct=check(A,B,g,perms,caps,True)
                            ncase+=ct; norder+=ordct
            else:
                for _ in range(100):
                    classes=[rng.randrange(3) for i in range(n)]
                    A=[i for i,t in enumerate(classes) if t!=1]
                    B=[i for i,t in enumerate(classes) if t!=0]
                    g=[rng.randint(-9,9) for i in range(n)]
                    a,b=rng.randrange(len(A)+1),rng.randrange(len(B)+1)
                    ct,ordct=check(A,B,g,perms,[(a,b)],False)
                    ncase+=ct; norder+=ordct
        print(mode,ncase,"instances,",norder,"permutation-instance evaluations")
