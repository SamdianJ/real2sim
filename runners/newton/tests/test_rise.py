"""C05 prescribed approach is a prospective treatment. Nothing else in the task changes."""
import json
from pathlib import Path
import numpy as np
import pytest
from bench.drive05 import approach
from bench.scene05 import tcp_z

@pytest.mark.parametrize('duration',[.105,.15])
def test_startup_motion(duration):
    t=np.linspace(0.,duration,1001)
    cfg=dict(press=True,rise='quintic',approach_s=duration)
    x=approach(t,cfg)
    assert np.all(np.diff(x)<=1e-13)
    assert np.allclose(x[[0,500,-1]],[.0223,.0159,.0095],rtol=0,atol=1e-12)
    assert max(abs(np.diff(x)[[0,-1]]))/t[1]<2e-6
    late=np.linspace(.15,2.85,800)
    assert np.array_equal(approach(late,cfg),tcp_z(late))
    assert np.array_equal(approach(t,{**cfg,'rise':'original'}),tcp_z(t))
    assert np.allclose(approach(late,{**cfg,'press':False}),.0223,atol=1e-14)
    with pytest.raises(ValueError):
        approach(t,{**cfg,'approach_s':.151})
    with pytest.raises(ValueError):
        approach(t,{**cfg,'rise':'unknown'})

def test_rules_unchanged():
    p=Path(__file__).resolve().parents[1]/'bench/protocols'
    a,b=[json.loads((p/(k+'.json')).read_text(encoding='utf8')) for k in ('05p-band','05v')]
    assert a['rules']==b['rules'] and a['windows_s']==b['windows_s']
    assert set(b['nominal'])-set(a['nominal'])=={'rise','approach_s'}
    assert all(b['nominal'][k]==v for k,v in a['nominal'].items() if k!='steps_per_s')
