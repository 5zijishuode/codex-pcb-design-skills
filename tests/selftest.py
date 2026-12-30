"""Numerical checks independent of the source PCB. No GUI."""
from pathlib import Path
import sys,json,tempfile,copy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'skills/pcb-design-workflow/scripts/sim'))
from common import *
import signal_si as si, transient, electrothermal as et
import skrf as rf
base=ROOT/'examples/demo'
cfg=json.loads((base/'simulation.json').read_text(encoding='utf8'))
checks={}
def ok(key,test,value):
    if not test:raise ValueError(key+' failed: '+str(value))
    checks[key]=value
    print(key,value,flush=True)
with tempfile.TemporaryDirectory(dir=ROOT/'tests') as tmp:
    out=Path(tmp)
    c=copy.deepcopy(cfg['si'])
    c['rlgc'].update(R_ohm_m=0,L_H_m=250e-9,G_S_m=0,C_F_m=100e-12)
    n=si.channel(c,base)[0]
    n.write_touchstone('match',dir=str(out))
    del c['rlgc']
    c['touchstone']='match.s2p'
    a=si.run(c,out,out)
    ok('matched_s2p_delay_ns',abs(a['group_delay_ns']-.5)<1e-7,a['group_delay_ns'])
    ok('matched_s2p_loss_dB',abs(a['insertion_loss_dB'])<1e-8,a['insertion_loss_dB'])
    ok('prbs7_eye_V',.98<a['eye']['vertical_opening_V']<1.01,a['eye']['vertical_opening_V'])
    arr=np.zeros((len(n.f),4,4),complex)
    for i,j in [(0,2),(1,3)]:arr[:,i,j]=arr[:,j,i]=n.s[:,1,0]
    rf.Network(frequency=n.frequency,s=arr,z0=50).write_touchstone('pair',dir=str(out))
    c.update(touchstone='pair.s4p',ports_inP_inN_outP_outN=[1,2,3,4])
    a=si.run(c,out,out)
    ok('matched_s4p_differential',abs(a['group_delay_ns']-.5)<1e-7 and a['max_diff_to_common_magnitude']<1e-10,a['group_delay_ns'])
    (out/'rc.cir').write_text('RC independent step\nV1 src 0 pulse(0 1 1u 1n 1n 20m 40m)\nR1 src load 1k\nC1 load 0 1u\n.end\n',encoding='ascii')
    r=transient.run(dict(netlist='rc.cir',stop_s=.002,max_step_s=1e-6,vectors=['v(load)']),out,out)
    data=np.loadtxt(out/'tran.dat')
    v=float(np.interp(.001001,data[:,0],data[:,1]))
    ok('RC_one_tau_V',abs(v-(1-math.exp(-1)))<2e-4,v)
    c=copy.deepcopy(cfg['electrothermal'])
    r=et.run(c,base,out)
    ok('coupled_heat_balance_W',r['heat_balance_W']<1e-7 and r['history'][-1]['max_delta_C']<.005,r['heat_balance_W'])
    ok('thermal_feedback_W',r['copper_W']>r['history'][0]['copper_W'],r['copper_W']-r['history'][0]['copper_W'])
    c['thermal']['coarsen']=5
    fine=et.run(c,base,out)
    ok('fine_thermal_peak_C',abs(r['peak_board_C']-fine['peak_board_C'])<10.,fine['peak_board_C'])
    c['thermal']['coarsen']=10
    c['cases'][0]['terminals']['J2.1']=-1
    cold=et.run(c,base,out)
    ok('reduced_load_peak_C',cold['peak_board_C']<r['peak_board_C'],cold['peak_board_C'])
    c=copy.deepcopy(cfg['transient']); c['max_step_s']/=2
    b=transient.run(c,base,out)
    ok('buck_half_step_mean_V',abs(b['probes']['v(out)']['mean']-4.36)<.05,b['probes']['v(out)']['mean'])
save(ROOT/'tests/checks.json',checks)
