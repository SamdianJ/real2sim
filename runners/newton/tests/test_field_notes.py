"""Editable notes are bound to the nine scenes and cannot be mistaken for calibration data."""
from copy import deepcopy
import json
from pathlib import Path
import hashlib
from bs4 import BeautifulSoup
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parents[1]
def load(n):return json.loads((ROOT/n).read_text(encoding='utf8'))
def test_fields_and_example():
    doc=BeautifulSoup((ROOT/'lab.html').read_text(encoding='utf8'),'html.parser')
    sheets=doc.select('.sheet')
    assert len(sheets)==9 and len(doc.select('.sheet input[name]'))==201
    schema=load('schema/field-notes.schema.json')
    check=Draft202012Validator(schema).is_valid
    assert not doc.select('iframe,form,script[src],link[rel=stylesheet]')
    cards={}
    for i,s in enumerate(sheets,1):
        cid=f'MNT-{i:02d}'
        assert s.get('data-case')==cid and s.get('id')==f'C{i:02d}'
        plan=load(f'cases/C{i:02d}/lab/sweep.template.json')
        assert plan['case_id']==cid
        c=load(f'cases/C{i:02d}/case.json')
        inputs=s.select('input[name]')
        assert len(inputs)==len(set(x['name'] for x in inputs))
        fields=schema['properties']['cards']['properties'][cid]['properties']
        assert set(x['name'] for x in inputs)==set(fields)
        for input_ in inputs:
            assert int(input_['maxlength'])==fields[input_['name']]['maxLength']
            assert input_.get('aria-label') and not input_.get('value')
        assert set(q['key'] for q in c['channels'])>=set(plan['signals'])
        assert all(f'hz__{key}' in fields and f'sigma__{key}' in fields for key in plan['signals'])
        assert all(stage['phase'] in s.get_text() for stage in c['stages'])
        cards[cid]={f:'' for f in fields}
    digest=hashlib.sha256((ROOT/'schema/nine-cases.json').read_bytes()).hexdigest()
    assert digest==doc.body['data-sha']
    x=dict(kind='planning_notes_only',version='1.0',cards=cards,cases_sha256=digest)
    assert check(x)
    x['cards']['MNT-02']['fit_id']='F2'
    assert check(x)
    assert not check(x|dict(kind='physical_measurement'))
    assert not check(x|dict(cases_sha256='0'*64))
    bad=deepcopy(x);del bad['cards']['MNT-02']['batch']
    assert not check(bad)
    bad=deepcopy(x);bad['cards']['MNT-05']['operator']='x'*35
    assert not check(bad)
def test_diagnostic_ledger():
    d=load('evidence/analysis/clip-events.json')
    assert d['count']==196 and len(d['conditions'])==7
    assert len(d['forces_N'])==4 and len(d['angles_deg'])==7
    for r in d['conditions']:
        mode=r['trial'].split('05v-')[-1]
        if mode in ['coarse','nominal','half','slow']:
            assert r['range_ms'][0]>0 and r['compared']==28
        if mode=='original':assert r['range_ms'][1]<0
        if mode=='no-press':assert r['first_load_s'] is None and r['compared']==0
def test_scenario_hydrostatic_guards():
    d=load('evidence/diagnostics/hydrostatic.json')
    assert d['analysis_only'] and len(d['rows'])==28
    s=next(x for x in d['rows'] if x['group']=='locate' and x['key']=='02d-unscaled-quarter')
    assert s['verdict']=='pass' and s['peak_leak_particles']==0
    assert s['mean']['axial_support_relative_deviation']<.0003
    assert .2349<s['mean']['relative_sum_absolute_deviation']<.2351
    assert s['alternatives']['inset']['relative_sum_absolute_deviation']>.21
