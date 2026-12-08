# 0/1 Knapsack Blitz — exact solver, Python 3.13 stdlib only.
#
# Reads one test batch from /input/<id>.in (the only file in /input) and
# writes one answer line per case to /output/<id>.out.  Standard input is
# closed and standard output is not read, so everything goes through files.
# (For local testing: `python3 main.py <infile> <outfile>`.)
#
# Method selection per case (n = usable items, W = capacity, V = total value):
#   * nothing usable, or everything usable fits  -> trivial answer
#   * n <= 30                                    -> meet-in-the-middle
#     (a Pareto frontier can explode to millions of pairs on near-proportional
#      values, e.g. value ~= weight/1000, while MITM stays <= 2^15 pairs)
#   * huge n, tiny W                             -> per-weight top-k reduction,
#     then re-dispatch (only the W//w best items of each weight can ever be used)
#   * otherwise                                  -> Pareto-frontier DP, with an
#     abort valve (frontier > 4096 pairs) falling back to the cheaper of the
#     capacity DP (n*W cells) and the value DP (n*V cells), both done with
#     C-speed map() inner loops.
import os
import sys
from bisect import bisect_right
from itertools import islice


def dp_cap(items, W):
    """DP over capacities: dp[c] = best value with weight exactly <= c."""
    dp = [0] * (W + 1)
    for w, v in items:
        dp[w:] = list(map(max, dp[w:], map(v.__add__, dp)))
    return dp[W]


def dp_val(items, W):
    """DP over values: dp[x] = min weight achieving value x; answer is the
    largest x with dp[x] <= W.  Items here all have value >= 1."""
    V = 0
    for _, v in items:
        V += v
    INF = 1 << 62  # total weight <= 20000 * 10**12 < 2**62
    dp = [INF] * (V + 1)
    dp[0] = 0
    for w, v in items:
        dp[v:] = list(map(min, dp[v:], map(w.__add__, dp)))
    for a in range(V, -1, -1):
        if dp[a] <= W:
            return a
    return 0


def mitm(items, W):
    """Meet-in-the-middle for n <= 30: enumerate both halves, prune each to
    its Pareto frontier, then binary-search the best partner per left pair."""
    h = len(items) >> 1

    def gen(part):
        s = [(0, 0)]
        for w, v in part:
            s += [(a + w, b + v) for a, b in s]
        return s

    def prune(pairs):
        pairs.sort()
        ws = []
        vs = []
        best = -1
        for w, v in pairs:
            if v > best:
                best = v
                ws.append(w)
                vs.append(v)
        return ws, vs

    lw, lv = prune([p for p in gen(items[:h]) if p[0] <= W])
    rw, rv = prune([p for p in gen(items[h:]) if p[0] <= W])
    ans = 0
    br = bisect_right
    for w, v in zip(lw, lv):
        i = br(rw, W - w) - 1
        if i >= 0:
            s = v + rv[i]
            if s > ans:
                ans = s
    return ans


def frontier(items, W, fmax=4096):
    """Pareto-frontier DP: keep the list of (weight, value) pairs no other
    pair beats, merged linearly per item.  Returns None when the frontier
    grows past fmax (caller falls back to a plain DP)."""
    fr_w = [0]
    fr_v = [0]
    for w, v in items:
        cw = []
        cv = []
        for a, b in zip(fr_w, fr_v):
            na = a + w
            if na <= W:
                cw.append(na)
                cv.append(b + v)
        if not cw:
            continue
        mw = []
        mv = []
        i = j = 0
        nf = len(fr_w)
        nc = len(cw)
        best = -1
        fw = fr_w
        fv = fr_v
        while i < nf or j < nc:
            if j >= nc or (i < nf and fw[i] <= cw[j]):
                a = fw[i]
                b = fv[i]
                i += 1
                if j < nc and cw[j] == a:
                    if cv[j] > b:
                        b = cv[j]
                    j += 1
            else:
                a = cw[j]
                b = cv[j]
                j += 1
            if b > best:
                best = b
                mw.append(a)
                mv.append(b)
        fr_w = mw
        fr_v = mv
        if len(fr_w) > fmax:
            return None
    return fr_v[-1]


def topk_reduce(items, W):
    """Exact reduction for tiny W: of the items sharing a weight w, at most
    W//w can fit, so only the W//w most valuable of them can ever be used.
    items is sorted in place by (weight, value)."""
    items.sort()
    out = []
    n = len(items)
    i = 0
    while i < n:
        w = items[i][0]
        j = i + 1
        while j < n and items[j][0] == w:
            j += 1
        k = W // w
        if k >= j - i:
            out.extend(items[i:j])
        else:
            out.extend(items[j - k:j])
        i = j
    return out


def solve_case(items, W, totw, totv):
    n = len(items)
    if n == 0:
        return 0
    if totw <= W:
        return totv
    # Many items, tiny capacity: shrink the item set first, then re-dispatch.
    if n >= 1000 and n > 8 * W and n * W >= 100000 and W <= 200000:
        items = topk_reduce(items, W)
        n = len(items)
        totw = 0
        totv = 0
        for w, v in items:
            totw += w
            totv += v
        if n == 0:
            return 0
        if totw <= W:
            return totv
    if n <= 30:
        return mitm(items, W)
    # Effective DP costs in cells (value DP is ~1.5x slower per cell).
    c_cap = n * W
    c_val = n * totv * 3 // 2
    if c_cap <= 20000 or c_val <= 20000:
        return dp_cap(items, W) if c_cap <= c_val else dp_val(items, W)
    ans = frontier(items, W)
    if ans is not None:
        return ans
    # Frontier blew up: fall back to the cheaper plain DP when it fits the
    # bounds (it always does for a case meeting bound 1 or 2); otherwise
    # resume the frontier without the valve — it always terminates.
    if c_cap <= 4000000 and c_cap <= c_val:
        return dp_cap(items, W)
    if c_val <= 4000000:
        return dp_val(items, W)
    return frontier(items, W, fmax=1 << 30)


def main(argv):
    if len(argv) >= 3:
        inpath, outpath = argv[1], argv[2]
    else:
        names = os.listdir('/input')
        name = None
        for nm in names:
            if nm.endswith('.in'):
                name = nm
                break
        if name is None:
            name = names[0]
        inpath = '/input/' + name
        outpath = '/output/' + name[:-3] + '.out'
        os.makedirs('/output', exist_ok=True)
    with open(inpath, 'rb') as f:
        data = f.read()
    nums = list(map(int, data.split()))
    it = iter(nums)
    t = next(it)
    pairs = zip(it, it)
    out = []
    ap = out.append
    for _ in range(t):
        n_in, W = next(pairs)
        items = []
        totw = 0
        totv = 0
        iap = items.append
        for w, v in islice(pairs, n_in):
            if w <= W and v:
                iap((w, v))
                totw += w
                totv += v
        ap(solve_case(items, W, totw, totv))
    with open(outpath, 'wb') as f:
        f.write('\n'.join(map(str, out)).encode())
        f.write(b'\n')


main(sys.argv)
