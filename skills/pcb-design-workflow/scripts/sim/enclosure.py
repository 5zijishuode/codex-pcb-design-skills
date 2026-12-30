"""Rectilinear equipment enclosure with NIST FDS LES, buoyancy and imposed heat flux."""
from common import *
import subprocess,csv
def solve(c,out,passive):
    size=np.array(c['size_mm'],float)*.001;h=positive(c['cell_mm'])*.001
    def snap(p):
        r=np.asarray(p,dtype=float)/h
        must(np.isfinite(r).all() and np.max(abs(r-r.round()))<1e-6,'几何边界须与网格对齐')
        return r.round().astype(int)
    dims=snap(size);must(size.shape==(3,) and min(dims)>=6 and math.prod(map(int,dims))<=2000000,'检查网格，最多 200 万个单元')
    solid=np.zeros(tuple(dims),bool)
    sec=positive(c['stop_s']);avg=float(c['average_from_s'])
    must(0<=avg<sec,'average_from_s')
    amb=float(c['ambient_C']);g=float(c.get('gravity_m_s2',9.81))
    must(-50<amb<100 and 0<=g<=20 and (not passive or g>0),'环境或重力无效')
    mode=c.get('turbulence','WALE');must(mode in ['WALE','DEARDORFF','VREMAN'],'未支持的亚格子模型')
    fmt=lambda a:','.join('%.12g'%v for v in a)
    def xb(x):return fmt(x.flatten()*h)
    lines=["&HEAD CHID='case',TITLE='Electronics cooling' /",
           f"&MESH IJK={fmt(dims)},XB={xb(np.stack((np.zeros(3),dims),axis=1))} /",
           f"&TIME T_END={sec} /",f"&MISC TMPA={amb},GVEC=0.,0.,{-g},TURBULENCE_MODEL='{mode}',SIMULATION_MODE='LES' /",
           "&RADI RADIATION=F /",f"&DUMP DT_DEVC={sec/400},DT_SLCF={sec/40} /",
           "&SURF ID='wall',ADIABATIC=T,DEFAULT=T /"]
    def bounds(obj,vent=False):
        b=snap(np.asarray(obj['xb_mm'],float).reshape(3,2)*.001)
        w=b[:,1]-b[:,0]
        must((b[:,0]>=0).all() and (b[:,1]<=dims).all() and (w>=0).all() and (w==0).sum()==int(vent),'箱内尺寸或通风口无效')
        return b
    def cells(b):return tuple(slice(*v) for v in b)
    heats=[];total=0.;names={}
    for i,obj in enumerate(c['blocks']):
        b=bounds(obj);mask=solid[cells(b)]
        must(not mask.any(),'实体重叠')
        mask[:]=True
        w=float(obj.get('W',0));must(math.isfinite(w) and w>=0,'发热量无效')
        faces=['wall']*6
        if w:
            j=['-x','+x','-y','+y','-z','+z'].index(obj['face'])
            ax=j//2;side=j%2;face=b.copy();face[ax]=b[ax,side]+np.array([side-1,side])
            must(face[ax,0]>=0 and face[ax,1]<=dims[ax],'发热面贴住机箱')
            area=float(np.prod(np.delete((b[:,1]-b[:,0])*h,ax)))
            name=f'h{i}';faces[j]=name;flux=w/area/1000
            lines.append(f"&SURF ID='{name}',CONVECTIVE_HEAT_FLUX={flux} /")
            pt=(b.sum(axis=1)//2+.5)*h;pt[ax]=b[ax,side]*h
            sensor=f'H{i}';names[sensor]=str(obj['name'])
            heats.append((face,f"&DEVC ID='{sensor}',XYZ={fmt(pt)},IOR={(ax+1)*(2*side-1)},QUANTITY='WALL TEMPERATURE' /"))
            total+=w
        lines.append(f"&OBST XB={xb(b)},SURF_ID6="+','.join("'"+a+"'" for a in faces)+" /")
    for face,line in heats:
        must(not solid[cells(face)].any(),'发热面被遮挡，需拆分有效面积')
        lines.append(line)
    used=set();flows=[];supply=0.;openings=0
    for i,obj in enumerate(c['vents']):
        b=bounds(obj,True);axis=int(np.flatnonzero(b[:,0]==b[:,1])[0]);p=b[axis,0]
        must(p in [0,dims[axis]],'通风口必须在外壁上')
        vf=b.copy();vf[axis]=[0,1] if p==0 else [p-1,p]
        must(not solid[cells(vf)].any(),'通风口被遮挡')
        for a,at,prior in used:
            if a==axis and at==p:
                r=np.array(prior).reshape(3,2)
                must(np.any(np.delete(np.minimum(b[:,1],r[:,1])-np.maximum(b[:,0],r[:,0]),axis)<=0),'通风口重叠')
        used.add((axis,p,tuple(b.flatten())))
        surf='OPEN';speed=float(obj.get('inlet_m_s',0))
        must(0<=speed<=50 and not(passive and speed),'自然对流不允许送风')
        if speed:
            surf='fan'+str(i)
            lines.append(f"&SURF ID='{surf}',VEL={-speed},TAU_V=0.,TMP_FRONT={amb} /")
            supply+=speed*float(np.prod(np.delete((b[:,1]-b[:,0])*h,axis)))
        else:openings+=1
        lines.append(f"&VENT XB={xb(b)},SURF_ID='{surf}' /")
        lines.append(f"&DEVC ID='M{i}',XB={xb(b)},QUANTITY='MASS FLUX WALL',SPATIAL_STATISTIC='SURFACE INTEGRAL' /")
        flows.append(-1)
    must(openings>0 and (passive or supply>0),'需要被动开口，强迫通风还需进风口')
    sensors=c['sensors'];must(1<=len(sensors)<=100,'至少需要一个空气测点')
    for i,s in enumerate(sensors):
        x=np.asarray(s['xyz_mm'],float)*.001
        must(x.shape==(3,) and np.all((x>0)&(x<size)) and not solid[tuple(np.floor(x/h).astype(int))],'测点在实体内或越界')
        must(np.min(abs(x/h-np.round(x/h)))>1e-6,'测点不能在网格面上，建议取单元中心')
        names['T'+str(i)]=str(s['name'])
        for k,q in [('T','TEMPERATURE'),('U','VELOCITY'),('Z','W-VELOCITY')]:
            lines.append(f"&DEVC ID='{k}{i}',XYZ={fmt(x)},QUANTITY='{q}' /")
    for j,a in enumerate('XYZ'):lines.append(f"&SLCF PB{a}={size[j]/2},QUANTITY='TEMPERATURE',VECTOR=T /")
    lines.append('&TAIL /')
    (out/'case.fds').write_text('\n'.join(lines)+'\n',encoding='ascii')
    save(out/'mapping.json',names)
    bin=TOOLS/'FDS/firemodels/FDS6/bin'
    env=dict(os.environ,OMP_NUM_THREADS='2',I_MPI_ROOT=str(bin/'mpi'),PATH=str(bin)+';'+str(bin/'mpi')+';'+os.environ['PATH'])
    with (out/'solver.log').open('wb') as log:
        p=subprocess.run([bin/'fds_openmp.exe','case.fds'],cwd=out,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=min(1800,positive(c.get('timeout_s',600))))
    log=(out/'solver.log').read_text(encoding='utf8',errors='replace')
    must(p.returncode==0 and 'FDS completed successfully' in log,'FDS 未完成，请查 solver.log')
    with (out/'case_devc.csv').open() as f:
        reader=csv.reader(f);next(reader);head=[v.strip() for v in next(reader)]
        data=np.asarray(list(reader),float)
    must(len(data)>5 and np.isfinite(data).all() and np.all(abs(data)<1e25),'无有效测点序列')
    col=dict(zip(head,data.T));t=col['Time'];must(abs(t[-1]-sec)<sec*1e-5 and (np.diff(t)>0).all() and sum(t>=avg)>=5,'有效时间采样不足')
    def mean(y,a=avg,b=sec):
        times=np.r_[a,t[(t>a)&(t<b)],b]
        return float(np.trapezoid(np.interp(times,t,y),times)/(b-a))
    samples=[];drift=[];temps=[];vel=[];skew=[]
    for i,s in enumerate(sensors):
        u=col[f'U{i}'];v=col[f'Z{i}'];temp=col[f'T{i}'];mid=(avg+sec)/2
        drift.append(abs(mean(temp,avg,mid)-mean(temp,mid,sec)))
        skew.append(abs(mean(u,avg,mid)-mean(u,mid,sec)))
        samples.append(dict(name=s['name'],mean_C=mean(temp),peak_C=float(temp.max()),speed_m_s=mean(u),rms_fluctuation_m_s=mean((u-mean(u))**2)**.5,upper_face_vertical_m_s=mean(v)))
        temps.append(temp);vel.append(u)
    walls=[dict(name=name,mean_C=mean(col[k]),peak_C=float(col[k].max())) for k,name in names.items() if k.startswith('H')]
    mass=[float(sign)*mean(col[f'M{i}']) for i,sign in enumerate(flows)]
    must(not supply or -min(mass)>0,'未检测到送风质量流量')
    ratio=abs(sum(mass))/max(sum(map(abs,mass)),1e-12)
    series=[(t,np.array(temps),'空气温度  /  °C'),(t,np.array(vel),'流速  /  m/s')]
    if walls:series.append((t,np.array([col[k] for k in names if k.startswith('H')]),'受热表面中心温度  /  °C'))
    chart(out/'case.png','自然对流' if passive else '强迫通风  ·  三维大涡模拟',series,'时间  /  s')
    notes=['瞬态 LES 使用规定热通量与绝热实体，表面温度不代表结温。请检查网格、统计时长和实测风量。']
    if max(drift)>.2 or max(skew)>.05:notes.append('前后半统计窗差异明显，需延长计算。')
    if ratio>.05:notes.append('各开口平均质量流量未平衡，检查箱内蓄积和统计时间。')
    notes.extend(v.strip()[:180] for v in log.splitlines() if 'WARNING' in v.upper())
    return dict(model=mode,grid=dims.tolist(),passive=passive,air=samples,walls=walls,input_W=total,supply_m3_s=supply,mean_outward_kg_s=mass,mass_imbalance=ratio,window_delta_C=max(drift),window_delta_m_s=max(skew),warnings=notes)
def run(c,base,out):return solve(c,out,False)
