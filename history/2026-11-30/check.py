"""Exact polar ranks on the locked weight-eight slice; Python 3.10+."""
from collections import Counter
from itertools import combinations
from pathlib import Path
import json

def need(test, label):
    if not test:
        raise ValueError(label)

def parity(x):
    return x.bit_count() & 1

def span(vectors):
    s = [0]
    for x in vectors:
        s += [x ^ y for y in s]
    return s

def eliminate(rows, width):
    r = list(rows)
    piv = []
    for j in range(width):
        z = next((i for i in range(len(piv), len(r)) if r[i] >> j & 1), None)
        if z is None:
            continue
        k = len(piv)
        r[k], r[z] = r[z], r[k]
        for i in range(len(r)):
            if i != k and r[i] >> j & 1:
                r[i] ^= r[k]
        piv.append(j)
    return r, piv

def main():
    src = Path(__file__).resolve().parent / "../2026-10-24/independent/residual_candidate.json"
    w = span(int(x,16) for x in json.loads(src.read_text())["basis_hex"])
    need(len(set(w)) == 1024, "generator")
    a = w[2]
    need(a == 0x6293dc808 and a.bit_count() == 14, "anchor")
    s = [i for i in range(1024) if not i & 2 and (w[i] & ~a).bit_count() == 8]
    p = {i for i in range(1024) if not i & 2 and parity(w[i] & ~a)==0}
    basis = []
    for i in s:
        if i not in span(basis):
            basis.append(i)
    need(len(s)==33 and len(basis)==8 and set(span(basis))==p, "slice and span")
    enc = {v:i for i,v in enumerate(span(basis))}
    pairs = list(combinations(range(8),2))
    def eval_at(x):
        return x | sum(((x >> i & 1) & (x >> j & 1)) << (k+8)
                       for k,(i,j) in enumerate(pairs))
    X = [eval_at(enc[i]) for i in s]
    weights = [(w[i] & a).bit_count() for i in s]
    need(set(weights)=={6,8}, "known block weights")
    y = [t//2%2 for t in weights]
    goal = sum(b << j for j,b in enumerate(y))
    n = 36
    r, piv = eliminate([m | (b<<n) for m,b in zip(X,y)],n)
    need(len(piv)==29 and not any(r[len(piv):]), "consistent affine space")
    free = sorted(set(range(n))-set(piv))
    polys = set()
    for subset in range(1 << len(free)):
        f = sum(((subset>>k)&1)<<j for k,j in enumerate(free))
        f ^= sum((parity(row&f) ^ (row>>n))<<j for j,row in zip(piv,r))
        need(all(parity(f&m)==b for m,b in zip(X,y)), "evaluate solution")
        polys.add(f)
    need(len(polys)==128, "affine cardinality")
    def polar(f):
        return [sum(((f>>(8+k))&1) << (j if i==z else i)
                    for k,(i,j) in enumerate(pairs) if z in (i,j)) for z in range(8)]
    ranks = Counter()
    low = []
    # Independent direct bilinear evaluation for every output form.
    for f in polys:
        mat = polar(f)
        val = lambda x: parity(eval_at(x)&f)
        need(all(((mat[i]>>j)&1) == (val((1<<i)^(1<<j))^val(1<<i)^val(1<<j))
                 for i in range(8) for j in range(8)), "polar evaluation")
        pr = len(eliminate(mat,8)[1])
        ranks[pr] += 1
        if pr == 2:
            low.append(hex(f))
    need(ranks == {2:1,4:29,6:82,8:16} and low == ["0x10202244"],
         "polar rank profile and unique rank-two extension")
    # Actual known-block restriction, not a realization of the unknown blocks.
    q = [((w[x] & a).bit_count()//2) % 2 for x in span(basis)]
    known = sum(q[1<<i]<<i for i in range(8))
    known |= sum((q[(1<<i)^(1<<j)]^q[1<<i]^q[1<<j])<<(8+k)
                 for k,(i,j) in enumerate(pairs))
    need(known in polys and all(q[x]==parity(eval_at(x)&known) for x in range(256)),
         "known block positive control")
    print(json.dumps({"basis":basis,"projected_weight_eight_words":s,
                      "evaluation_rank":len(piv),"abstract_forms":len(polys),
                      "polar_rank_histogram":dict(sorted(ranks.items())),
                      "minimum_odd_multiplicity_classes":min(ranks)+2,
                      "known_block_polar_rank":len(eliminate(polar(known),8)[1]),
                      "unique_rank_two_form_hex":low[0],
                      "known_block_form_hex":hex(known),"new_lift_exclusion":False},
                     indent=2))

if __name__=="__main__":
    main()
