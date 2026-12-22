"""Validate committed evidence without pretending to retrain external-data models."""
from pathlib import Path
import ast, csv, json, math
ROOT=Path(__file__).resolve().parents[1]
for p in ROOT.rglob('*.py'):
    if not any(x in p.parts for x in ['.git','.venv','node_modules']): ast.parse(p.read_text())
for p in ROOT.rglob('*.ipynb'):
    n=json.loads(p.read_text()); assert n['nbformat']==4
    for c in n['cells']:
        assert c['cell_type'] in ['code','markdown','raw']
        assert not any(o.get('output_type')=='error' for o in c.get('outputs',[])), str(p)
def table(path):
    with (ROOT/path).open(newline='',encoding='latin1' if str(path).startswith('data/') else 'utf-8') as f:return list(csv.DictReader(f))
def close(a,b,tol=1e-6): assert math.isclose(float(a),float(b),abs_tol=tol,rel_tol=tol),(a,b)

# The README quotes the first snapshot of each profile. Every later one must show the same gap.
snaps={}
for p in sorted((ROOT/'snapshots').glob('*.json')):
    day,profile=p.stem.split('_',1); snaps.setdefault(profile,{})[day]=json.loads(p.read_text())
revenue,stratified=snaps['revenue'],snaps['stratified_year']
assert set(revenue)==set(stratified),'a snapshot day has only one profile'
for day in revenue:
    assert revenue[day]['roi_median']>1.5*stratified[day]['roi_median'],day
    for s in (revenue[day],stratified[day]): assert s['dbt_tests']=={'passed':13,'total':13},day
def leaders(s): return ', '.join(g['genre'] for g in sorted(s['genres_with_at_least_10_movies'],key=lambda g:-g['roi_median'])[:3])
readme=(ROOT/'README.md').read_text(encoding='utf-8')
a,b=revenue[min(revenue)],stratified[min(stratified)]
for label,s in (('Top films by revenue',a),('Most-voted films of each year',b)):
    row='| %s | %d | **%.2f** | %s |'%(label,s['movies_after_staging_filters'],s['roi_median'],leaders(s))
    assert row in readme,row
assert 'inflates the median ROI by %.0f%%'%(100*(a['roi_median']/b['roi_median']-1)) in readme
horror=next(g for g in b['genres_with_at_least_10_movies'] if g['genre']=='Horror')
assert "Horror's mean ROI is %.1f against a median of %.2f"%(horror['roi_mean'],horror['roi_median']) in readme

print('Committed evidence and syntax checks passed; see VALIDATION.md for rerun scope.')
