import pytest
from costlab.prediction_audit import audit_estimates


def row(kind, pred=10, actual=20, rep=0, model='m', out=5):
    return dict(model=model, kind=kind, p=0, rep=rep, pred=pred, actual=actual, pred_call_out=out)


def test_uniform_scale():
    r = audit_estimates([row('a'), row('b')])
    assert r['in_sample_scale'] == 2
    assert r['raw']['under'] == 2
    assert r['held_out']['under'] == 0
    assert r['held_out']['wape'] == 0
    assert r['prediction_to_task_output_ratio'] == .25


def test_family_excluded():
    r = audit_estimates([row('a', actual=100), row('a', actual=100, rep=1), row('b', actual=10)])
    assert r['folds']['a']['training_scale'] == 1
    assert r['folds']['b']['training_scale'] == 10
    assert r['held_out']['wape'] == pytest.approx(270/210)


def test_mixed_model():
    with pytest.raises(ValueError): audit_estimates([row('a'), row('b', model='n')])


def test_duplicate():
    with pytest.raises(ValueError): audit_estimates([row('a'), row('a'), row('b')])


def test_one_family():
    with pytest.raises(ValueError): audit_estimates([row('a'), row('a', rep=1)])


@pytest.mark.parametrize('bad', [0, -1, float('nan'), float('inf'), True])
def test_invalid_prediction(bad):
    with pytest.raises(ValueError): audit_estimates([row('a', pred=bad), row('b')])


def test_invalid_actual():
    with pytest.raises(ValueError): audit_estimates([row('a', actual=0), row('b')])


def test_invalid_prediction_usage():
    with pytest.raises(ValueError): audit_estimates([row('a', out=-1), row('b')])
