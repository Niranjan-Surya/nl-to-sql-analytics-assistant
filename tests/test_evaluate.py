import pandas as pd

from evaluate import matches


def test_ignores_names_and_order():
    a = pd.DataFrame({"s": ["SP", "RJ"], "n": [2, 1]})
    b = pd.DataFrame({"count": [1, 2], "state": ["RJ", "SP"]})
    assert matches(a, b)


def test_detects_wrong_value():
    assert not matches(pd.DataFrame({"n": [2997]}), pd.DataFrame({"n": [0]}))
