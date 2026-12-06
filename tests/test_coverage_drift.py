from decimal import Decimal as D
import pytest
from costlab.coverage_drift import project, equilibrium, minimum_cleanup


def test_no_cleanup():
    assert project('.08','.04',0,1)[-1] == D('.1168')


def test_half_cleanup():
    assert project('.08','.04','.5',1)[-1] == D('.0584')


def test_no_change():
    assert project('.2',0,0,4) == [D('.2')]*5
    assert equilibrium(0,0) is None


def test_stationary_target():
    c = minimum_cleanup('.04','.95')
    assert abs(equilibrium('.04',c)-D('.05')) < D('1e-25')
    assert c > D('.43')


def test_improves_from_90():
    assert project('.1','.04','.5',1)[-1] == D('.068')


def test_full_cleanup():
    assert equilibrium(1,1) == 0
    assert project(1,1,1,1)[-1] == 0


@pytest.mark.parametrize('bad', ['NaN','Infinity','-.01','1.01'])
def test_invalid_fraction(bad):
    with pytest.raises(ValueError):
        project(bad,'.04','.5',1)


@pytest.mark.parametrize('bad', [-1,1.5,True])
def test_invalid_months(bad):
    with pytest.raises(ValueError):
        project('.1','.04','.5',bad)
