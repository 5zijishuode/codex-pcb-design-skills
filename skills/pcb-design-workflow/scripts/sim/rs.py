"""Board-only radiated susceptibility using an empty-cell plane wave reference."""
from common import *
from sparams import setup,execute,bands
def run(c,base,out):
    m,notes=setup(c,base,out)
    empty=dict(m,layers=[],dielectrics=[],holes=[])
    E=positive(c['field_V_m_rms']);start=positive(c['start_Hz']);n=int(c['points'])
    must(4<=n<=3001 and start<m['frequency'] and 1<=len(c['incidence'])<=12,'频率或入射工况无效')
    freq=np.linspace(start,m['frequency'],n)
    results=[];series=[];exceed=False
    limits=c.get('limits_V_rms',{})
    must(all(k in [str(i+1) for i in range(len(m['ports']))] and positive(v) for k,v in limits.items()),'端口限值错误')
    if not limits:notes.append('未提供各端口允许的射频电压，仅报告响应。')
    for j,scenario in enumerate(c['incidence']):
        direction=scenario['direction'];polar=scenario['polarization']
        must(direction in ('+x','+y','+z','-x','-y','-z') and polar in ('x','y','z') and polar!=direction[1],'电场极化必须垂直传播方向')
        k=[0]*3;e=k.copy();k['xyz'.index(direction[1])]=1 if direction[0]=='+' else -1;e['xyz'.index(polar)]=1
        V=np.zeros((n,len(m['ports'])));ref=np.zeros(n)
        for label in ('reference','pcb'):(out/f'angle{j+1}_{label}').mkdir()
        for group in bands(freq,m['frequency']):
            ids=group[0]
            a,b,_=execute(c,out/f'angle{j+1}_reference',empty,-1,group,freq,plane=dict(k=k,e=e,empty=True))
            ref[ids]=abs(b[:,0]/a[:,0])
            must(np.all((ref[ids]>.8)&(ref[ids]<1.2)),'空场幅值偏差大于 20%，检查网格和边界')
            a,b,_=execute(c,out/f'angle{j+1}_pcb',m,-1,group,freq,plane=dict(k=k,e=e,empty=False))
            V[ids]=E*np.abs(b/a)/ref[ids,None]
        must(np.isfinite(V).all(),'端口值无效')
        name=direction+' / E'+polar
        np.savetxt(out/f'angle{j+1}.csv',np.c_[freq,ref,V],delimiter=',',header='Hz,empty_transfer,'+','.join(f'port{i+1}_V_rms' for i in range(V.shape[1])),comments='')
        for i,y in enumerate(V.T):
            h=int(np.argmax(y));limit=limits.get(str(i+1))
            flag=limit is not None and y[h]>float(limit);exceed|=bool(flag)
            results.append(dict(case=name,port=i+1,V_rms=float(y[h]),Hz=freq[h],limit_V_rms=limit,exceeded=bool(flag),empty_error=float(np.max(abs(ref-1)))))
            if len(series)<12:series.append((freq/1e6,y*1000,name+f' · 端口 {i+1}  /  mV RMS'))
    chart(out/'rf.png','射频辐射抗扰度 · 平面波感应',series,'MHz')
    notes.append('均匀平面波、线性无源 PCB 和电阻端接。空场只核对中心测点，未含线束、外壳、调制及功能判据。')
    return dict(results=results,field_V_m_rms=E,over_budget=exceed,warnings=notes)
