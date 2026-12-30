"""Multi-excitation openEMS power-wave extraction. Independent Gaussian sub-bands."""
from common import *
import em3d,subprocess
def setup(c,base,out):
    m=em3d.run(dict(c,solve=False),base,out)
    must(not any('相交' in note for note in m['warnings']),'网络铜接触，先核对 DRC')
    must(0<m['ports']<=8 and math.prod(m['mesh'])<=3000000,'需要 1 至 8 个端口，网格点至多 300 万')
    model=json.loads((out/'geometry.json').read_text(encoding='utf8'))
    bd=c.get('boundary','PML_8');must(bd in ('PML_8','MUR'),'boundary')
    must(model['padding']>=model['cell']*(12 if bd=='PML_8' else 5),'空气盒太小，增加 padding_mm')
    warnings=[w for w in m['warnings'] if '孔壁' in w]
    if bd=='MUR':warnings.append('使用一阶吸收边界，建议对照 PML。')
    if model['padding']*1e-3<299792458/model['frequency']/4:warnings.append('空气盒小于最高频率自由空间波长的四分之一，请增大空气盒做敏感性复核。')
    warnings.append('PEC 薄铜与固定频点介质电导近似。需复核端口校准、材料频散和网格收敛。')
    return model,warnings
def bands(freq,upper):
    # Split into excited bands of at most 2.5:1. Do not extrapolate DC.
    todo=list(range(len(freq)));result=[]
    while todo:
        high=upper if not result and freq[todo[-1]]>=.5*upper else float(freq[todo[-1]])
        low=.4*high
        ids=[i for i in todo if freq[i]>=low*(1-1e-12)]
        if not ids:raise ValueError('invalid excitation band')
        low=.4*high
        result.append((np.array(ids),low,high))
        todo=todo[:-len(ids)]
    must(len(result)<=12,'频带跨度过大，请分段')
    return result
def execute(c,out,model,idx,band,frequencies,rad=None,plane=None):
    ids,lo,hi=band;folder=out/(f'band_{ids[0]:04d}_port_{idx+1}' if idx>=0 else f'band_{ids[0]:04d}_plane');folder.mkdir()
    freq=frequencies[ids].tolist()
    step=int(c.get('max_steps',40000));must(1000<=step<=2000000,'max_steps')
    timeout=min(1800,positive(c.get('timeout_s',420)))
    job=dict(f0=(lo+hi)/2,fc=(hi-lo)/2,active=idx,steps=step,boundary=c.get('boundary','PML_8'),timeout=timeout,freq=freq)
    if plane is not None:job['plane']=plane
    if rad is not None:job['radiation']=dict(freq=freq,angle_step_deg=rad,distance_m=1.)
    save(folder/'job.json',job);save(folder/'geometry.json',model)
    print('openEMS',folder.name,flush=True)
    with (folder/'worker.log').open('wb') as log:
        p=subprocess.run([sys.executable,Path(__file__).with_name('csx_worker.py')],cwd=folder,stdout=log,stderr=subprocess.STDOUT,timeout=timeout+100)
    must(p.returncode==0,'场求解或衰减未通过，请检查 '+folder.name+'/worker.log 和 solve.log')
    with np.load(folder/'waves.npz') as data:
        a=data['a'].T;b=data['b'].T
        must(np.allclose(data['f'],freq),'频轴不符')
    return a,b,folder
def run(c,base,out):
    import skrf as rf
    model,notes=setup(c,base,out);n=len(model['ports'])
    z=positive(model['ports'][0]['ohm']);must(all(p['ohm']==z for p in model['ports']),'Touchstone 1.0 需要相同端口阻抗')
    low=positive(c['start_Hz']);high=model['frequency'];k=int(c['points'])
    must(4<=k<=10001 and low<high,'频率范围或点数不正确')
    f=np.linspace(low,high,k);A=np.zeros((k,n,n),complex);B=np.zeros_like(A)
    groups=bands(f,high)
    for group in groups:
        ids=group[0]
        for j in range(n):
            a,b,_=execute(c,out,model,j,group,f)
            A[ids,:,j]=a;B[ids,:,j]=b
    cond=float(np.linalg.cond(A).max());must(cond<1e4,'入射波矩阵病态')
    S=np.linalg.solve(A.swapaxes(1,2),B.swapaxes(1,2)).swapaxes(1,2)
    must(np.isfinite(S).all(),'无效 S 参数')
    singular=float(np.max(np.linalg.svd(S,compute_uv=False)))
    asym=float(np.abs(S-S.swapaxes(1,2)).max())
    if singular>1.001:notes.append('采样点存在非无源结果，禁止直接用于通道签核。')
    if asym>.02:notes.append('互易性误差较大，需要检查端口和网格。')
    nt=rf.Network(f=f,s=S,z0=z,name='pcb')
    nt.write_touchstone('pcb',dir=str(out),form='ri')
    name=f'pcb.s{n}p';back=rf.Network(str(out/name))
    must(np.allclose(back.f,f) and np.allclose(back.s,S) and np.allclose(back.z0,z),'Touchstone 回读失败')
    db=20*np.log10(np.maximum(1e-15,abs(S)))
    chart(out/'network.png','逐端口激励  ·  S 参数',[(f/1e9,db[:,i,0],f'S{i+1}1  /  dB') for i in range(n)],'频率  /  GHz')
    np.savetxt(out/'network.csv',np.c_[f,db.reshape(k,-1)],header='Hz,'+','.join(f'S{i+1}{j+1}_dB' for i in range(n) for j in range(n)),comments='',delimiter=',')
    return dict(ports=n,ohm=z,points=k,start_Hz=low,end_Hz=high,bands=len(groups),file=name,condition=cond,peak_sigma=singular,reciprocity_error=asym,passive_sampled=singular<=1.001,warnings=notes)
