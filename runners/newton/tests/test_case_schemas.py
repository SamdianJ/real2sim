"""Regression tests for the per-case contracts and the frozen inspection set."""
from copy import deepcopy
from pathlib import Path
import json
import pytest
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parents[1]
def read(p):
    return json.loads((ROOT/p).read_text(encoding='utf8'))
ALL=read('schema/nine-cases.json')
CATALOG=read('schema/catalog.json')
@pytest.mark.parametrize('i',range(9),ids=[f'C{i:02d}' for i in range(1,10)])
def test_frozen_scenario(i):
    item=CATALOG['cases'][i]
    s=read(item['case_schema_path']);r=read(item['path'])
    check=Draft202012Validator(s).is_valid
    assert ALL[i]==r and check(r)
    assert not check(ALL[(i+1)%9])
    # A valid alternate description or row ordering is allowed.
    d=deepcopy(r);d['entities'].reverse();d['task']+='　补充备注。'
    assert check(d)
    for group,what in [('channels','unit'),('calibration','unit'),('entities','classification'),
                       ('probes','study'),('probes','sha256')]:
        d=deepcopy(r)
        row=d[group][0]
        row[what]={'unit':'kg' if row.get('unit')!='kg' else 'm','classification':'纯刚体' if row.get('classification')!='纯刚体' else '刚体铰链',
                   'study':'-altered','sha256':'0'*64}[what]
        assert not check(d)
    for group in ['entities','calibration','channels','stages']:
        d=deepcopy(r)
        d[group].pop()
        assert not check(d)
        d[group].append(d[group][0])
        assert not check(d)
    d=deepcopy(r);d['stages'][0],d['stages'][1]=d['stages'][1],d['stages'][0]
    assert not check(d)
    for key in ['verification','validation','uncertainty_quantification','dynamics']:
        d=deepcopy(r)
        del d['acceptance']['physics'][key]
        assert not check(d)
def test_case_schema_ids():
    assert len({read(row['case_schema_path'])['$id'] for row in CATALOG['cases']})==len(ALL)==9
