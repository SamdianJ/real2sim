"""Synthetic signals. Confirm an interior spike cannot hide between three clock checks."""
from pathlib import Path
import sys,numpy as np,pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from calibration.fit import metric
def calc(t,y,ts,v,u,unit='N'):
    a=np.column_stack([ts,v,np.ones(len(ts)),np.full(len(ts),u)])
    return metric(t,y,a,dict(unit=unit,rmse_limit=.1,peak_abs_error_limit=.1))
def test_between_shifts():
    t=np.arange(101)/100.;y=np.zeros_like(t);y[53]=2.
    r=calc(t,y,[.2,.5,.8],[0.,0.,0.],.08)
    assert r['peak_abs_sync_three_points']==0 and r['peak_abs_sync_envelope']==2.
    assert r['rmse_sync_envelope']==pytest.approx(2.**.5)
    assert not r['within_limits']
def test_count_spike():
    t=np.arange(101)/100.;y=np.zeros_like(t);y[53]=3.
    r=calc(t,y,[.2,.5,.8],[0,0,0],.08,'count')
    assert r['peak_abs_sync_envelope']==3 and not r['within_limits']
@pytest.mark.parametrize('unit',['N','count'])
@pytest.mark.parametrize('u',[.0,.00002,.0043,.03,.061])
def test_envelope_brute_force(unit,u):
    rng=np.random.default_rng(34)
    t=np.arange(501)/500.;ts=np.sort(rng.uniform(.10,.90,40))
    y=rng.random(len(t)) if unit!='count' else rng.integers(0,4,len(t))
    v=rng.random(len(ts)) if unit!='count' else rng.integers(0,4,len(ts))
    r=calc(t,y,ts,v,u,unit)
    a=[]
    for x,z in zip(ts,v,strict=True):
        times=np.r_[x-u,x,x+u,t[(t>=x-u)&(t<=x+u)]]
        p=np.interp(times,t,y) if unit!='count' else y[np.searchsorted(t,times+1.e-10,'right')-1]
        a.append(np.max(abs(p-z)))
    assert r['peak_abs_sync_envelope']==pytest.approx(max(a))
    assert r['rmse_sync_envelope']==pytest.approx(np.sqrt(np.trapezoid(np.square(a),ts)/np.ptp(ts)))
    assert r['rmse_sync_envelope']+1e-10>=r['rmse_sync_three_points']
