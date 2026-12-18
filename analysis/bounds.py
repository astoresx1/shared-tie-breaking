"""Exact per-query endpoints for a common tie order. Standard library only."""
from itertools import chain

def order_for_max(A, B, a, b, gain, binary=False):
    """Return (maximum, witness permutation) on two boundary sets.
    Documents have distinct hashable IDs. gain is callable. If binary=True
    its values must be 0 and 1. A and B must have no duplicate entries.
    """
    sa, sb = set(A), set(B)
    assert len(sa) == len(A) and len(sb) == len(B)
    X = [x for x in A if x not in sb]
    Y = [y for y in B if y not in sa]
    C = [x for x in A if x in sb]
    x,y,c = len(X),len(Y),len(C)
    assert 0 <= a <= x+c and 0 <= b <= y+c
    lo = (max(0,a-c), max(0,y-b), 0)
    hi = (min(x,a), min(y,y-b+c), c)
    h = a-b+y
    def rank(seq):
        if binary:
            plus, zero = [], []
            for item in seq:
                (plus if gain(item) else zero).append(item)
            return plus + zero
        return sorted(seq, key=gain, reverse=True)
    groups = [rank(g) for g in (X,Y,C)]
    # Fill the lower quotas first. A fixed tag preserves group membership.
    optional = [(i,d) for i,g in enumerate(groups) for d in g[lo[i]:hi[i]]]
    if binary:
        optional = ([p for p in optional if gain(p[1])]
                    + [p for p in optional if not gain(p[1])])
    else:
        optional.sort(key=lambda p:gain(p[1]), reverse=True)
    best = None
    for minus in (False,True):
        r = h + c*minus - sum(lo)
        if not 0 <= r <= len(optional):
            continue
        counts = list(lo)
        for i,_ in optional[:r]:
            counts[i] += 1
        p,z,t = counts
        gx,gy,gc = groups
        i,j = a-p, b-(y-z)
        assert t == i-j+c*minus and 0 <= i <= c and 0 <= j <= c
        extra, rest = (gc[t:],gc[:t]) if minus else (gc[:t],gc[t:])
        m = min(i,j)
        witness = gx[:p]+gy[z:]+rest[:m]+extra+rest[m:]+gx[p:]+gy[:z]
        val = (sum(map(gain,gx[:p])) - sum(map(gain,gy[z:]))
               + (-1 if minus else 1)*sum(map(gain,extra)))
        if best is None or val > best[0]:
            best = (val,witness)
    assert best is not None
    return best

def replay(order,A,B,a,b,gain):
    """Apply a given total order independently to the two boundary sets."""
    sa,sb = set(A),set(B)
    return (sum(gain(d) for d in [d for d in order if d in sa][:a])
            -sum(gain(d) for d in [d for d in order if d in sb][:b]))

def endpoints(A,B,a,b,gain,binary=False):
    hi, oh = order_for_max(A,B,a,b,gain,binary)
    neg, ol = order_for_max(B,A,b,a,gain,binary)
    return (-neg,hi,ol,oh)
