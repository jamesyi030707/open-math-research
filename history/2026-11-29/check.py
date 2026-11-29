"""Linear consistency of the locked 18-vertex residual graph."""
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import json

SOURCE = Path(__file__).resolve().parent / "../2026-10-24/independent/residual_candidate.json"


def need(ok, what):
    if not ok:
        raise ValueError(what)


def rank(rows):
    pivots = {}
    for row in rows:
        while row:
            k = row.bit_length() - 1
            if k not in pivots:
                pivots[k] = row
                break
            row ^= pivots[k]
    return len(pivots)


def main():
    info = json.loads(SOURCE.read_text())
    rows = [int(row, 16) for row in info["basis_hex"]]
    words = [0]
    for g in rows:
        words += [w ^ g for w in words]
    need(len(words) == len(set(words)) == 1024, "residual dimension")
    a = words[2]
    need(a == 0x6293dc808 and a.bit_count() == 14, "fixed anchor")
    labels = [u for u in range(1024) if not u & 2]
    v = [u for u in labels if (words[u] & ~a).bit_count() == 7]
    need(len(v) == 18 and rank(v) == 9, "vertex rank")
    need(all((words[u] & a).bit_count() == 7 for u in v), "known block")
    groups = defaultdict(list)
    for u, t in combinations(v, 2):
        if ((words[u] ^ words[t]) & ~a).bit_count() == 8:
            groups[u ^ t].append((u, t))
    # Separate reconstruction by translating the vertex set for each sum.
    for s in labels:
        tg = sorted((u, u ^ s) for u in v if u < u ^ s and u ^ s in v)
        if (words[s] & ~a).bit_count() == 8:
            need(tg == groups.get(s, []), "translate check")
        else:
            need(s not in groups, "unexpected group")
    hist = Counter(map(len, groups.values()))
    need(hist == {1: 10, 2: 10, 3: 2, 6: 1}, "edge group histogram")
    d = {s: (words[s] & a).bit_count() for s in groups}
    need(Counter(d.values()) == {6: 6, 8: 17}, "group weights")
    need({k: sum(len(groups[s]) for s in d if d[s] == k)
                  for k in (6,8)} == {6: 8, 8: 34}, "edge weights")
    need(all(((words[u] ^ words[t]) & a).bit_count() == d[s]
             for s, es in groups.items() for u,t in es), "known-block check")
    ex = groups[592]
    need(ex == [(41,633), (92,524), (104,568), (120,552),
                (217,649), (284,844)] and d[592] == 8, "six-edge example")
    # 1 is distance 6 and 0 is distance 8. Both unknown labels can be
    # flipped in one edge without changing their XOR there.
    old_model = {e: (0, int(d[s] == 6)) for s, es in groups.items() for e in es}
    patched = old_model.copy()
    patched[ex[0]] = (1, 1)
    need(all(patched[e][0] ^ patched[e][1] == int(d[s] == 6)
             for s, es in groups.items() for e in es), "old labels still pass")
    need(patched[ex[0]] != patched[ex[1]], "linear consistency fails")

    # Evaluate degree <= 2 with zero constant, restricting to the span
    # of these even projected sums. The ambient coordinates suffice.
    mons = [(i,) for i in range(10)] + list(combinations(range(10), 2))
    mats = [sum(all((s >> i) & 1 for i in m) << j for j,m in enumerate(mons))
            for s in sorted(groups)]
    columns = [sum(((row >> j) & 1) << i for i,row in enumerate(mats))
               for j in range(len(mons))]
    need(rank(groups) == 8 and rank(mats) == rank(columns) == 23,
         "full degree-two evaluation rank")
    print(json.dumps({
        "vertices": v, "edges": sum(map(len, groups.values())),
        "distinct_sums": len(groups), "sum_rank": rank(groups),
        "edge_count_per_sum_histogram": dict(sorted(hist.items())),
        "repeat_equalities_per_unknown_block": sum(map(len, groups.values()))-len(groups),
        "sum_known_block_distance_histogram": dict(sorted(Counter(d.values()).items())),
        "six_edge_example": {"sum":592, "pairs":ex, "known_block_distance":d[592]},
        "edgewise_labels_counterexample": {"flipped_edge":ex[0], "comparison_edge":ex[1]},
        "quadratic_evaluation_rank": rank(mats),
        "new_exclusion_of_a_lift": False
    }, indent=2))


if __name__ == "__main__":
    main()
