# SPDX-License-Identifier: Apache-2.0
import itertools
import json
import random
from fractions import Fraction as F
from pathlib import Path

import pytest

from research_audit_kit.cli import main
from research_audit_kit.stress import minimum_drop, stress, tie_distance

EXAMPLE = Path(__file__).parents[1] / "examples/stress/embedding.csv"
TOY = "model,x/a,x/b,y/c\nA,2,8,5\nB,4,4,5\n"


def test_exhaustive_deletion_oracle():
    rng = random.Random(7231)
    for _ in range(240):
        groups = [[], [], []]
        gaps = [rng.randrange(-15, 16) for j in range(rng.randint(3, 9))]
        weights = [rng.randint(1, 5) for _ in groups]
        for i in range(len(gaps)):
            groups[i if i < 3 else rng.randrange(3)].append(i)

        def valid(removed, gaps=gaps, groups=groups, weights=weights):
            kept = [[gaps[t] for t in g if t not in removed] for g in groups]
            return all(kept) and sum(F(sum(v) * w, len(v)) for v, w in zip(kept, weights)) < 0

        expected = next(
            (
                k
                for k in range(len(gaps))
                if any(valid(x) for x in itertools.combinations(range(len(gaps)), k))
            ),
            None,
        )
        result = minimum_drop(gaps, groups, weights)
        assert (None if result is None else len(result)) == expected
        assert result is None or valid(result)


def test_weight_bound_matches_independent_grid():
    for gaps in [(F(5), F(3), F(-2)), (F(4), F(-1), F(-1)), (F(1), F(1), F(-1))]:
        d, m = tie_distance(gaps, [1] * 3)
        assert sum(m) == 1 and min(m) >= 0 and sum(x * y for x, y in zip(m, gaps)) == 0
        assert d == sum(abs(v - F(1, 3)) for v in m) / 2
        grid = [F(i, 60) for i in range(61)]
        for x, y in itertools.product(grid, repeat=2):
            if x + y <= 1 and gaps[0] * x + gaps[1] * y + gaps[2] * (1 - x - y) <= 0:
                assert sum(abs(v - F(1, 3)) for v in (x, y, 1 - x - y)) / 2 >= d


def test_embedding_reversal_and_reweight():
    text = EXAMPLE.read_text()
    r = stress(text)
    assert r["winners"] == ["Gemini 3.1 Pro"] and sum(x["displaced"] for x in r["loo"]) == 3
    assert stress(text, omit=r["minimum"]["tasks"], draws=0)["winners"] == ["Octen-8B"]
    alt = stress(text, mode="task", draws=0)
    positions = {x["model"]: x["rank"] for x in alt["ranking"]}
    assert sum(x["rank"] != positions[x["model"]] for x in r["ranking"]) == 17
    assert r["tie_threshold"]["exact"] == "121427/4561125"


def test_direction_ties_and_pareto():
    r = stress(TOY, draws=50, costs={"A": 1, "B": 2})
    assert r["ranking"][1]["pareto"] is False
    assert r["minimum"]["tasks"] == ["x/b"]
    assert stress(TOY, draws=0, lower=True)["winners"] == ["B"]
    r = stress("model,a,b\nA,0,1\nB,1,0\n", draws=30)
    assert len(r["winners"]) == 2 and not r["minimum"]
    assert stress(TOY, draws=50, costs={"A": 1, "B": 2}) == stress(
        TOY, draws=50, costs={"A": 1, "B": 2}
    )
    with pytest.raises(ValueError):
        stress(TOY, omit=["y/c"])


@pytest.mark.parametrize(
    "bad",
    [
        "model,x,x\na,1,2\nb,2,3",
        "model,x,y\na,1,\nb,2,3",
        "model,x,y\na,1,2\na,2,3",
        "model,x,y\na,1,2\nb,NaN,3",
    ],
)
def test_invalid_matrix(bad):
    with pytest.raises(ValueError):
        stress(bad)


def test_cli(capsys):
    assert main(["stress", str(EXAMPLE), "--mode", "task"]) == 0
    assert json.loads(capsys.readouterr().out)["mode"] == "task"
