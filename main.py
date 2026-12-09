"""Exact 0/1 knapsack solver for make.fun's "0/1 Knapsack Blitz" bounty.

Reads one batch of cases from /input/<id>.in (the only file in /input) and
writes one answer line per case to /output/<id>.out.

Input format: first line T (number of cases); per case a line with N and W,
then N lines of "weight value".  Every answer is the exact optimal total
value of a subset of items whose total weight is at most W.

Method choice per case (all exact, deterministic, no clock anywhere):
  * items heavier than W can never be taken; zero-value items add nothing
  * if every usable item fits, the answer is their total value
  * otherwise the cheapest of: DP over capacities, DP over values, or
    meet-in-the-middle (n <= 34); a Pareto-frontier solver is the fallback
    for any case that meets none of the kit's four bounds (the kit
    guarantees every graded case meets at least one).

For local testing only, KNAPSACK_INPUT_DIR / KNAPSACK_OUTPUT_DIR override
the /input and /output directories; with neither set and no /input present,
stdin is read and stdout written.  Python 3.13, standard library only.
"""

import os
import sys
from bisect import bisect_right

_INF = 1 << 62


def _dp_weight(items, W):
    """Max value with capacity W; dp[c] = best value using capacity <= c.

    One list comprehension per item, no function call per cell: the walrus
    form below is ~3.5x faster than map(max, ...) on this machine.
    dp[c] = max(dp[c], dp[c - w] + v).
    """
    dp = [0] * (W + 1)
    for w, v in items:
        dp[w:] = [a if a >= (t := b + v) else t for a, b in zip(dp[w:], dp)]
    return dp[W]


def _dp_value(items, total_value, W):
    """Min weight to reach each value; answer is the largest value whose
    min weight fits in W.  dp[v] = smallest weight achieving exactly v.
    """
    dp = [_INF] * (total_value + 1)
    dp[0] = 0
    for w, v in items:
        dp[v:] = [a if a <= (t := b + w) else t for a, b in zip(dp[v:], dp)]
    for val in range(total_value, -1, -1):
        if dp[val] <= W:
            return val
    return 0


def _subset_sums(items):
    """All (weight, value) subset sums of items, built by doubling."""
    sums = [(0, 0)]
    for w, v in items:
        sums += [(sw + w, sv + v) for sw, sv in sums]
    return sums


def _mitm(items, W):
    """Meet in the middle: Pareto-prune one half, binary-search the other."""
    half = len(items) // 2
    left = [p for p in _subset_sums(items[:half]) if p[0] <= W]
    left.sort()
    lw = []
    lv = []
    best = -1
    for w, v in left:
        if v > best:
            best = v
            lw.append(w)
            lv.append(v)
    ans = 0
    for w, v in _subset_sums(items[half:]):
        if w > W:
            continue
        i = bisect_right(lw, W - w) - 1
        if i >= 0:
            tot = v + lv[i]
            if tot > ans:
                ans = tot
    return ans


def _pareto(items, W):
    """Exact fallback: keep the Pareto frontier of (weight, value) pairs."""
    frontier = [(0, 0)]
    for w, v in items:
        cand = [(fw + w, fv + v) for fw, fv in frontier if fw + w <= W]
        if not cand:
            continue
        merged = sorted(frontier + cand)
        kept = []
        best = -1
        for mw, mv in merged:
            if mv > best:
                best = mv
                kept.append((mw, mv))
        frontier = kept
    return frontier[-1][1]


def _solve_case(items, W):
    """items: usable positive-value (weight, value) pairs, weight <= W."""
    if not items:
        return 0
    total_w = 0
    total_v = 0
    for w, v in items:
        total_w += w
        total_v += v
    if total_w <= W:
        return total_v
    n = len(items)
    wcost = n * W if W <= 2_000_000 else _INF
    vcost = n * total_v if total_v <= 2_000_000 else _INF
    mcost = (1 << (n // 2)) * 6 if n <= 34 else _INF
    best = wcost
    if vcost < best:
        best = vcost
    if mcost < best:
        best = mcost
    if best == _INF:
        return _pareto(items, W)
    if best == wcost:
        return _dp_weight(items, W)
    if best == vcost:
        return _dp_value(items, total_v, W)
    return _mitm(items, W)


def _read_batch():
    """Return (input_bytes, output_path or None for stdout)."""
    in_dir = os.environ.get("KNAPSACK_INPUT_DIR", "/input")
    out_dir = os.environ.get("KNAPSACK_OUTPUT_DIR", "/output")
    if os.path.isdir(in_dir):
        names = sorted(n for n in os.listdir(in_dir) if n.endswith(".in"))
        if not names:
            raise SystemExit("no .in file in %s" % in_dir)
        stem = names[0][:-3]
        with open(os.path.join(in_dir, names[0]), "rb") as f:
            data = f.read()
        return data, os.path.join(out_dir, stem + ".out")
    return sys.stdin.buffer.read(), None


def main():
    data, out_path = _read_batch()
    nums = list(map(int, data.split()))
    out = []
    idx = 0
    if not nums:
        text = ""
    else:
        t = nums[0]
        idx = 1
        for _ in range(t):
            n = nums[idx]
            W = nums[idx + 1]
            idx += 2
            items = []
            for _ in range(n):
                w = nums[idx]
                v = nums[idx + 1]
                idx += 2
                if w <= W and v > 0:
                    items.append((w, v))
            out.append(str(_solve_case(items, W)))
        text = "\n".join(out) + "\n"
    if out_path is None:
        sys.stdout.write(text)
    else:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(text)


if __name__ == "__main__":
    main()
