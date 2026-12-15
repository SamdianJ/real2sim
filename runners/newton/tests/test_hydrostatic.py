"""Analytic force recovery on vertical sides and horizontal cap, independent of recorded Newton states."""
import numpy as np
from pathlib import Path
import sys,pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import hydrostatic as h
def box_grid(n=4,z=(.0,.12,.30),r=.08):
    p=2*np.pi*np.arange(n)/n
    x=np.vstack([np.stack([r*np.cos(p),r*np.sin(p),np.full(n,v)],axis=1) for v in z])
    f=[]
    for i in range(len(z)-1):
        for j in range(n):
            l=n*i+j;k=n*i+(j+1)%n
            f.extend([[l,k,k+n],[l,k+n,l+n]])
    return x,h.closed_base(np.array(f),n)
@pytest.mark.parametrize('sides',[4,7,24])
@pytest.mark.parametrize('depth',[.05,.12,.187])
def test_vertical_prism(sides,depth):
    radius=.08
    x,f=box_grid(sides,r=radius)
    rho=1000.
    a=.5*sides*np.sin(2*np.pi/sides)*radius**2
    mass=rho*a*depth
    assert h.volume(x,f,depth)==pytest.approx(a*depth,rel=1e-11)
    height,force,check=h.reference(x,f,mass,rho,sides)
    assert height==pytest.approx(depth,abs=1e-12)
    assert check<1e-11
    # Rule out a spurious solution that applies only the correct total vertical force.
    # Radial sum over all nodes is side pressure integral projected on each local radius.
    er=x[:,:2]/radius
    perimeter=sides*2*radius*np.sin(np.pi/sides)
    expected=.5*rho*h.G*depth**2*perimeter*np.cos(np.pi/sides)
    assert (force[:,:2]*er).sum()==pytest.approx(expected,rel=1e-10)
    # First radial moment about the base. Center of the triangular pressure diagram is h/3.
    assert np.sum((force[:,:2]*er).sum(1)*x[:,2])/expected==pytest.approx(depth/3,rel=1e-10)
def test_vertical_one_triangle_exact():
    # Unit vertical triangle with two vertices on the base, one at the free surface.
    x=np.array([[0.,0.,0.],[1.,0.,0.],[0.,0.,1.]])
    force=h.integrate(x,np.array([[0,1,2]]),1.,1.)/h.G
    assert force[:,1]==pytest.approx(-np.array([3.,3.,2.])/24.)
    assert not force[:,[0,2]].any()
def test_prism_volume_vertically_translated():
    x,f=box_grid(8)
    shift=np.array([.2,-.05,.07]);depth=.21
    vol=h.volume(x,f,depth)
    assert h.volume(x+shift,f,depth+shift[2])==pytest.approx(vol,rel=1e-11)
    assert h.integrate(x+shift,f,depth+shift[2],1030)==pytest.approx(h.integrate(x,f,depth,1030),rel=1e-10,abs=1e-12)
