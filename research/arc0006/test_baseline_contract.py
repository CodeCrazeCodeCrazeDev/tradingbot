"""Run from repository root: python -m pytest -q research/arc0006/test_baseline_contract.py.
No market data, execution, or production configuration changes.
"""
import numpy as np
import pandas as pd
import pytest
from trading_bot.research.london_session.ml.models import BaselineModel

@pytest.mark.parametrize("n,k", [(n,k) for n in (1,2,5,10,100) for k in range(n+1)])
def test_empirical_binary_probability(n,k):
    y=pd.Series([1]*k+[0]*(n-k))
    X=pd.DataFrame({"x":np.zeros(n)})
    test=pd.DataFrame({"x":np.ones(3)})
    model=BaselineModel().fit(X,y)
    q=model.predict_proba(test)
    assert q.shape==(3,2)
    assert np.all(np.isfinite(q))
    assert np.all(q>=0)
    np.testing.assert_allclose(q.sum(1),1)
    np.testing.assert_allclose(q[:,1],k/n)
    if k*2!=n:
        assert np.all(model.predict(test)==int(k*2>n))
