"""Compare a new build with the last published one and refuse obvious data loss. usage: guard.py <new.json> <last.json>
Fails if: fewer days than before; club km for days already published fell by more than 2%; a runner disappeared;
or someone's km for a published day dropped by more than 0.5 km and 2%. Set FORCE=1 to publish anyway (say why in the pack)."""
import sys, json, os
from collections import defaultdict
new, last = sys.argv[1], sys.argv[2]
if not os.path.exists(last): print("guard: no previous build to compare with"); sys.exit(0)
A, B = json.load(open(last)), json.load(open(new)); N = A['through']; bad = []
def per(D):
    m = defaultdict(float)
    for a in D['acts']:
        if a[1] <= N: m[(a[0], a[1])] += a[2]
    return m
pa, pb = per(A), per(B)
if B['through'] < N: bad.append(f"new build covers day {B['through']}, the published one day {N}")
ta, tb = sum(pa.values()), sum(pb.values())
if tb < ta * 0.98: bad.append(f"club km for days 1-{N} fell from {ta:.1f} to {tb:.1f}")
gone = sorted({k[0] for k in pa} - {k[0] for k in pb})
if gone: bad.append("runners missing from the new build: " + ', '.join(gone))
for k, v in pa.items():
    w = pb.get(k, 0)
    if v - w > 0.5 and w < v * 0.98: bad.append(f"{k[0]} day {k[1]}: {v:.2f} -> {w:.2f} km")
print(f"guard: days 1-{N} {ta:.1f} -> {tb:.1f} km, runners {len({k[0] for k in pa})} -> {len({k[0] for k in pb})}, new build through day {B['through']}")
for b in bad: print("  GUARD", b)
if bad and os.environ.get('FORCE') != '1': print("guard: NOT publishing (FORCE=1 to override)"); sys.exit(1)
