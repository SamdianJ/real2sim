"""Synthetic fixtures and intentionally malformed records. No physical observations."""
from pathlib import Path
import csv,io,math,copy,sys
import numpy as np
import pytest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from calibration.fit import (Invalid,plan_check,strict_file,ingest,metric,source_run,COLUMNS,digest)
from calibration.compare import (bootstrap,grouped,select,evaluate,prepare,main)
from calibration.mapping import mapping,channel_fields,mapped_trace,MissingSignal
from bench.score import read,dump,sha
from bench.case_io import load_case,protocol_of
DEMO=ROOT/'evidence/calibration/02s-synthetic'
C=ROOT/'cases/C02'
def temp_csv(tmp,rows):
    path=tmp/'test.csv'
    with path.open('w',encoding='utf-8-sig',newline='') as fp:csv.writer(fp).writerows(rows)
    return path
@pytest.fixture(scope='module')
def case():return load_case(C)
@pytest.fixture
def plan():return read(DEMO/'plan.json')
@pytest.fixture
def rows():
    with (DEMO/'fit.csv').open(encoding='utf-8-sig',newline='') as f:return list(csv.reader(f))
@pytest.mark.parametrize('item,val',[
 ('status','draft'),('protocol','02'),('case_id','MNT-01'),('source_kind','physical_measurement'),
 ('fit_fields',['gravity_m_s2']),('fit_fields',['impedance']),('fit_fields',['iterations']),
 ('fit_fields',['limit_ke']),('fit_fields',['screw']),('fit_fields',['axial_N']),('condition_fields',[]),
 ('condition_fields',['iterations']),('fit_conditions',['up']),('holdout_conditions',['up','up'])])
def test_plan_limits(case,plan,item,val):
    plan[item]=val
    with pytest.raises(ValueError):plan_check(plan,case)
@pytest.mark.parametrize('key,val',[('unit','rad'),('max_dt_s',0),('rmse_limit',None),('peak_abs_error_limit',-1),
       ('end_s',10.),('limit_basis',''),('start_s',True),('signal','pad_N@0'),('unknown','x')])
def test_plan_signal(case,plan,key,val):
    plan['observable_limits'][0][key]=val
    with pytest.raises(ValueError):plan_check(plan,case)
@pytest.mark.parametrize('key,bad',[
 ('time_s','NaN'),('time_s','-3'),('valid','2'),('valid','0'),('value','-Infinity'),
 ('sigma',''),('sigma','0'),('sigma','1e800'),('sync_uncertainty_s','-.1'),('source_kind','physical_measurement'),
 ('condition','up'),('instrument_id',''),('calibration_ref',''),('unit','mm'),('split','holdout'),
 ('specimen_id','second'),('trial_id',''),('signal','unregistered')])
def test_reject_bad_rows(plan,rows,tmp_path,key,bad):
    rows[3][COLUMNS.index(key)]=bad
    with pytest.raises(Invalid):ingest(temp_csv(tmp_path,rows),plan,'fit')
@pytest.mark.parametrize('issue',['duplicate','reverse','missing','truncated','gap','blank','offset','extra_column','short_row','header'])
def test_complete_window(plan,rows,tmp_path,issue):
    if issue=='duplicate':rows.insert(100,rows[100])
    if issue=='reverse':rows[52],rows[53]=rows[53],rows[52]
    if issue=='missing':rows=[row for row in rows if row[5]!='thread_Nm']
    if issue=='truncated':rows=rows[:-10]
    if issue=='gap':del rows[4:9]
    if issue=='blank':
        rows[100][8:11]=['','','0']
    if issue=='offset':rows[120][-1]='0.004'
    if issue=='extra_column':rows[60].append('0')
    if issue=='short_row':rows[69].pop()
    if issue=='header':rows[0][3]='bad'
    with pytest.raises(Invalid):ingest(temp_csv(tmp_path,rows),plan,'fit')
@pytest.mark.parametrize('bad',['{"x":1,"x":2}','{"x":NaN}','{"x":Infinity}','{"x":-Infinity}'])
def test_duplicate_json(tmp_path,bad):
    f=tmp_path/'p.json';f.write_text(bad)
    with pytest.raises(ValueError):strict_file(f)
def test_positive_and_holds(plan,case):
    plan_check(plan,case);x=ingest(DEMO/'fit.csv',plan,'fit')
    assert len(x)==1 and all(len(a)==851 for a in x[0]['obs'].values())
    report=read(DEMO/'holdout-report.json')
    assert report['comparison']=='within_limits' and report['real_validation']=='inconclusive'
    assert not report['physical_measurement_declared'] and report['rl']=='not_tested'
    assert report['candidate']['parameters']==read(DEMO/'generator.json')['known_parameters']
    assert report['candidate']['uncertainty']['limits'] is None
def test_holdout_is_read_only():
    result=evaluate(DEMO/'plan.json',DEMO/'holdout.csv',DEMO/'fit-lock.json')
    assert result==read(DEMO/'holdout-report.json')
@pytest.mark.parametrize('item',['signals','candidate','limit','lock','specimen','trial','source','fitonly'])
def test_holdout_detects_drift(tmp_path,item):
    plan=read(DEMO/'plan.json');lock=read(DEMO/'fit-lock.json')
    with (DEMO/'holdout.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.reader(f))
    p=DEMO/'plan.json';q=DEMO/'fit-lock.json';d=DEMO/'holdout.csv'
    if item in ('signals','candidate','limit'):
        if item=='signals':plan['purpose']='modified'
        if item=='candidate':plan['candidates'][0]['runs']['up']='removed'
        if item=='limit':plan['observable_limits'][0]['rmse_limit']*=5.
        p=tmp_path/'plan.json';dump(p,plan)
    if item=='lock':
        lock['selection']['parameters']['lead_m']*=2.;q=tmp_path/'lock.json';dump(q,lock)
    if item in ('specimen','trial','source'):
        for r in rows[1:]:
            if item=='specimen':r[1]='synthetic-0'
            if item=='trial':r[0]='mock-down'
            if item=='source':r[4]='physical_measurement'
        d=temp_csv(tmp_path,rows)
    if item=='fitonly':d=DEMO/'fit.csv'
    with pytest.raises(Invalid):evaluate(p,d,q)
def test_curve_sync_and_coverage():
    t=np.linspace(0.,1.,11);y=t*2
    a=np.array([[.2,.4,.1,.1],[.4,.8,.1,.1],[.7,1.4,.1,.1]])
    lim=dict(unit='N',rmse_limit=.1,peak_abs_error_limit=.15)
    v=metric(t,y,a,lim)
    assert v['rmse']<1.e-10 and v['rmse_sync_three_points']==pytest.approx(.2)
    assert not v['within_limits']
    a[0,0]=0.
    with pytest.raises(Invalid):metric(t,y,a,lim)
def test_piecewise_counts():
    t=np.array([0.,1.,2.]);a=np.array([[.2,1.,.1,0.],[.8,1.,.1,0.],[1.9,0.,.1,0.]])
    lim=dict(unit='count',rmse_limit=.05,peak_abs_error_limit=.1)
    assert metric(t,np.array([1.,0.,1.]),a,lim)['rmse']==0.
def test_grouping():
    r=lambda s,c,x:dict(specimen=s,condition=c,score=x)
    values=grouped([r('a','x',0.),r('a','x',4.),r('a','y',10.),r('b','x',8.)])
    assert values.tolist()==[6.,8.]
    assert bootstrap(np.arange(4),True)['limits'] is None and bootstrap(np.arange(6),False)['limits'] is None
    assert bootstrap(np.arange(6),True)==bootstrap(np.arange(6),True)
    lo,hi=bootstrap(np.arange(6),True)['limits']
    assert lo<2.5<hi
def test_failed_fit_not_rescued_by_holdout():
    v=read(ROOT/'evidence/calibration/06-servo-mesh/holdout-report.json')
    assert v['candidate']['all_within_limits'] and v['fit_status']=='rejected' and v['comparison']=='rejected'
def test_force_semantics():
    assert mapping('02','pad_N@1')[0] is None
    assert mapping('02','pad_radial_N@1')[0]=='raw/pad_radial_N@1'
    assert mapping('01b','pull_N')[0]=='raw/pull_N'
    assert mapping('03b','anchor_x_N')[0] is None and mapping('03b','joint_pair_z_N')[0]=='inferred_total_z_N'
    assert mapping('04','feed_m')[0] is None
    with pytest.raises(MissingSignal):mapped_trace(None,dict(id='02'),None,'pad_N@0')
def test_archive_binding(case):
    db={r['id']:r for r in read(ROOT/'evidence/analysis/trials.json')}
    key='screw-grid/02s-down-L1C1D1'
    for f in ['trace_sha','run_sha','score_sha','protocol_sha','rescored_exact']:
        copydb=copy.deepcopy(db[key]);copydb[f]=False
        with pytest.raises(Invalid):source_run('archive:'+key,case,protocol_of(case,'02s-grid'),{key:copydb})
def test_empty_lock_rejected(tmp_path):
    f=tmp_path/'f.json';dump(f,[])
    assert main(['evaluate','--plan',str(DEMO/'plan.json'),'--data',str(DEMO/'holdout.csv'),'--lock',str(f),'--out',str(tmp_path/'out.json')])==2
    assert not (tmp_path/'out.json').exists()
