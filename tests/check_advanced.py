"""Validate a completed advanced demo and independently test response and input checks."""
from pathlib import Path
import hashlib,sys,tempfile,copy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'skills/pcb-design-workflow/scripts/sim'))
from common import *
import skrf as rf
from conducted import spectrum
from enclosure import solve
from sparams import bands
base=ROOT/'examples/demo'
def parse(f):return json.loads(f.read_text(encoding='utf8'))
def select():
    for f in sorted((ROOT/'reports').glob('*/summary.json'),reverse=True):
        v=parse(f)
        if Path(v['source'])==base/'advanced.json' and v['exit_code']==0 and len(v['jobs'])==5:return f.parent
    raise RuntimeError('请先执行 examples/demo/advanced.json')
out=select()
r=parse(out/'summary.json');cfg=parse(base/'advanced.json')
must(parse(out/'inputs.json')==cfg,'配置已改变，请重跑')
checks={}
def check(key,test,val):
    must(test,key+' failed '+str(val));checks[key]=val;print(key,val,flush=True)
for k,row in r['jobs'].items():
    for f,digest in row['sha256'].items():must(hashlib.sha256(Path(f).read_bytes()).hexdigest()==digest,'输入变化')
    must((out/k/'result.json').is_file(),'missing '+k)
def result(key):return r['jobs'][key]['result']
a=result('enclosure');b=result('natural')
check('forced_volume_m3_s',abs(a['supply_m3_s']-.009)<1e-10,a['supply_m3_s'])
for k in ['enclosure','natural']:
    t=result(k);flow=t['mean_outward_kg_s']
    check(k+'_mass_error',min(flow)<0<max(flow) and t['mass_imbalance']<.02,t['mass_imbalance'])
    must((out/k/'case.smv').stat().st_size>0 and list((out/k).glob('*.sf')),'无切片数据')
check('plume_m_s',b['supply_m3_s']==0 and b['air'][0]['upper_face_vertical_m_s']>0,b['air'][0]['upper_face_vertical_m_s'])
with tempfile.TemporaryDirectory(dir=ROOT/'tests') as tmp:
    cold=copy.deepcopy(cfg['natural']);cold['blocks'][1]['W']=0
    blank=solve(cold,Path(tmp),True)
    rise=b['air'][0]['mean_C']-blank['air'][0]['mean_C']
    check('heated_minus_cold_C',rise>1,rise)
    try:solve(cfg['enclosure'],Path(tmp),True)
    except ValueError as err:check('negative_test','自然对流' in str(err),str(err))
    else:raise ValueError('自然对流误接收风扇')
n=rf.Network(str(out/'sparams/pcb.s2p'));s=n.s
check('s2p_samples',s.shape==(121,2,2) and np.isfinite(s).all() and n.f[0]==2e9 and n.f[-1]==5e9,len(s))
peak=float(np.linalg.svd(s,compute_uv=False).max())
check('max_sigma',peak<=1.001,peak)
delta=float(np.max(abs(s[:,1,0]-s[:,0,1])))
check('reciprocity',delta<.02,delta)
for j in [1,2]:
    with np.load(out/f'sparams/band_0000_port_{j}/waves.npz') as v:
        err=float(np.linalg.norm(s@v['a'].T[:,:,None]-v['b'].T[:,:,None])/np.linalg.norm(v['b']))
        check(f'port{j}_reconstruction',err<1e-7,err)
f=np.geomspace(1e7,5e9,300);groups=bands(f,f[-1])
check('band_partition',np.array_equal(np.sort(np.concatenate([x[0] for x in groups])),np.arange(len(f))) and all(np.all((f[i]>=l*(1-1e-10))&(f[i]<=h)) for i,l,h in groups),len(groups))
e=result('emc')
check('farfield_power_error',e['drive_port']==1 and len(e['points'])==3 and 0<e['worst_integral_error']<.25,e['worst_integral_error'])
z=np.loadtxt(out/'emc/farfield.csv',delimiter=',',skiprows=1)
for row in e['points']:
    check(str(row['Hz'])+'_max_dBuV_m',abs(z[z[:,0]==row['Hz'],3].max()-row['peak_dBuV_m'])<1e-7,row['peak_dBuV_m'])
t=np.linspace(0,1e-3,50001)
f,v=spectrum(t,1e-3*np.sqrt(2)*np.sin(2*np.pi*250000*t),0,1e5,1e6)
check('one_mVrms_dBuV',abs(v.max()-60)<.02,float(v.max()))
check('receiver_peak_Hz',abs(result('conducted')['peak_Hz']-250000)<1,result('conducted')['peak_Hz'])
save(ROOT/'tests/checks-advanced.json',dict(report=out.name,checks=checks))
