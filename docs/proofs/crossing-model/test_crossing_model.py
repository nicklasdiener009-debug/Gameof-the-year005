import pytest
from crossing_model import FAULTS, explore


def test_no_item_is_copied_or_lost():
    count, problem = explore(crashes=1)
    assert problem is None and count > 10000


@pytest.mark.parametrize("fault", FAULTS)
def test_every_broken_rule_is_caught(fault):
    assert explore(fault, crashes=1)[1] is not None
