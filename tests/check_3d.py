"""Independent checks and positive/negative geometry fixtures. Run with KiCad 10 CPython."""
from pathlib import Path
import sys,copy,tempfile,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'skills/pcb-design-workflow/scripts/sim'))
from common import *
import cfd3d as flow,junction,em3d
base=ROOT/'examples/demo'
cfg=json.loads((base/'simulation.json').read_text(encoding='utf8'))
checks={}
def ok(name,val,good):
    print(name,val,flush=True)
    must(good,name)
    checks[name]=val
with tempfile.TemporaryDirectory(dir=ROOT/'tests') as tmp:
    out=Path(tmp)
    rho=1.184;nu=1.56e-5;dp=.025;h=.001;L=.008
    v,_=flow.flow(np.ones((6,4,8),bool),h,nu,rho,dp,3000,.00001,True)
    z=(np.arange(8)+.5)*h;u=dp*z*(L-z)/(2*rho*nu)
    error=float(np.linalg.norm(v[0,0,:,0]-u)/np.linalg.norm(u))
    ok('Poiseuille_relative_L2',error,error<.02)
    c=copy.deepcopy(cfg['junction'])
    c.update(initial_C=25,profile=[dict(duration_s=.2,W=1,board_C=25,case_C=25)],limit_C=27)
    a=junction.run(c,base,out)
    ok('Tj_one_tau_C',a['peak_C'],abs(a['peak_C']-25-4*(1-math.exp(-1)))<1e-8 and a['over_budget'])
    c=copy.deepcopy(cfg['cfd3d'])
    a=flow.run(c,base,out)
    ok('power_balance_relative',a['balance_rel'],a['balance_rel']<1e-8)
    t=a['chips'][0]['junction_C']
    c['chips'][0]['W']/=2
    b=flow.run(c,base,out);t2=b['chips'][0]['junction_C']
    ok('half_power_Tj_C',t2,25<t2<t)
    ctr=copy.deepcopy(cfg['em3d']);ctr.pop('epsilon_r',None);ctr.pop('tan_delta',None)
    a=em3d.run(ctr,base,out)
    ok('extracted_6layer_mm2',a['board_area_mm2'],a['holes']==2 and len(a['layers'])==6 and abs(a['board_area_mm2']-640)<1e-5)
    c=json.loads((base/'ports.json').read_text(encoding='utf8'))['em3d']
    a=em3d.run(c,base,out);ok('ports',a['ports'],a['ports']==2)
    ok('FDTD_probes',a['solver']['probes'],a['solver']['probes']==4)
    for name in ['port_ut_1','port_ut_2','port_it_1','port_it_2']:
        data=np.loadtxt(out/name,comments=['#','%'])
        ok(name+'_samples',len(data),len(data)>100 and np.isfinite(data).all() and abs(data[:,1]).max()>1e-10)
    c['ports'][0]['reference_net']='NO_GROUND'
    try:em3d.run(c,base,out)
    except ValueError as exc:ok('reject_invalid_port',str(exc),'端口' in str(exc))
    else:raise AssertionError('invalid port accepted')
save(ROOT/'tests/checks-3d.json',checks)
