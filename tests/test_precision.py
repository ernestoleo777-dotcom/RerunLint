# SPDX-License-Identifier: Apache-2.0
import json
import random
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from statistics import mean, stdev, variance

import pytest

from research_audit_kit.cli import main
from research_audit_kit.precision import _extremes, audit


def test_replay_and_recheck_exported_decimals(capsys):
    sample = json.loads((Path(__file__).parents[1] / "tools/pullm_case.json").read_text())
    scores = sample["runs"]["values"]
    args = ["precision", "--mean", ".089", "--sd", ".017"]
    assert main(args + scores) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["status"] == "COMPATIBLE"
    assert report["sd_bounds"] == pytest.approx([0.01719172928, 0.01788512728])
    values = list(map(Decimal, report["witness"]))

    def display(number):
        return str(number.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP))

    assert list(map(display, values)) == scores
    assert display(mean(values)) == "0.089" and display(stdev(values)) == "0.017"
    assert main(args + ["0.5", "0.5"]) == 1
    assert main(args + ["1.01", "0"]) == 2


def test_edges_and_order():
    assert audit(["0", "1"], ".500", ".707")["status"] == "DIRECT"
    assert audit([".500", ".500"], ".501", "0")["reason"] == "mean"
    assert audit([".500", ".500"], ".500", ".001")["status"] == "COMPATIBLE"
    assert audit([".500", ".500"], ".500", ".002")["reason"] == "sd"
    a = audit([".5", ".4", ".6"], ".500", ".102")
    b = audit([".6", ".5", ".4"], ".500", ".102")
    assert a == dict(b, scores=a["scores"])
    assert a["status"] == "EXCLUDED"


@pytest.mark.parametrize("scores", [[".1"], [".01"] * 65, ["1e-2", ".5"], ["0.0001", "0"]])
def test_reject_bad_precision(scores):
    with pytest.raises(ValueError):
        audit(scores, ".5", ".707")


def _face_oracle(boxes, low, high):
    """Exhaust the 3**n faces independently, including both sum cuts."""
    candidates = []
    for face in product((0, 1, 2), repeat=len(boxes)):
        fixed = [box[j] for j, box in zip(face, boxes) if j < 2]
        free = [box for j, box in zip(face, boxes) if j == 2]
        if not free:
            if low <= sum(fixed) <= high:
                candidates.append(variance(fixed))
            continue
        # Stationary point on a face has all free coordinates equal.
        levels = [(s - sum(fixed)) / len(free) for s in (low, high)]
        levels.append(mean(fixed) if fixed else max(a for a, _ in free))
        for value in levels:
            x = fixed + [value] * len(free)
            if low <= sum(x) <= high and all(a <= value <= b for a, b in free):
                candidates.append(variance(x))
    return min(candidates), max(candidates)


def test_exact_bounds_against_face_enumeration():
    rng = random.Random(1729)
    for n in range(2, 6):
        for _ in range(30):
            centers = sorted(rng.choices(range(0, 21, 2), k=n))
            boxes = [(F(max(0, v - 1), 20), F(min(20, v + 1), 20)) for v in centers]
            left, right = (sum(row) for row in zip(*boxes))
            low, high = sorted(rng.choices(range(int(left * 40), int(right * 40) + 1), k=2))
            bounds = F(low, 40), F(high, 40)
            extrema = _extremes(boxes, *bounds)
            assert tuple(v for v, _ in extrema) == _face_oracle(boxes, *bounds)
            for value, x in extrema:
                assert all(a <= t <= b for t, (a, b) in zip(x, boxes))
                assert bounds[0] <= sum(x) <= bounds[1]
                assert variance(x) == value
