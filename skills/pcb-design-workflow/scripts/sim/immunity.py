"""Ngspice susceptibility screening. SI values. Pin and return must be mapped explicitly."""
from common import *
import subprocess,re,csv
tool=TOOLS/'immunity'
sys.path.insert(0,str(tool))
os.environ['MPLCONFIGDIR']=str(tool/'mpl')
from spicelib import RawRead

def deck(c,base):
    text=(base/c['netlist']).read_text(encoding='utf-8-sig').splitlines()
    rows=[s.strip() for s in text[1:] if s.strip() and not s.lstrip().startswith('*')]
    must(rows and rows[-1].lower()=='.end','需要标题、已展开的电路与 .end')
    for s in rows[:-1]:
        if s.startswith('.'):
            must(s.split()[0].lower() in ['.subckt','.ends','.model','.param','.func','.global','.temp','.ic','.nodeset','.options'],'请先展开模型，移除用户控制命令和额外分析')
        must(s.isascii() and not re.search(r'[\\`;!$]|__em|file\s*=',s,re.I),'电路包含不支持的内容或保留前缀 __em')
    p,r=(str(c[k]).lower() for k in ['pin','return'])
    nodes={q.lower() for s in rows[:-1] if not s.startswith(('.','+')) for q in s.split()[1:3]}
    must(p!=r and all(re.fullmatch(r'[a-z0-9_./:+-]+',q) and q in nodes for q in (p,r)),'注入和返回节点必须已存在且不同')
    return rows[:-1],p,r
def probes(c):
    a=c['probes']
    must(1<=len(a)<=16 and len(set(a))==len(a) and all(re.fullmatch(r'(?:v\([a-z0-9_./:+-]+(?:,[a-z0-9_./:+-]+)?\)|i\(v[a-z0-9_./:+-]+\))',s) for s in a),'探针须用小写 v(node) 或 i(vsense)')
    must(set(c.get('limits',{}))<=set(a),'限值未对应探针')
    return list(a)
def simulate(path,rows,source,analysis,vec):
    path.mkdir(parents=True,exist_ok=True)
    # Keep original nodal voltages and form differential readings after import.
    read=[]
    for q in vec:
        for k in ([f'v({x})' for x in q[2:-1].split(',') if x!='0'] if q.startswith('v(') else [q]):
            if k not in read:read.append(k)
    data=['EMC screening']+rows+source+['.control','set noaskquit','set filetype=binary','save '+' '.join(read),analysis,'write result.raw '+' '.join(read),'quit','.endc','.end']
    (path/'run.cir').write_text('\n'.join(data)+'\n',encoding='ascii')
    lib=TOOLS/'ngspice/Library';env=dict(os.environ,SPICE_SCRIPTS=str(lib/'share/ngspice/scripts'),SPICE_LIB_DIR=str(lib/'share/ngspice'))
    with (path/'solver.log').open('wb') as fp:
        p=subprocess.run([lib/'bin/ngspice_con.exe','-n','-b','run.cir'],cwd=path,env=env,stdout=fp,stderr=subprocess.STDOUT,timeout=240)
    log=(path/'solver.log').read_text(encoding='utf8',errors='replace')
    must(p.returncode==0 and (path/'result.raw').is_file() and not re.search('(?im)^\\s*(?:fatal|error[: ])|timestep too small|simulation aborted|singular matrix|no such vector|doAnalyses:|no such device',log),'求解失败，检查 '+path.name+'/solver.log')
    raw=RawRead(str(path/'result.raw'),dialect='ngspice')
    must(raw.get_trace_names()[0] in ('time','frequency'),'波形坐标轴无效')
    t=np.real(raw.get_trace(0).get_wave());must(len(t)>=4 and np.isfinite(t).all() and np.all(np.diff(t)>0),'时间轴或频率轴无效')
    d={v:np.asarray(raw.get_trace(v).get_wave()) for v in read}
    result={}
    for v in vec:
        if v.startswith('v('):
            a,b=(v[2:-1]+',0').split(',')[:2]
            result[v]=d.get(f'v({a})',np.zeros_like(t))-d.get(f'v({b})',np.zeros_like(t))
        else:result[v]=d[v]
        must(np.isfinite(result[v]).all(),'探针非有限值')
    return t,result,[s[:200] for s in log.splitlines() if 'warning' in s.lower()][:6]

def table(path,x,values,label):
    with path.open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f);w.writerow([label,*values]);w.writerows(zip(x,*values.values()))

def rf(c,base,out):
    rows,p,r=deck(c,base);vec=probes(c)
    must(not any(re.search(r'\sac\s',line,re.I) for line in rows),'请先关掉网表中其他 AC 激励以隔离传导抗扰源')
    low=positive(c['start_Hz']);high=positive(c['stop_Hz']);n=int(c['points'])
    must(high>low and 5<=n<=20001,'频率范围或点数无效')
    R=positive(c['source_ohm']);level=positive(c['open_V_rms'])
    src=[f'V__emsrc __emsrc {r} dc 0 ac {level}',f'R__emrf __emsrc __emc {R}',f'C__emrf __emc {p} {positive(c["coupling_F"])}']
    f,d,notes=simulate(out,rows,src,f'ac lin {n} {low} {high}',vec)
    must(len(f)==n and np.isclose(f[-1],high),'扫频未覆盖目标区间')
    table(out/'rf.csv',f,{k:abs(v) for k,v in d.items()},'Hz')
    series=[];results=[]
    for v in vec:
        y=abs(d[v]);j=int(y.argmax());lim=c.get('limits',{}).get(v)
        results.append(dict(probe=v,peak=float(y[j]),Hz=float(f[j]),limit=lim,exceeded=lim is not None and bool(y[j]>positive(lim))))
        series.append((f/1e6,y,v+(' / V RMS' if v.startswith('v') else ' / A RMS')))
    chart(out/'rf.png','射频传导抗扰度 · 工作点小信号扫描',series,'MHz')
    notes.append('按开路有效值、指定源阻抗和耦合电容扫频。未模拟 AM 解调、软件误动作或标准 CDN 校准。')
    if len(c.get('limits',{}))<len(vec):notes.append('部分探针缺少限值。')
    return dict(results=results,points=n,over_budget=any(x['exceeded'] for x in results),warnings=notes)

def pwl(name,a,b,t,y):
    must(len(t)==len(y) and np.all(np.diff(t)>0) and np.isfinite(y).all(),'波形时间必须递增')
    values=[f'{x:.14g} {z:.12g}' for x,z in zip(t,y)]
    return [f'{name} {a} {b} PWL(']+['+ '+' '.join(values[i:i+6]) for i in range(0,len(t),6)]+['+ )']
def pulse(kind,c,p,r,sign,scale):
    level=positive(c['level_V'])*sign
    if kind=='esd':
        # Piecewise contact-current approximation, peak and tail landmarks per kV.
        ns=np.array([0,1,2,5,10,20,30.1,60.1,90,130,200,300.])
        y=[0,3.75,3.2,2.15,2.45,2.30,2.,1.,.5,.2,.05,0.]
        x=np.unique(np.r_[ns,np.linspace(0,4,81*scale),np.linspace(4,300,601*scale)])
        t=np.r_[0.,(5+x)*1e-9];v=np.r_[0.,np.interp(x,ns,y)*level/1000]
        return pwl('I__emin',r,'__emout',t,v),4.5e-7,4e-10/scale,t,v
    if kind=='eft':
        hz=positive(c['rate_Hz']);count=int(c['pulses']);bursts=int(c['bursts']);period=positive(c['burst_period_s'])
        must(1<=count<=150 and 1<=bursts<=6 and count*bursts<=450 and 1000<=hz<=1e6 and period>=count/hz,'EFT 脉冲数、周期或速率超出范围')
        ns=np.array([0.,6.25,53.125,120.,250.,400.])
        x=np.unique(np.r_[ns,np.linspace(0,10,42*scale),np.linspace(10,160,61*scale),np.linspace(160,400,21*scale)])
        vals=level*np.interp(x,ns,[0,1,.5,.15,.02,0])
        offsets=[1e-7+k*period+i/hz for k in range(bursts) for i in range(count)]
        t=np.r_[0.,np.concatenate([o+x*1e-9 for o in offsets])];v=np.r_[0.,np.tile(vals,len(offsets))]
        must(np.all(np.diff(t)>1e-16),'时标冲突')
        src=pwl('V__emsrc','__emsrc',r,t,v)+[f'R__emsrc __emsrc __emout {positive(c["source_ohm"])}']
        return src,t[-1]+positive(c.get('tail_s',1/hz)),min(1/hz/8,1e-5)/scale,t,v
    must(kind=='surge','无效波形')
    x=np.linspace(0,400,20001*scale);v=level*(np.exp(-.01465910868109*x)-np.exp(-2.46892665318*x))/.964085686592
    t=np.r_[0.,(1.+x)*1e-6];v=np.r_[0.,v]
    # Passive series R0 + (R1 || C1) + (R2 || L2). Parameters fit both OC and SC.
    extra=float(c['additional_ohm']);must(math.isfinite(extra) and extra>=0,'附加耦合阻抗无效')
    src=pwl('V__emsrc','__emsrc',r,t,v)+[f'R__em0 __emsrc __ema {.659907062916+extra}',
         'R__em1 __ema __emb 10.97687329','C__em1 __ema __emb 6.214608637u',
         'R__em2 __emb __emout 25.43673569','L__em2 __emb __emout 10.302750656u']
    return src,4.2e-4,4e-8/scale,t,v

def run_pulses(kind,c,base,out):
    rows,p,r=deck(c,base);vec=probes(c);pol=c.get('polarities',[1,-1])
    must(pol and len(set(pol))==len(pol) and all(x in [1,-1] for x in pol),'极性须为 +1 或 -1')
    notes=[];records=[];energy=c.get('energy',[])
    for item in energy:must(item['voltage'] in vec and item['voltage'].startswith('v(') and item['current'] in vec and item['current'].startswith('i('),'能量探针须成对')
    for sign in pol:
        folder='positive' if sign==1 else 'negative';path=out/folder
        src,stop,step,x,y=pulse(kind,c,p,r,sign,2 if c.get('refine') else 1)
        step=min(positive(c.get('max_step_s',step)),step)
        stop=max(stop,positive(c.get('stop_s',stop)))
        must(stop/step<=1800000,'步长和总时长超出资源预算')
        src.append(f'V__emsense __emout {p} 0')
        t,d,warn=simulate(path,rows,src,f'tran {step} {stop} 0 {step}',vec+['i(v__emsense)'])
        must(t[-1]>=stop*.99999,'时间截断');notes.extend(warn)
        table(path/'wave.csv',t,d,'time_s');table(path/'source.csv',x,{'A' if kind=='esd' else 'V':y},'time_s')
        summary=[];energy_rows=[];series=[]
        # For fast bursts plot the first edge, retain all burst samples in CSV.
        end=5e-7 if kind=='eft' else stop;sel=t<=end
        factor,unit=(1e6,'µs') if kind=='surge' else (1e9,'ns')
        for name,z in d.items():
            lim=c.get('limits',{}).get(name,{})
            low=lim.get('min');high=lim.get('max')
            if low is not None:must(math.isfinite(low),'限值无效')
            if high is not None:must(math.isfinite(high),'限值无效')
            must(low is None or high is None or high>=low,'上下限颠倒')
            exceed=bool((low is not None and z.min()<low) or (high is not None and z.max()>high))
            summary.append(dict(probe=name,unit='V' if name.startswith('v') else 'A',minimum=float(z.min()),maximum=float(z.max()),peak_s=float(t[np.abs(z).argmax()]),limits=lim,exceeded=exceed))
            series.append((t[sel]*factor,z[sel],name+(' / V' if name.startswith('v') else ' / A')))
        for item in energy:
            power=d[item['voltage']]*d[item['current']]
            e=float(np.trapezoid(np.maximum(0,power),t));lim=item.get('limit_J')
            energy_rows.append(dict(part=item['part'],positive_J=e,net_J=float(np.trapezoid(power,t)),peak_W=float(power.max()),limit_J=lim,exceeded=lim is not None and e>positive(lim)))
        chart(path/'stress.png',kind.upper()+('  正极性' if sign>0 else '  负极性')+(' · 首脉冲' if kind=='eft' else ''),series,unit)
        records.append(dict(folder=folder,polarity=sign,probes=summary,energy=energy_rows,samples=len(t),duration_s=float(t[-1]),exceeded=any(i['exceeded'] for i in summary+energy_rows)))
    if any(not c.get('limits',{}).get(v) for v in vec):notes.append('部分测点无判据，仅给出数值。')
    notes.append({'esd':'接触放电电流波形近似。未模拟空气击穿、间接放电和放电枪空间耦合。',
        'surge':'组合波等效电路。需核实源阻抗、耦合路径、相位、器件脉冲耐量及热恢复。',
        'eft':f'每群 {c.get("pulses")} 个脉冲，共 {c.get("bursts")} 群。图示首脉冲，统计覆盖完整配置窗口。短序列不能代替规定试验时长。'}[kind])
    return dict(cases=records,over_budget=any(v['exceeded'] for v in records),warnings=list(dict.fromkeys(notes)))
