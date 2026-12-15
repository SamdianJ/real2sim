"""Analytic and enumerated checks for sampling-phase propagation."""
import sys
from pathlib import Path
import numpy as np,pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from sampling import coverage,envelope,intervals
@pytest.mark.parametrize('sign',[1.,-1.])
@pytest.mark.parametrize('period',[.5,1.,1.75])
def test_triangle(sign,period):
    t=np.array([.3,1.3,2.3]);v=np.array([0.,1.,0.])*sign
    q=envelope(t,v,1./period)
    assert abs(q['worst_peak']-(1.-period*.5))<1.e-8
    assert abs(q['phase_90']-.2/period)<1.e-9
def test_sign_change():
    span=intervals(np.array([0.,1.]),np.array([1.,-1.]),.5)
    np.testing.assert_allclose(span,[[0.,.25],[.75,1.]])
def test_multiple_spikes_without_double_counting():
    t=np.array([0.,.1,.2,1.,1.1,1.2,1.5,1.6,1.7])
    f=np.array([0.,1.,0.,0.,1.,0.,0.,1.,0.])
    assert abs(coverage(t,f,.5,1.)-.2)<1.e-10
def test_constant_and_zero():
    for level in (0.,2.,-1.):
        s=envelope([0.,1.],[level]*2,2.)
        assert abs(s['worst_peak']-abs(level))<1e-9 and s['phase_90']==1.
@pytest.mark.parametrize('hz',[3.,4.5,13.,83.])
def test_enumeration(hz):
    rng=np.random.default_rng(261215)
    t=np.sort(rng.random(25)*2.);x=rng.normal(size=len(t))
    s=envelope(t,x,hz)
    u=t[0]+(np.arange(2000)/2000/hz)[:,None]+np.arange(0.,2.,1./hz)[None,:]
    vals=np.abs(np.interp(u,t,x,right=0.,left=0.)).max(1)
    assert 0.<=s['worst_peak']<=min(vals)+1.e-8
    assert abs(np.mean(vals>=.9*s['peak'])-s['phase_90'])<.0016
    assert s['worst_peak']>=min(vals)-.01
