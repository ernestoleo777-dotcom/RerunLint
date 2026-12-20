# SPDX-License-Identifier: Apache-2.0
"""Joint rounding audit for equally weighted scores in [0, 1]. See docs/precision.md."""
import argparse
import json
import math
import re
from fractions import Fraction as F


def _variance(x):
    n = len(x)
    return (sum(v * v for v in x) - F(sum(x) ** 2, n)) / (n - 1)


def _extremes(boxes, low, high):
    """Exact variance extrema over closed ordered boxes with low <= sum <= high."""
    n = len(boxes)
    # At fixed sum the minimum is a common level clipped to each interval.
    # On each linear piece the derivative has the sign of level - mean.
    def clip(t):
        return [min(b, max(a, t)) for a, b in boxes]

    minimum = None
    knots = sorted({v for pair in boxes for v in pair})
    for left, right in zip(knots, knots[1:]):
        x = clip(left)
        total = sum(x)
        active = sum(a <= left < b for a, b in boxes)
        if total > high or total + active * (right - left) < low:
            continue
        if active:
            fixed = total - active * left
            lo = max(left, F(low - fixed, active))
            hi = min(right, F(high - fixed, active))
            level = min(hi, max(lo, F(fixed, n - active))) if active < n else lo
            x = clip(level)
        score = _variance(x)
        if minimum is None or score < minimum[0]:
            minimum = score, x

    # At fixed sum, fill the largest coordinates first. The resulting suffix
    # sums dominate every feasible sorted vector. Variance is convex on each
    # segment, so only the knots and sum cutoffs need to be evaluated.
    x = [a for a, _ in boxes]
    total = sum(x)
    maximum = None
    for i in reversed(range(n)):
        a, b = boxes[i]
        end = total + b - a
        if total <= high and end >= low:
            for target in {max(total, low), min(end, high)}:
                x[i] = a + target - total
                score = _variance(x)
                if maximum is None or score > maximum[0]:
                    maximum = score, x.copy()
        x[i] = b
        total = end
    return minimum, maximum


def _blend(a, b, t):
    return [x + (y - x) * t for x, y in zip(a, b)]


def _witness(boxes, sums, variances, small, large):
    """Return only a rechecked decimal example, never an inferred original run."""
    lower, upper = zip(*boxes)
    mid = _blend(lower, upper, (sum(sums) / 2 - sum(lower)) / (sum(upper) - sum(lower)))
    for shrink in (F(1, 100), F(1, 10**8)):
        x = _blend(small, mid, shrink)
        y = _blend(large, mid, shrink)
        for step in range(52):
            point = _blend(x, y, F(1, 2))
            # Recheck the *exported* numbers including every half-open endpoint.
            candidate = [F(round(v * 10**12), 10**12) for v in point]
            if (all(a <= v < b or v == b == 1 for v, (a, b) in zip(candidate, boxes))
                    and sums[0] <= sum(candidate) <= sums[1]
                    and variances[0] <= _variance(candidate) < variances[1]):
                return candidate
            if _variance(point) < variances[0]:
                x = point
            else:
                y = point
    return None


def _decimal(v):
    units = int(v * 10**12)
    return f"{units // 10**12}.{units % 10**12:012d}"


def audit(scores, mean, sd, digits=3):
    """Assume a common decimal precision and round-half-up throughout."""
    if type(digits) is not int or not 1 <= digits <= 6 or not 2 <= len(scores) <= 64:
        raise ValueError("Use 2–64 scores and 1–6 decimal places.")
    scale = 10**digits
    half = F(1, 2 * scale)

    def parse(text):
        if (not isinstance(text, str) or not re.fullmatch(r"(?:[01](?:\.[0-9]{1,6})?|\.[0-9]{1,6})", text)
                or F(text) > 1 or (F(text) * scale).denominator != 1):
            raise ValueError("Use scores, mean and SD from 0 to 1 at the selected precision.")
        return F(text)

    raw = list(map(parse, scores))
    mu, sigma = parse(mean), parse(sd)
    order = sorted(range(len(raw)), key=raw.__getitem__)
    boxes = [(max(F(0), raw[i] - half), min(F(1), raw[i] + half)) for i in order]
    n = len(raw)
    low = max(sum(a for a, _ in boxes), n * (mu - half))
    high = min(sum(b for _, b in boxes), n * (mu + half))
    result = dict(scores=list(scores), mean=mean, sd=sd, digits=digits,
                  model="unit-interval/sample-sd/half-up", status="EXCLUDED")
    if low >= high:
        return dict(result, reason="mean")
    bounds = (max(F(0), sigma - half) ** 2, (sigma + half) ** 2)
    (vmin, small), (vmax, large) = _extremes(boxes, low, high)
    result.update(variance_bounds=[str(vmin), str(vmax)],
                  sd_bounds=[math.sqrt(vmin), math.sqrt(vmax)])
    if vmax < bounds[0] or vmin >= bounds[1]:
        return dict(result, reason="sd")

    def valid(x):
        return (abs(sum(x) / n - mu) <= half and sum(x) / n < mu + half
                and bounds[0] <= _variance(x) < bounds[1])

    if valid(raw):
        return dict(result, status="DIRECT", witness=list(scores))
    point = _witness(boxes, (low, high), bounds, small, large)
    if point is None or not valid(point):
        return dict(result, status="INCONCLUSIVE")
    restored = [""] * n
    for idx, value in zip(order, point):
        restored[idx] = _decimal(value)
    return dict(result, status="COMPATIBLE", witness=restored)


def configure(parser):
    parser.add_argument("scores", nargs="+", help="rounded scores in [0,1], one per run")
    parser.add_argument("--mean", required=True, help="printed mean")
    parser.add_argument("--sd", required=True, help="printed sample standard deviation")
    parser.add_argument("--digits", type=int, default=3, help="shared decimal places (default 3)")


def check(args):
    result = audit(args.scores, args.mean, args.sd, args.digits)
    print(json.dumps(result))
    return {"EXCLUDED": 1, "INCONCLUSIVE": 2}.get(result["status"], 0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    configure(parser)
    try:
        raise SystemExit(check(parser.parse_args()))
    except ValueError as exc:
        parser.error(str(exc))
