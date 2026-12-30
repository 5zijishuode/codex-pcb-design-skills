"""Calibration of the reduced sources, solver response and time-step sensitivity."""
from pathlib import Path
import tempfile,copy,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'skills/pcb-design-workflow/scripts/sim'))
from immunity import *
demo=ROOT/'examples/immunity'
cfg=json.loads((demo/'immunity.json').read_text(encoding='utf8'))
checks={}
def check(name,x,target,tol):
    print(name,x,flush=True);must(abs(x-target)<=tol,name)
    checks[name]=float(x)
def timing(t,z,lo):
    pk=int(z.argmax());a=z[:pk+1]/z[pk];b=z[pk:]/z[pk]
    x=np.interp(lo,a,t[:pk+1]);y=np.interp(.9,a,t[:pk+1])
    zhalf=np.flatnonzero(b<.5)[0]
    end=np.interp(.5,b[zhalf-1:zhalf+1][::-1],t[pk+zhalf-1:pk+zhalf+1][::-1])
    span=(y-x)/(.9-lo)
    return span,end-x+lo*span
with tempfile.TemporaryDirectory(dir=ROOT/'tests') as tmp:
    path=Path(tmp)
    def fixture(kind,suffix,resistance,**args):
        opt=dict(cfg[kind],**args);source,stop,step,x,y=pulse(kind,opt,'p','0',1,1)
        source.append('V__emsense __emout p 0')
        t,d,_=simulate(path/suffix,[f'Rload p 0 {resistance}'],source,f'tran {step} {stop} 0 {step}',['v(p)','i(v__emsense)'])
        return t,d['v(p)'],d['i(v__emsense)']
    t,v,i=fixture('esd','contact','2')
    check('contact_A_peak',max(i),7.5,.02)
    check('contact_10_90_ns',timing(t*1e9,i,.1)[0]*.8,.8,.02)
    for ns,goal in [(30,4),(60,2)]:check(f'contact_{ns}ns_A',np.interp(5.1+ns,t*1e9,i),goal,.02)
    t,v,i=fixture('eft','burst','50',bursts=1,pulses=3)
    check('eft_half_load_V',max(v),250,.1)
    idx=np.flatnonzero((v[:-1]<125)&(v[1:]>=125))
    check('eft_count',len(idx),3,0)
    check('eft_spacing_us',np.diff(t[idx]).mean()*1e6,10,.04)
    sel=t<.8e-6;u=v[sel];a=t[sel]*1e9
    check('eft_10_90_ns',timing(a,u,.1)[0]*.8,5,.1)
    pk=u.argmax()
    check('eft_width_ns',np.interp(125,u[pk:][::-1],a[pk:][::-1])-np.interp(125,u[:pk+1],a[:pk+1]),50,.2)
    for tag,resistance in [('oc','1e9'),('sc','1e-5')]:
        t,v,i=fixture('surge',tag,resistance,additional_ohm=0)
        s,lo,p,f,h=(v,.3,500,1.2,50) if tag=='oc' else (i,.1,250,8,20)
        front,half=timing(t*1e6,s,lo)
        check('surge_'+tag+'_peak',s.max(),p,.25)
        check('surge_'+tag+'_virtual_front_us',front,f,.02)
        check('surge_'+tag+'_virtual_half_us',half,h,.03)
    (path/'divider.cir').write_text('Receiver load\nRload jack 0 150\n.end\n',encoding='ascii')
    div=rf(dict(cfg['cs'],netlist='divider.cir',probes=['v(jack)'],limits={},coupling_F=1e-3),path,path/'divider')
    check('CS_matched_V',div['results'][0]['peak'],1.,1e-6)
    for key in ('esd','eft','surge'):
        test=dict(cfg[key],polarities=[1])
        if key=='eft':test.update(bursts=1,pulses=4)
        compare=[]
        for n in [1,2]:
            conf=dict(test,refine=n==2)
            result=run_pulses(key,conf,demo,path/(key+str(n)))['cases'][0]
            compare.append([result['probes'][0]['maximum'],result['energy'][0]['positive_J']])
        err=np.abs(np.array(compare[0])/compare[1]-1)
        check(key+'_refine_V_error',err[0],0,.02)
        check(key+'_refine_J_error',err[1],0,.02)
    try:deck(dict(cfg['esd'],pin='nonexistent'),demo)
    except ValueError:check('invalid_node_rejected',1,1,0)
    else:raise AssertionError('unknown node accepted')
save(ROOT/'tests/checks-immunity.json',checks)
