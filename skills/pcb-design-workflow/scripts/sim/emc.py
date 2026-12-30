"""Free-space radiated emissions screening, peak over a sampled angular grid."""
from common import *
from sparams import setup,bands,execute
def run(c,base,out):
    m,notes=setup(c,base,out);p=int(c['drive_port'])-1
    must(0<=p<len(m['ports']),'端口号从 1 开始')
    f=np.asarray(c['frequencies_Hz'],float);levels=np.asarray(c['incident_dBm'],float)
    must(1<=len(f)<=32 and f.ndim==1 and f[0]>0 and f[-1]<=m['frequency'] and (np.diff(f)>0).all(),'辐射频率需递增且在频段内')
    must(levels.shape==f.shape and np.all(abs(levels)<300),'逐频点指定入射功率 dBm')
    r=positive(c['distance_m']);step=int(c['angle_step_deg']);must(step in [2,3,5,6,9,10,15,18,30],'角度步长不支持')
    x,y,X,Y=m['bounds'];diam=math.sqrt((x-X)**2+(y-Y)**2+min(m['z'])**2)*.001
    must(r>max(2*diam**2*f[-1]/299792458,2*299792458/f[0]),'指定距离未达到本模型的远场要求')
    rows=[];allpoints=[];cuts=[]
    for group in bands(f,m['frequency']):
        ids=group[0];a,b,folder=execute(c,out,m,p,group,f,step)
        with np.load(folder/'radiation.npz') as z:
            theta=z['theta'];phi=z['phi']
            for i,j in enumerate(ids):
                E=z['E'][i];P=z['P'][i];rad=z['Prad'][i];pin=z['pinc'][i]
                must(E.shape==(len(theta),len(phi)) and rad>0 and pin>0 and np.isfinite(E).all(),'辐射场无效')
                integral=np.sum(P*np.sin(np.deg2rad(theta))[:,None])*math.radians(step)**2
                error=abs(integral/rad-1)
                # openEMS returns peak phasors at 1 m. Scale by incident average power.
                normalized=E*np.sqrt(10**((levels[j]-30)/10)/(2*pin))/r
                db=20*np.log10(np.maximum(normalized,1e-24)*1e6)
                u,v=np.unravel_index(np.argmax(db),db.shape)
                peak=float(db[u,v]);cuts.append(np.max(db,axis=1))
                rows.append(dict(Hz=f[j],peak_dBuV_m=peak,theta_deg=theta[u],phi_deg=phi[v],radiated_fraction=rad/pin,angular_integral_error=error))
                tt,pp=np.meshgrid(theta,phi,indexing='ij')
                allpoints.append(np.c_[np.full(db.size,f[j]),tt.ravel(),pp.ravel(),db.ravel()])
    rows.sort(key=lambda v:v['Hz'])
    np.savetxt(out/'farfield.csv',np.vstack(allpoints),header='Hz,theta_deg,phi_deg,E_rms_dBuV_m',delimiter=',',comments='')
    worst=max(row['angular_integral_error'] for row in rows)
    must(worst<.25 and max(v['radiated_fraction'] for v in rows)<1.05,'辐射功率一致性检查失败，请细化网格、增大空气盒并复核端口')
    notes.append('离散正弦、单端口、自由空间总场 RMS。未模拟标准场地、接收机检波或线缆。')
    if worst>.05:notes.append('方向积分与近场面辐射功率相差超过 5%，需要加密复验。')
    series=[(theta,np.array(cuts),'每个 θ 上遍历 φ 的最大场强  /  dBµV/m')]
    if len(f)>1:series.insert(0,(f/1e9,np.array([x['peak_dBuV_m'] for x in rows]),'采样角度最大场强  /  dBµV/m   ·   横轴 GHz'))
    chart(out/'field.png','辐射发射筛查   /   距离 '+str(r)+' m',series,'末图横轴 θ  /  °')
    return dict(distance_m=r,drive_port=p+1,points=rows,worst_integral_error=worst,warnings=notes)
