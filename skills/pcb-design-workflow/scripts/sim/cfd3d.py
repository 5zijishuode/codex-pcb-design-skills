"""Laminar periodic duct. D3Q19 BGK, Guo force, halfway bounce-back, steady conjugate heat."""
from common import *
lib=TOOLS/'cfd'
sys.path.insert(0,str(lib))
os.environ.update(PYSTENCILS_CONFIG=str(lib/'pystencils-local.json'),PYSTENCILS_CACHE_DIR=str(lib/'cache'),NUMBA_NUM_THREADS='2')
from numba import njit
from lbmpy.stencils import LBStencil
from lbmpy.enums import Stencil
from lbmpy.methods import create_srt
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve

@njit
def evolve(e,w,inv,neighbors,g,om,steps,tol):
    n=len(neighbors)
    f=np.empty((n,19));new=np.empty_like(f);v=np.zeros((n,3));err=1.
    for i in range(n):f[i,:]=w
    for it in range(1,steps+1):
        diff=0.;norm=0.;peak=0.
        for i in range(n):
            r=0.;x=0.;y=0.;z=0.
            for q in range(19):
                a=f[i,q];r+=a;x+=a*e[q,0];y+=a*e[q,1];z+=a*e[q,2]
            x=x/r+.5*g;y/=r;z/=r
            u=x*x+y*y+z*z
            peak=max(peak,u)
            if not (.92<r<1.08 and u<.00333):raise ValueError("密度或马赫数越界，请减小压差或细化网格")
            if it%50==0:
                diff+=(x-v[i,0])**2+(y-v[i,1])**2+(z-v[i,2])**2;norm+=u
                v[i,0]=x;v[i,1]=y;v[i,2]=z
            for q in range(19):
                dot=e[q,0]*x+e[q,1]*y+e[q,2]*z
                eq=r*w[q]*(1+3*dot+4.5*dot*dot-1.5*u)
                force=(1-.5*om)*w[q]*r*g*(3*(e[q,0]-x)+9*dot*e[q,0])
                post=f[i,q]+om*(eq-f[i,q])+force
                j=neighbors[i,q]
                if j<0:new[i,inv[q]]=post
                else:new[j,q]=post
        f,new=new,f
        if it%50==0:
            err=(diff/max(norm,1e-30))**.5
            if err<tol:return v,it,err
    raise ValueError('流动未收敛，最后相对变化 '+str(err))

def flow(air,h,nu,rho,grad,steps,tol,slit=False,relax=.05):
    st=LBStencil(Stencil.D3Q19)
    e=np.array(list(st),dtype=np.int64)
    weights=np.array([float(v) for v in create_srt(st,1).weights])
    inv=np.array([list(st).index(tuple(-v)) for v in e])
    ids=np.full(air.shape,-1,dtype=int);ids[air]=np.arange(air.sum())
    i,j,k=np.where(air);nx,ny,nz=ids.shape
    nb=[]
    for a,b,c in e:
        ok=(k+c>=0)&(k+c<nz)
        if not slit:ok&=(j+b>=0)&(j+b<ny)
        nb.append(np.where(ok,ids[(i+a)%nx,(j+b)%ny,(k+c)%nz],-1))
    must(.01<=relax<=.12,"lattice_nu 范围为 0.01 至 0.12")
    dt=relax*h*h/nu
    v,it,err=evolve(e,weights,inv,np.ascontiguousarray(np.array(nb).T),grad/rho*dt**2/h,1/(.5+3*relax),steps,tol)
    field=np.zeros(air.shape+(3,));field[air]=v*h/dt
    return field,dict(iterations=it,relative_change=float(err),peak_Mach=float(np.linalg.norm(v,axis=1).max()*math.sqrt(3)))

def run(c,base,out):
    h=positive(c['cell_mm'])*.001
    def cells(x):
        r=float(x)*.001/h
        must(abs(r-round(r))<1e-5,'边界需要对齐体素，请调整 cell_mm 或几何')
        return round(r)
    size=c['board_mm']
    nx,ny,b=map(cells,size);nz=b+cells(c['air_height_mm'])
    must(nx>=5 and ny>=4 and b>=1 and nz-b>=4 and nx*ny*nz<=65000,'检查网格尺寸，最多 65000 个体素')
    shape=(nx,ny,nz);mat=np.zeros(shape,int);mat[:,:,:b]=1
    chips=c['chips'];areas=[]
    must(len({x['ref'] for x in chips})==len(chips),'重复位号')
    for i,ch in enumerate(chips):
        x,y=map(cells,ch['corner_mm']);a,d,z=map(cells,ch['size_mm'])
        must(min(a,d,z)>0 and x>0 and x+a<nx and y>=0 and y+d<=ny and z+b<nz,'芯片越界或封堵风道')
        part=mat[x:x+a,y:y+d,b:b+z];must(not part.any(),'芯片重叠')
        part[:]=2+i;areas.append((x,y,a,d))
    air=mat==0
    rho,nu,cp,ka,kxy,kz,hb,grad=[positive(c[k]) for k in ['rho_kg_m3','nu_m2_s','cp_J_kgK','air_k_W_mK','board_kxy_W_mK','board_kz_W_mK','bottom_h_W_m2K','gradient_Pa_m']]
    amb=float(c['ambient_C']);must(amb>-273.15,'ambient_C')
    v,info=flow(air,h,nu,rho,grad,int(c.get('max_steps',3000)),min(.0005,positive(c.get('tolerance',.0001))),relax=float(c.get('lattice_nu',.05)))
    # Merge package voxels into one case temperature per component.
    ids=np.empty(shape,int);n=int((mat<2).sum());ids[mat<2]=np.arange(n)
    for i in range(len(chips)):ids[mat==2+i]=n+i
    N=n+2*len(chips)
    R=[];C=[];D=[];P=np.zeros(N)
    def add(i,j,x):R.extend(np.ravel(i));C.extend(np.ravel(j));D.extend(np.broadcast_to(x,np.shape(i)).ravel())
    def link(i,j,g):add(i,i,g);add(j,j,g);add(i,j,-g);add(j,i,-g)
    left=[];right=[];flux=[];inlet=[]
    for axis in range(3):
        nxt=np.roll(ids,-1,axis);m2=np.roll(mat,-1,axis)
        valid=ids!=nxt;end=[slice(None)]*3;end[axis]=-1
        valid[tuple(end)]=False
        k=np.choose(np.minimum(mat,2),[ka,kz if axis==2 else kxy,np.inf])
        ok=valid&~((mat*m2>=2)&(mat>0)&(m2>0))
        link(ids[ok],nxt[ok],2*h/(1/k[ok]+1/np.roll(k,-1,axis)[ok]))
        ff=air&(m2==0)
        if axis:ff&=valid
        left.extend(ids[ff]);right.extend(nxt[ff])
        flux.extend(((v[...,axis]+np.roll(v[...,axis],-1,axis))*.5)[ff])
        wrap=np.zeros(shape,bool)
        if axis==0:wrap[-1]=True
        inlet.extend(wrap[ff])
    # Project face velocities onto the divergence-free subspace before heat transport.
    a=np.array(left);d=np.array(right);u=np.array(flux);wrap=np.array(inlet)
    ix=np.arange(len(u))
    B=sp.coo_matrix((np.r_[np.ones(len(u)),-np.ones(len(u))],(np.r_[a,d],np.r_[ix,ix])),shape=(n,len(u))).tocsr()[ids[air][1:]]
    f=u-B.T@spsolve((B@B.T).tocsc(),B@u)
    correction=float(np.linalg.norm(f-u)/np.linalg.norm(u))
    must(correction<.2 and np.all(f[wrap]>0),'端面回流或连续性修正过大，请更改几何或网格')
    src=np.where(f>0,a,d);dst=np.where(f>0,d,a);power=np.abs(f)*h*h*rho*cp
    add(src,src,power);add(dst[~wrap],src[~wrap],-power[~wrap])
    back=ids[:,:,0];gb=h*h/(1/hb+.5*h/kz);add(back,back,gb)
    pboard=float(c.get('board_W',0));must(pboard>=0,'board_W');P[ids[mat==1]]=pboard/(nx*ny*b)
    for i,ch in enumerate(chips):
        J=n+len(chips)+i;x,y,a1,a2=areas[i];foot=ids[x:x+a1,y:y+a2,b-1]
        link(foot,np.full_like(foot,J),1/(positive(ch['r_jb_KW'])*foot.size+.5/(h*kz)))
        link(np.array([n+i]),np.array([J]),1/positive(ch['r_jc_KW']))
        P[J]=positive(ch['W'])
    must(P.sum()>0,'no dissipation')
    A=sp.coo_matrix((D,(R,C)),shape=(N,N)).tocsc()
    T=spsolve(A,P)
    qout=float(power[wrap]@T[src[wrap]]);qback=float(gb*T[back].sum())
    err=abs(qout+qback-P.sum())/P.sum()
    must(err<1e-6 and T.min()>-1e-5,'能量不闭合')
    results=[];notes=[]
    for i,ch in enumerate(chips):
        t=T[n+len(chips)+i];q=(t-T[n+i])/ch['r_jc_KW']
        margin=ch['limit_C']-amb-t if 'limit_C' in ch else None
        if margin is None:notes.append(ch['ref']+' 未给结温限值')
        results.append(dict(ref=ch['ref'],junction_C=t+amb,case_C=T[n+i]+amb,case_W=q,board_W=ch['W']-q,margin_C=margin))
    temp=T[ids]+amb;speed=np.linalg.norm(v,axis=3)
    with (out/'duct.vtk').open('w',encoding='ascii') as fp:
        fp.write(f'# vtk DataFile Version 3.0\nDuct mm\nASCII\nDATASET STRUCTURED_POINTS\nDIMENSIONS {nx} {ny} {nz}\nORIGIN '+('%.7g '%(h*500))*3+'\nSPACING '+('%.7g '%(h*1000))*3+f'\nPOINT_DATA {mat.size}\n')
        for label,field in [('T_C',temp),('material',mat)]:
            fp.write(f'SCALARS {label} double 1\nLOOKUP_TABLE default\n');np.savetxt(fp,field.flatten('F'),fmt='%.8g')
        fp.write('VECTORS velocity_m_s double\n');np.savetxt(fp,v.reshape(-1,3,order='F'),fmt='%.7g')
    j=ny//2
    im=Image.new('RGB',(1200,676),'#f5f8fa');dr=ImageDraw.Draw(im);captions=PlotLabels(im)
    for idx,(name,field,unit) in enumerate([('温度',temp,'°C'),('流速',speed,'m/s')]):
        arr=field[:,j,::-1].T;lo=arr.min();hi=arr.max()
        x=(arr-lo)/max(hi-lo,1e-15)
        rgb=np.stack([np.interp(x,[0,.35,.7,1],col) for col in [[17,12,248,193],[53,164,198,49],[96,170,83,36]]],axis=2).astype('uint8')
        if idx:rgb[mat[:,j,::-1].T!=0]=[55,65,75]
        top=idx*330
        captions.text((38,top+13),f'风道中心剖面   /   {name}    {lo:.4g} 至 {hi:.4g} {unit}    ·    气流向右    ·    高度方向放大或压缩',font=font(24),fill='#193746')
        im.paste(Image.fromarray(rgb).resize((1120,250),Image.Resampling.NEAREST),(40,top+65))
    captions.save(out/'duct.png')
    dh=2*ny*(nz-b)*h/(ny+nz-b)
    reynolds=float(f[wrap].mean()*dh/nu)
    if reynolds>1500:notes.append('水力直径雷诺数偏高，层流假设需要复核。')
    if correction>.05:notes.append('面通量修正超过 5%，需细化网格。')
    if nz-b<10 or b<2 or any(cells(ch['size_mm'][2])<3 for ch in chips):notes.append('网格较粗，请减半体素尺寸复算并比较结温。')
    return dict(**info,Re_Dh=reynolds,grid=list(shape),face_correction=correction,inlet_m_s=float(f[wrap].mean()),max_m_s=float(speed.max()),air_W=qout,bottom_W=qback,input_W=float(P.sum()),balance_rel=float(err),peak_board_C=float(temp[mat==1].max()),chips=results,warnings=notes,over_budget=any(x['margin_C'] is not None and x['margin_C']<0 for x in results))
