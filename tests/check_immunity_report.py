"""Validate the complete synthetic demonstration, including both polarities and HTML assets."""
from pathlib import Path
import sys, re, json, hashlib
import numpy as np
root=Path(__file__).resolve().parents[1]
r=Path(sys.argv[1]) if len(sys.argv)>1 else next(p.parent for p in sorted((root/'reports').glob('*/summary.json'),reverse=True) if (p.parent/'report.html').exists() and Path(json.loads(p.read_text(encoding='utf8'))['source']).name=='immunity.json' and json.loads(p.read_text(encoding='utf8'))['demo'])
s=json.loads((r/'summary.json').read_text(encoding='utf8'))
assert s['demo'] and s['exit_code']==1
page=(r/'report.zh.html').read_text(encoding='utf8')
assert (r/'report.en.html').read_text(encoding='utf8').count('Excess ≈ 5.62 V')==2
assert page.count('超出约 5.62 V')==2 and '示例验证' in page
assert page.count('<img ')==8
for name in re.findall('(?:href|src)="([^"]+)"',page):assert (r/name).is_file(),name
jobs=s['jobs']
assert set(jobs)==set('cs rs esd eft surge'.split())
for k,j in jobs.items():
 assert 'error' not in j and (j['status']=='超过限值')==(k=='surge')
 for p,h in j['sha256'].items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
 if k in ('rs','cs'):continue
 cases=j['result']['cases']
 assert sorted(c['polarity'] for c in cases)==[-1,1]
 for c in cases:
  path=r/k/c['folder']
  wave=np.loadtxt(path/'wave.csv',skiprows=1,delimiter=',')
  assert len(wave)==c['samples'] and np.all(np.isfinite(wave)) and np.all(np.diff(wave[:,0])>0)
  peak=float((wave[:,1]*c['polarity']).max())
  assert (peak>8)==(k=='surge') and peak>6 and c['energy'][0]['positive_J']>0
  if k=='eft':
   x=np.loadtxt(path/'source.csv',skiprows=1,delimiter=',')
   edges=np.where(np.diff((abs(x[:,1])>250).astype(int))==1)[0]
   assert len(edges)==150 and abs(x[edges[75],0]-x[edges[0],0]-.3)<1e-9
   cond=abs(wave[:,1])>4
   indices=np.where(np.diff(cond.astype(int))==1)[0]
   assert len(indices)>=150 and wave[indices[-1],0]>.3
  print(k,c['polarity'],round(peak,5))
assert jobs['cs']['result']['points']==1601
rs=jobs['rs']['result']['results']
assert len(rs)==2 and all(0<x['V_rms']<.01 and x['empty_error']<.01 for x in rs)
print('Verified demo, hashes, fields, pulses, files and decisions.')
