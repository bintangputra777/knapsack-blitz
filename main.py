import os
from bisect import bisect_right

# Exact 0/1 knapsack, fastest-CPU edition.
# Every case meets one of four bounds (capacity DP / value DP / n<=30 / all fit),
# so per case we pick the cheapest exact engine by a cost model:
#   - all-fit shortcut, capacity DP, value DP, meet-in-the-middle,
#   - Pareto frontier with bail-out conversion into a DP once it saturates.
# Identical (weight, value) pairs are binary-split first, which shrinks the
# item count on duplicate-heavy cases. DP loops only scan the weight/value
# range reachable so far, and items are sorted so that range grows slowly.


def cap_dp(items, W):
    # items sorted by weight ascending; dp[w] = best value at exact weight w
    # (0 also marks "unreached", which only ever seeds dominated claims, so
    # the final max is exact).
    dp = [0] * (W + 1)
    cur = 0
    for wi, vi in items:
        hi = cur
        lim = W - wi
        if hi > lim:
            hi = lim
        d = dp
        for w in range(hi, -1, -1):
            nv = d[w] + vi
            t = w + wi
            if nv > d[t]:
                d[t] = nv
        cur += wi
        if cur > W:
            cur = W
    return max(dp)


def val_dp(items, W, V):
    # items sorted by value ascending; dp[v] = least weight achieving value v.
    INF = W + 1
    dp = [INF] * (V + 1)
    dp[0] = 0
    cur = 0
    for wi, vi in items:
        hi = cur
        lim = V - vi
        if hi > lim:
            hi = lim
        d = dp
        for v in range(hi, -1, -1):
            nw = d[v] + wi
            t = v + vi
            if nw < d[t]:
                d[t] = nw
        cur += vi
    for v in range(V, -1, -1):
        if dp[v] <= W:
            return v
    return 0


def cap_dp_grouped(groups, W):
    # groups: (w0, prefV) with prefV[k] = sum of the k largest values at weight
    # w0 (concave). dp_new[t] = max_j dp[j] + prefV[t-j] per residue class;
    # concavity makes the argmax monotone, so divide-and-conquer optimization
    # evaluates each residue in O(W log W) instead of O(n * W).
    dp = [0] * (W + 1)
    for w0, pref in groups:
        m = len(pref) - 1
        ndp = dp[:]
        for r in range(w0):
            tmax = (W - r) // w0
            if tmax < 1:
                continue
            stack = [(0, tmax, 0, tmax)]
            while stack:
                lo, hi, jlo, jhi = stack.pop()
                if lo > hi:
                    continue
                mid = (lo + hi) // 2
                jstart = jlo if jlo > mid - m else mid - m
                jend = jhi if jhi < mid else mid
                bv = -1
                bestj = jstart
                for j in range(jstart, jend + 1):
                    val = dp[r + j * w0] + pref[mid - j]
                    if val > bv:
                        bv = val
                        bestj = j
                base = r + mid * w0
                if bv > ndp[base]:
                    ndp[base] = bv
                stack.append((lo, mid - 1, jlo, bestj))
                stack.append((mid + 1, hi, bestj, jhi))
        dp = ndp
    return max(dp)


def val_dp_grouped(groups, W, V):
    # groups: (v0, prefW) with prefW[k] = sum of the k smallest weights at
    # value v0 (convex). Same monotone-argmin structure as cap_dp_grouped.
    INF = W + 1
    dp = [INF] * (V + 1)
    dp[0] = 0
    for v0, pref in groups:
        m = len(pref) - 1
        ndp = dp[:]
        for r in range(v0):
            tmax = (V - r) // v0
            if tmax < 1:
                continue
            stack = [(0, tmax, 0, tmax)]
            while stack:
                lo, hi, jlo, jhi = stack.pop()
                if lo > hi:
                    continue
                mid = (lo + hi) // 2
                jstart = jlo if jlo > mid - m else mid - m
                jend = jhi if jhi < mid else mid
                bv = None
                bestj = jstart
                for j in range(jstart, jend + 1):
                    val = dp[r + j * v0] + pref[mid - j]
                    if bv is None or val < bv:
                        bv = val
                        bestj = j
                base = r + mid * v0
                if bv < ndp[base]:
                    ndp[base] = bv
                stack.append((lo, mid - 1, jlo, bestj))
                stack.append((mid + 1, hi, bestj, jhi))
        dp = ndp
    for v in range(V, -1, -1):
        if dp[v] <= W:
            return v
    return 0


def mitm(items, W):
    n = len(items)
    h = n // 2
    A = items[:h]
    B = items[h:]
    # enumerate B subsets, prune to nondominated (weight, value) pairs
    bw = [0]
    bv = [0]
    for wi, vi in B:
        bw += [x + wi for x in bw]
        bv += [y + vi for y in bv]
    pairs = sorted(zip(bw, bv))
    pw = []
    pv = []
    best = -1
    for w, v in pairs:
        if w > W:
            break
        if v > best:
            if pw and pw[-1] == w:
                pv[-1] = v
            else:
                pw.append(w)
                pv.append(v)
            best = v
    # enumerate A subsets, combine by binary search
    aw = [0]
    av = [0]
    for wi, vi in A:
        aw += [x + wi for x in aw]
        av += [y + vi for y in av]
    ans = 0
    br = bisect_right
    for w, v in zip(aw, av):
        if w <= W:
            i = br(pw, W - w) - 1
            cand = v + pv[i]
            if cand > ans:
                ans = cand
    return ans


def frontier(items, W, V):
    # Pareto frontier of nondominated (weight, value) pairs. If it saturates
    # near the cheaper DP's width, convert it into that DP and finish there.
    fw = [0]
    fv = [0]
    cap_cheap = W <= V
    width = W if cap_cheap else V
    bail = int(width * 0.8)
    if bail < 4096:
        bail = 4096
    n = len(items)
    br = bisect_right
    for idx in range(n):
        wi, vi = items[idx]
        k = br(fw, W - wi)
        pairs = list(zip(fw, fv))
        pairs += [(fw[j] + wi, fv[j] + vi) for j in range(k)]
        pairs.sort()
        nfw = []
        nfv = []
        best = -1
        for w, v in pairs:
            if v > best:
                if nfw and nfw[-1] == w:
                    nfv[-1] = v
                else:
                    nfw.append(w)
                    nfv.append(v)
                best = v
        fw = nfw
        fv = nfv
        if len(fw) > bail and idx + 1 < n:
            rest = items[idx + 1:]
            if cap_cheap:
                dp = [0] * (W + 1)
                for w, v in zip(fw, fv):
                    dp[w] = v
                # prefix-max: dp[w] = best value with weight at most w
                run = 0
                for w in range(W + 1):
                    if dp[w] > run:
                        run = dp[w]
                    else:
                        dp[w] = run
                cur = W
                for wi2, vi2 in rest:
                    hi = cur
                    lim = W - wi2
                    if hi > lim:
                        hi = lim
                    d = dp
                    for w in range(hi, -1, -1):
                        nv = d[w] + vi2
                        t = w + wi2
                        if nv > d[t]:
                            d[t] = nv
                return dp[W]
            else:
                INF = W + 1
                dp = [INF] * (V + 1)
                for w, v in zip(fw, fv):
                    if w < dp[v]:
                        dp[v] = w
                cur = V
                for wi2, vi2 in rest:
                    hi = cur
                    lim = V - vi2
                    if hi > lim:
                        hi = lim
                    d = dp
                    for v in range(hi, -1, -1):
                        nw = d[v] + wi2
                        t = v + vi2
                        if nw < d[t]:
                            d[t] = nw
                for v in range(V, -1, -1):
                    if dp[v] <= W:
                        return v
                return 0
    return fv[-1]


def solve_case(items, W):
    # keep usable items with positive value; track totals for the all-fit bound
    usable = []
    sum_w = 0
    sum_v = 0
    for w, v in items:
        if w <= W and v > 0:
            usable.append((w, v))
            sum_w += w
            sum_v += v
    if not usable:
        return 0
    if sum_w <= W:
        return sum_v
    n = len(usable)
    # Top-K reductions (optimum-preserving swap arguments): at weight w0 at
    # most W//w0 items can ever be taken, and the taken ones are the largest
    # values; at value v0 at most V//v0 items, the smallest weights. These
    # collapse duplicate-heavy cases (e.g. 20,000 items at W=60) before any
    # engine runs.
    if n > 4 * W:
        by_w = {}
        for w, v in usable:
            by_w.setdefault(w, []).append(v)
        reduced = []
        for w, vs in by_w.items():
            vs.sort(reverse=True)
            keep = W // w
            for v in vs[:keep]:
                reduced.append((w, v))
        usable = reduced
        n = len(usable)
        sum_w = sum(w for w, _ in usable)
        sum_v = sum(v for _, v in usable)
        if sum_w <= W:
            return sum_v
    if n > 4 * sum_v:
        by_v = {}
        for w, v in usable:
            by_v.setdefault(v, []).append(w)
        reduced = []
        for v, ws in by_v.items():
            ws.sort()
            keep = sum_v // v
            for w in ws[:keep]:
                reduced.append((w, v))
        usable = reduced
        n = len(usable)
        sum_w = sum(w for w, _ in usable)
        sum_v = sum(v for _, v in usable)
        if sum_w <= W:
            return sum_v
    # binary-split identical pairs
    counts = {}
    for p in usable:
        counts[p] = counts.get(p, 0) + 1
    split = []
    if len(counts) == n:
        split = usable
    else:
        for (w, v), c in counts.items():
            k = 1
            while c:
                if k > c:
                    k = c
                split.append((w * k, v * k))
                c -= k
                k <<= 1
    n2 = len(split)
    V = sum_v
    # grouped engines: distinct weights / values drive their cost; count
    # first, build the group lists only if a grouped engine is picked
    w_count = {}
    v_count = {}
    for w, v in usable:
        w_count[w] = w_count.get(w, 0) + 1
        v_count[v] = v_count.get(v, 0) + 1
    dw = len(w_count)
    dv = len(v_count)
    cap_cost = n2 * W
    engine = 0
    cap_g_cost = dw * W * 8
    if cap_g_cost < cap_cost:
        cap_cost = cap_g_cost
        engine = 4
    best_cost = cap_cost
    val_cost = n2 * V
    if val_cost < best_cost:
        best_cost = val_cost
        engine = 1
    val_g_cost = dv * V * 8
    if val_g_cost < best_cost:
        best_cost = val_g_cost
        engine = 5
    if n <= 36:
        mitm_cost = (1 << ((n + 1) // 2)) * 10
        if mitm_cost < best_cost:
            best_cost = mitm_cost
            engine = 2
    front_cost = n2 * (W if W < V else V) * 0.7
    if front_cost < best_cost and n2 >= 40:
        engine = 3
    if engine == 0:
        split.sort()
        return cap_dp(split, W)
    if engine == 4:
        w_groups = {}
        for w, v in usable:
            w_groups.setdefault(w, []).append(v)
        groups = []
        for w0, vs in w_groups.items():
            vs.sort(reverse=True)
            m = W // w0
            if m > len(vs):
                m = len(vs)
            pref = [0]
            s = 0
            for v in vs[:m]:
                s += v
                pref.append(s)
            groups.append((w0, pref))
        return cap_dp_grouped(groups, W)
    if engine == 1:
        split.sort(key=lambda p: p[1])
        return val_dp(split, W, V)
    if engine == 5:
        v_groups = {}
        for w, v in usable:
            v_groups.setdefault(v, []).append(w)
        groups = []
        for v0, ws in v_groups.items():
            ws.sort()
            m = V // v0
            if m > len(ws):
                m = len(ws)
            pref = [0]
            s = 0
            for w in ws[:m]:
                s += w
                pref.append(s)
            groups.append((v0, pref))
        return val_dp_grouped(groups, W, V)
    if engine == 2:
        return mitm(usable, W)
    return frontier(split, W, V)


def main():
    names = os.listdir("/input")
    with open("/input/" + names[0], "rb") as f:
        data = f.read()
    nums = list(map(int, data.split()))
    pos = 0
    T = nums[0]
    pos = 1
    out = []
    for _ in range(T):
        N = nums[pos]
        W = nums[pos + 1]
        pos += 2
        items = []
        for _ in range(N):
            items.append((nums[pos], nums[pos + 1]))
            pos += 2
        out.append(str(solve_case(items, W)))
    with open("/output/" + names[0][:-3] + ".out", "w") as f:
        f.write("\n".join(out) + "\n")


main()
