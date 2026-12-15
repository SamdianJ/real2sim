"""Only local staging, automated role separation and immutability. No hardware."""
import pytest,sys,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from calibration.series import (check_spec,make,example,EXAMPLES)
from calibration.fit import Invalid,plan_check
from bench.score import sha,read
from bench.case_io import load_case,protocol_of
from jsonschema import Draft202012Validator
@pytest.mark.parametrize('k',sorted(EXAMPLES))
def test_example_registered(k):
    a=example(k)
    assert read(ROOT/('cases/C'+k)/'lab/sweep.template.json')==a
    assert check_spec(a)[0]==k
@pytest.mark.parametrize('k',sorted(EXAMPLES))
def test_staging(k,tmp_path):
    c=ROOT/('cases/C'+k)
    a=example(k)
    p=ROOT/'bench/protocols'/(a['protocol']+'.json')
    old=sha(c/'case.json'),sha(p),sha(ROOT/'schema/catalog.json')
    run=make(a,tmp_path/'trial')
    assert old==(sha(c/'case.json'),sha(p),sha(ROOT/'schema/catalog.json'))
    schedule=read(run/'schedule.json')
    for f,h in schedule['identity'].items():assert sha(run/f)==h
    q=read(run/('cases/C'+k)/'case.json')
    Draft202012Validator(read(run/'schema/case.schema.json')).validate(q)
    s=protocol_of(q,a['protocol'])
    assert s['criteria']==protocol_of(load_case(c),a['protocol'])['criteria']
    assert s['sha256']!=sha(p) and len(s['variants'])==7
    assert read(run/s['config_path'])['rules']==read(p)['rules']
    assert not (run/'results').exists()
    assert len(schedule['outputs'])==6
    assert len({v['output'] for v in schedule['outputs']})==6
    draft=read(run/'plan.template.json')
    assert draft['status']=='draft' and draft['source_kind']=='physical_measurement'
    with pytest.raises(Invalid):plan_check(draft,q)
    # Synthetic wiring, never endorsed limits.
    draft.update(status='demonstration',source_kind='synthetic_fixture',reviewed_by='selftest')
    for row in draft['observable_limits']:
        row.update(start_s=.01,end_s=.1,max_dt_s=.01,rmse_limit=.01,peak_abs_error_limit=.02,limit_basis='software test')
    plan_check(draft,q)
    with pytest.raises(FileExistsError):make(a,run)
@pytest.mark.parametrize('bad',['dt','pressure','same','nomode','geometry','negative','protocol','signal','empty','negative-2','missing','conditions','overlap','name','ignored'])
def test_bad_spec(bad):
    s=example('08')
    if bad=='dt':s['candidates'][0]['parameters']={'steps_per_s':1}
    if bad=='pressure':s['conditions'][0]['inputs']={'pinch_N':-1.}
    if bad=='same':s['candidates'][1]['parameters']=s['candidates'][0]['parameters']
    if bad=='nomode':s['conditions'][0]['inputs']={'mode':'ignore'}
    if bad=='geometry':s['conditions'][0]['inputs']={'radius_m':.1}
    if bad=='negative':s['candidates'][0]['parameters']={'mu':-1.}
    if bad=='protocol':s['protocol']='09'
    if bad=='signal':s['signals']=['unobserved']
    if bad=='empty':s['signals']=[]
    if bad=='negative-2':s['candidates'][0]['parameters']={'E_Pa':-1.}
    if bad=='missing':del s['conditions']
    if bad=='conditions':s['conditions'][1]['inputs']=s['conditions'][0]['inputs']
    if bad=='overlap':s['conditions'][0]['split']='holdout'
    if bad=='name':s['candidates'][0]['label']='../P1'
    if bad=='ignored':
        s=example('01')
        for i,row in enumerate(s['candidates']):row['parameters']={'tape_ky_scale':i+1}
    with pytest.raises((Invalid,ValueError)):check_spec(s)
