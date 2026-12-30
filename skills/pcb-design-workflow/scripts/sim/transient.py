"""Batch transient with a local flattened SPICE circuit; no user control scripts."""
import csv,os,re,subprocess
import numpy as np
from pathlib import Path
from common import must,positive,chart,ROOT,TOOLS

def run(cfg,base,out):
    deck=(base/cfg['netlist']).resolve(strict=True)
    lines=deck.read_text(encoding='utf-8-sig').splitlines()
    must(len(lines)>1,'netlist requires title first and .end last')
    active=[line.strip() for line in lines[1:] if line.strip() and not line.lstrip().startswith('*')]
    must(active and active[-1].lower()=='.end','missing .end')
    for line in active[:-1]:
        if line.startswith('.'):
            must(line.lower().split()[0] in ('.subckt','.ends','.param','.func','.model','.global','.ic','.nodeset','.temp','.options'),
                'use a flattened circuit, no .control/.tran/includes or other commands: '+line[:72])
        must(not any(v in line for v in ['\x00','`',';','\\','$','!']),'unsupported control character in circuit')
    vec=cfg['vectors']
    must(vec and len(set(vec))==len(vec) and all(re.fullmatch(r'[vi]\([a-zA-Z0-9_./:+\-]+(?:,[a-zA-Z0-9_./:+\-]+)?\)',v) for v in vec),'invalid probes')
    stop=positive(cfg['stop_s']);step=positive(cfg['max_step_s'])
    must(2<stop/step<=1500000,'check stop_s / max_step_s')
    ctrl=['.control','set noaskquit','set numdgt=14','set wr_singlescale',
          f'tran {step:.15g} {stop:.15g} 0 {step:.15g}',
          'wrdata tran.dat '+' '.join(vec),'quit','.endc','.end']
    (out/'run.cir').write_text('\n'.join(['PCB local transient']+active[:-1]+ctrl)+'\n',encoding='ascii')
    lib=TOOLS/'ngspice/Library'
    env=dict(os.environ,SPICE_SCRIPTS=str(lib/'share/ngspice/scripts'),SPICE_LIB_DIR=str(lib/'share/ngspice'))
    exe=lib/'bin/ngspice_con.exe'
    with (out/'ngspice.log').open('wb') as fp:
        proc=subprocess.run([str(exe),'-n','-b','run.cir'],cwd=out,env=env,stdout=fp,stderr=subprocess.STDOUT,timeout=240)
    log=(out/'ngspice.log').read_text(encoding='utf8',errors='replace')
    must(proc.returncode==0 and (out/'tran.dat').exists() and not re.search(r'(?im)^\s*(?:fatal|error:)|timestep too small|simulation aborted',log),'ngspice failed, see ngspice.log')
    a=np.loadtxt(out/'tran.dat',ndmin=2)
    t=a[:,0]
    must(a.shape[1]==len(vec)+1 and len(t)>2 and np.isfinite(a).all() and np.all(np.diff(t)>0) and t[-1]>=stop*(1-1e-7),'truncated/invalid trace')
    start=float(cfg.get('measure_from_s',0))
    must(0<=start<t[-1] and (t>=start).sum()>=3,'invalid measurement window')
    np.savetxt(out/'wave.csv',a,delimiter=',',header='time_s,'+','.join('"'+x+'"' for x in vec),comments='')
    times=np.r_[start,t[t>start]]
    summary={}
    for i,name in enumerate(vec,1):
        y=np.interp(times,t,a[:,i])
        mean=np.trapezoid(y,times)/(times[-1]-start)
        rms=np.sqrt(np.trapezoid(y*y,times)/(times[-1]-start))
        summary[name]=dict(min=float(y.min()),max=float(y.max()),pp=float(np.ptp(y)),mean=float(mean),rms=float(rms),
                           unit='V' if name.startswith('v') else 'A',peak_s=float(times[y.argmax()]))
    for v,limit in cfg.get('max_abs',{}).items():
        row=summary[v];row['limit']=positive(limit)
        row['exceeded']=max(abs(row['min']),abs(row['max']))>row['limit']
    chart(out/'transient.png','开关瞬态 · ngspice',[(t*1e6,a[:,i],name+'  /  '+summary[name]['unit']) for i,name in enumerate(vec,1)],'时间  /  µs')
    return dict(samples=len(t),stop_s=stop,measure_from_s=start,probes=summary,
                over_budget=any(r.get('exceeded') for r in summary.values()),warnings=[l[:240] for l in log.splitlines() if 'warning' in l.lower()][:12])
