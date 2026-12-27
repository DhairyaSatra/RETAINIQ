from agents.evals.run import matches


def test_accepts_equivalent_results():
    assert matches([("a", 0.25), ("b", 0.5)], [("b", 0.5), ("a", 0.25)])  # row order
    assert matches([(0.2654,)], [(26.54,)])  # fraction given as a percentage
    assert matches([("a",)], [("a", 7)])  # extra column


def test_rejects_wrong_results():
    assert not matches([(100,)], [(101,)])
    assert not matches([(0.25,)], [(0,)])
    assert not matches([("a", 1), ("b", 2)], [("a", 2), ("b", 1)])  # values on the wrong rows
    assert not matches([("a",)], [("a",), ("b",)])  # extra row
    assert not matches([(5, 5)], [(5, 6)])  # one value can't be counted twice
