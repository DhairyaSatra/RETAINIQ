import numpy as np

from ml.uplift import qini


def test_qini_rewards_finding_the_persuadable():
    rng = np.random.default_rng(0)
    n = 4000
    persuadable = rng.integers(0, 2, n)
    t = rng.integers(0, 2, n)
    y = (rng.random(n) < 0.1 + 0.3 * persuadable * t).astype(int)
    good = qini(persuadable.astype(float), y, t)
    assert good > 0.02
    assert qini(-persuadable.astype(float), y, t) < -0.02
    assert abs(qini(rng.random(n), y, t)) < good / 2
