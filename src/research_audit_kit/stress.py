# SPDX-License-Identifier: Apache-2.0
"""Deterministic paired task stress tests shared by the CLI and the browser."""

import csv
import hashlib
import io
import math
import random
import re
from fractions import Fraction as F

SCALE = 10**9


def number(value):
    if not re.fullmatch(r"[+-]?(?:\d{1,9}(?:\.\d{1,9})?|\.\d{1,9})", value):
        raise ValueError("Expected complete decimal scores with at most nine decimal places")
    return int(F(value) * SCALE)


def matrix(text):
    if len(text.encode()) > 1_000_000:
        raise ValueError("CSV exceeds 1 MB")
    rows = csv.reader(io.StringIO(text.lstrip("\ufeff")), strict=True)
    header = [x.strip() for x in next(rows, [])]
    if not 3 <= len(header) <= 97 or header[0].lower() != "model":
        raise ValueError("Expected model and 2–96 task columns")
    tasks = header[1:]
    data = {}
    for r in rows:
        if not r:
            continue
        if len(r) != len(header) or len(data) >= 64:
            raise ValueError("Expected a rectangular matrix of 2–64 models")
        name = r[0].strip()
        if name in data:
            raise ValueError("Duplicate model")
        data[name] = [number(x.strip()) for x in r[1:]]
    if len(data) < 2 or len(set(tasks)) != len(tasks):
        raise ValueError("Expected distinct tasks and at least two models")
    if any(not x or len(x) > 120 or not x.isprintable() for x in [*data, *tasks]):
        raise ValueError("Invalid model or task name")
    return list(data), tasks, list(data.values())


def groups_for(tasks, mode):
    if mode not in ("macro", "task"):
        raise ValueError("Expected macro or task weighting")
    groups = {}
    for i, task in enumerate(tasks):
        group = task.split("/", 1)[0] if mode == "macro" and "/" in task else "All"
        if not group or not task.split("/")[-1]:
            raise ValueError("Invalid category/task")
        groups.setdefault(group, []).append(i)
    return groups


def minimum_drop(gaps, blocks, weights):
    """Minimize the incumbent gap at each deletion budget, keeping every group."""
    dp = {0: (F(0), ())}
    for ids, weight in zip(blocks, weights):
        order = sorted(ids, key=gaps.__getitem__, reverse=True)
        left = sum(gaps[t] for t in ids)
        new = {}
        for k, task in enumerate(order):
            contribution = F(left * weight, len(ids) - k)
            for prev, (gap, removed) in dp.items():
                total = prev + k
                candidate = gap + contribution
                if total not in new or candidate < new[total][0]:
                    new[total] = candidate, removed + tuple(order[:k])
            left -= gaps[task]
        dp = new
    return next((dp[k][1] for k in sorted(dp) if dp[k][0] < 0), None)


def tie_distance(gaps, weights):
    """Minimum total variation to equality on a simplex. A strict win needs more."""
    if min(gaps) >= 0:
        return None
    mass = [F(w, sum(weights)) for w in weights]
    gap = sum(g * m for g, m in zip(gaps, mass))
    sink = gaps.index(min(gaps))
    distance = F(0)
    for i in sorted(range(len(gaps)), key=gaps.__getitem__, reverse=True):
        if gap <= 0:
            break
        gain = gaps[i] - gaps[sink]
        delta = min(mass[i], gap / gain)
        mass[i] -= delta
        mass[sink] += delta
        distance += delta
        gap -= gain * delta
    return distance, mass


def ranks(values):
    positions = {v: i for i, v in reversed(list(enumerate(sorted(values, reverse=True), 1)))}
    return [positions[v] for v in values]


def stress(
    text, mode="macro", weights=None, omit=(), lower=False, draws=400, seed=1729, costs=None
):
    names, tasks, raw = matrix(text)
    if not 0 <= draws <= 2000 or type(draws) is not int:
        raise ValueError("Use 0–2000 resamples")
    if not set(omit) <= set(tasks) or len(set(omit)) != len(omit):
        raise ValueError("Invalid task removal")
    groups = groups_for(tasks, mode)
    weights = weights or {}
    w = [weights.get(key, 1) for key in groups]
    if set(weights) - groups.keys() or any(type(x) is not int or not 1 <= x <= 1000 for x in w):
        raise ValueError("Use integer group weights from 1 to 1000")
    blocks = [[i for i in ids if tasks[i] not in omit] for ids in groups.values()]
    if not all(blocks):
        raise ValueError("Keep at least one task per active group")
    sign = -1 if lower else 1
    values = [[sign * x for x in row] for row in raw]
    n = len(names)

    def evaluate(parts):
        den = math.lcm(*map(len, parts))
        coeff = [den * weight // len(ids) for ids, weight in zip(parts, w)]
        scores = [
            sum(a * sum(row[i] for i in ids) for a, ids in zip(coeff, parts)) for row in values
        ]
        return scores, den * sum(w) * SCALE

    def describe(scores, den):
        rs = ranks(scores)
        return [
            {"model": names[i], "score": sign * scores[i] / den, "rank": rs[i]}
            for i in sorted(range(n), key=lambda i: rs[i])
        ]

    scores, den = evaluate(blocks)
    board = describe(scores, den)
    best = max(scores)
    winners = [i for i in range(n) if scores[i] == best]
    leader = winners[0]
    active = [t for ids in blocks for t in ids]
    loo = []
    for group, ids in enumerate(blocks):
        if len(ids) < 2:
            continue
        for t in ids:
            parts = blocks.copy()
            parts[group] = [j for j in ids if j != t]
            result, base = evaluate(parts)
            top = max(result)
            loo.append(
                {
                    "task": tasks[t],
                    "winners": [names[i] for i in range(n) if result[i] == top],
                    "displaced": all(result[i] < top for i in winners),
                    "margin": (top - max(result[i] for i in winners)) / base,
                }
            )

    minimum = threshold = None
    if len(winners) == 1:
        for i in range(n):
            if i == leader:
                continue
            gaps = [a - b for a, b in zip(values[leader], values[i])]
            if min(gaps[j] for j in active) >= 0:
                continue
            if minimum is None or minimum["count"] > 1:
                drop = minimum_drop(gaps, blocks, w)
                if drop and (minimum is None or len(drop) < minimum["count"]):
                    result, base = evaluate([[t for t in ids if t not in drop] for ids in blocks])
                    assert result[i] > result[leader]
                    minimum = {
                        "count": len(drop),
                        "tasks": [tasks[t] for t in drop],
                        "challenger": names[i],
                        "ranking": describe(result, base),
                    }
            means = [F(sum(gaps[j] for j in ids), len(ids)) for ids in blocks]
            tie = tie_distance(means, w)
            if tie and (not threshold or tie[0] < F(threshold["exact"])):
                threshold = {
                    "challenger": names[i],
                    "exact": str(tie[0]),
                    "distance": float(tie[0]),
                    "boundary": dict(zip(groups, map(str, tie[1]))),
                }

    rng = random.Random(seed)
    samples = [[] for _ in names]
    for _ in range(draws):
        sampled = [[rng.choice(ids) for _ in ids] for ids in blocks]
        for i, rank in enumerate(ranks(evaluate(sampled)[0])):
            samples[i].append(rank)
    for entry in board:
        rs = sorted(samples[names.index(entry["model"])])
        if rs:
            entry.update(
                rank_range=[rs[(draws - 1) // 40], rs[draws - 1 - (draws - 1) // 40]],
                top_share=rs.count(1) / draws,
            )
    if costs is not None:
        if set(costs) != set(names) or any(number(str(c)) < 0 for c in costs.values()):
            raise ValueError("Provide one nonnegative cost per model")
        cost = [number(str(costs[m])) for m in names]
    for entry in board:
        i = names.index(entry["model"])
        if costs is None:
            dominated = any(
                all(other[t] >= values[i][t] for t in active)
                and any(other[t] > values[i][t] for t in active)
                for other in values
            )
        else:
            entry["cost"] = str(costs[names[i]])
            dominated = any(
                cost[j] <= cost[i]
                and scores[j] >= scores[i]
                and (cost[j] < cost[i] or scores[j] > scores[i])
                for j in range(n)
            )
        entry["pareto"] = not dominated
    return {
        "sha256": hashlib.sha256(text.encode()).hexdigest(),
        "mode": mode,
        "lower": lower,
        "weights": dict(zip(groups, w)),
        "omitted": list(omit),
        "tasks": [tasks[t] for t in active],
        "seed": seed,
        "draws": draws,
        "ranking": board,
        "winners": [names[i] for i in winners],
        "loo": loo,
        "minimum": minimum,
        "tie_threshold": threshold,
        "pareto_basis": "score_cost" if costs is not None else "tasks",
    }


def configure(parser):
    parser.add_argument("csv")
    parser.add_argument("--mode", choices=["macro", "task"], default="macro")
    parser.add_argument("--omit", action="append", default=[])
    parser.add_argument("--lower", action="store_true")
    parser.add_argument("--draws", type=int, default=400)


def check(args):
    import json
    import sys

    try:
        with open(args.csv, encoding="utf-8-sig", newline="") as stream:
            data = stream.read(2000001)
        if len(data) > 2000000:
            raise ValueError("CSV too large")
        print(
            json.dumps(
                stress(data, mode=args.mode, omit=args.omit, lower=args.lower, draws=args.draws),
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    except (OSError, ValueError, csv.Error) as exc:
        print(str(exc), file=sys.stderr)
        return 2
