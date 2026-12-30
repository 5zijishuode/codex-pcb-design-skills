"""Steady-state coupled DC and finite-volume heat solver. No writes to the input board."""
from common import *
import multilayer_dc as dc
from types import SimpleNamespace
import scipy.sparse as sp
from scipy.sparse.linalg import factorized,cg
import pyamg
import csv
p=dc.p
def run(c,base,out):
    board=(base/c['board']).resolve(strict=True)
    g=c['thermal']
    ambient=float(g['ambient_C'])
    must(-80<=ambient<180,'ambient outside model')
    kxy=positive(g['substrate_xy_W_mK']);kz=positive(g['substrate_z_W_mK'])
    kcu=positive(g['copper_W_mK']);ht=positive(g['top_h_W_m2K']);hb=positive(g['bottom_h_W_m2K'])
    r=positive(c['grid_mm']);m=int(g['coarsen'])
    must(1<=m<=100,'invalid thermal coarsening')
    args=SimpleNamespace(board=board,res=r,max_grid=18000000,max_nodes=2000000,no_png=True)
    s=dc.Solver(args,dict(c,temperature_C=ambient));layers=s.layers;N=len(layers)
    must(c['cases'] and len(set(case['net'] for case in c['cases']))==len(c['cases']),'one simultaneous injection case per net')
    outline=p.SHAPE_POLY_SET()
    must(s.b.GetBoardPolygonOutlines(outline,False,None,False,True) and outline.OutlineCount()>0,'closed board outline required')
    inside=s.raster([outline])
    def block(a):
        a=np.pad(a,((0,(-s.h)%m),(0,(-s.w)%m)),mode='constant')
        return a.reshape(a.shape[0]//m,m,a.shape[1]//m,m).sum(axis=(1,3))
    area=block(inside)*(r*.001)**2; keep=area>0
    nr,nc=area.shape;size=keep.sum()
    must(0<size*N<=450000,'thermal grid too large; increase coarsen')
    ids=np.full((N,nr,nc),-1,dtype=int)
    ids[:,keep]=np.arange(size*N).reshape(N,size)
    copper=[]
    for j,L in enumerate(layers):
        parts=[z.GetFilledPolysList(L) for z in s.b.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(L) and z.HasFilledPolysForLayer(L)]
        parts.extend(dc.poly(t,L) for t in s.b.GetTracks() if t.IsOnLayer(L) and (not isinstance(t,p.PCB_VIA) or t.FlashLayer(L)))
        parts.extend(dc.poly(t,L) for _,t in s.pads if t.IsOnLayer(L) and t.FlashLayer(L))
        mask=s.raster(parts) & inside
        copper.append(block(mask)/(m*m))
    copper=np.asarray(copper)
    links=[]
    def edge(a,b,g):
        valid=(a>=0)&(b>=0)
        links.append((a[valid],b[valid],g[valid]))
    gap=np.diff(s.z)*.001-(s.um[:-1]+s.um[1:])*.5e-6
    for j in range(N):
        # Each copper plane carries half of each adjacent dielectric in the in-plane model.
        depth=((gap[j-1] if j else 0)+(gap[j] if j<N-1 else 0))*.5
        sheet=kxy*depth*area/(r*m*.001)**2+kcu*s.um[j]*1e-6*copper[j]
        def harmonic(a,b):return 2*a*b/np.maximum(a+b,1e-25)
        edge(ids[j,:,:-1],ids[j,:,1:],harmonic(sheet[:,:-1],sheet[:,1:]))
        edge(ids[j,:-1],ids[j,1:],harmonic(sheet[:-1],sheet[1:]))
        if j<N-1:edge(ids[j],ids[j+1],area/(gap[j]/kz+(s.um[j]+s.um[j+1])*.5e-6/kcu))
    barrels=[]
    def pixel(x,y):
        a=int(math.floor((y-s.oy)/(r*m)));b=int(math.floor((x-s.ox)/(r*m)))
        must(0<=a<nr and 0<=b<nc and keep[a,b],'via or heat source outside board')
        return a,b
    for t in s.b.GetTracks():
        if isinstance(t,p.PCB_VIA):barrels.append((t,layers.index(t.TopLayer()),layers.index(t.BottomLayer()),p.ToMM(t.GetDrillValue())))
    for _,t in s.pads:
        if t.GetAttribute()==p.PAD_ATTRIB_PTH and t.GetDrillSizeX()>0:
            must(t.GetDrillSizeX()==t.GetDrillSizeY(),'non-round plated holes require a separate model')
            barrels.append((t,0,N-1,p.ToMM(t.GetDrillSizeX())))
    if barrels:must(s.plating,'specify plating_um')
    contacts=[]
    for t,start,end,d in barrels:
        must(not any(t.IsBackdrilledOrPostMachined(L) for L in layers),'backdrill not covered')
        iy,ix=pixel(*dc.pos(t.GetPosition()))
        for j in range(start,end):
            cond=kcu*np.pi*(d+s.plating*.001)*s.plating*1e-6/(s.z[j+1]-s.z[j])
            contacts.append((ids[j,iy,ix],ids[j+1,iy,ix],cond))
    if contacts:links.append(tuple(np.array(col) for col in zip(*contacts)))
    a,b,gval=(np.concatenate(v) for v in zip(*links))
    graph=sp.csr_matrix((gval,(a,b)),shape=(size*N,size*N));graph=graph+graph.T
    sink=np.zeros(size*N);sink[ids[0,keep]]=area[keep]*ht;sink[ids[-1,keep]]=area[keep]*hb
    mat=sp.diags(graph.sum(axis=1).A1+sink)-graph
    if len(sink)<50000:lin=factorized(mat.tocsc())
    else:
        mg=pyamg.smoothed_aggregation_solver(mat,symmetry='symmetric')
        def lin(P):
            sol,info=cg(mat,P,M=mg.aspreconditioner(),rtol=1e-9,maxiter=1500)
            must(info==0,'thermal linear solve failed');return sol
    external=np.zeros_like(sink)
    for q in c.get('sources',[]):
        L=s.names.index(q['layer']);x,y=map(float,q['xy_mm']);w,h=map(positive,q['size_mm'])
        yy,xx=np.ogrid[:s.h,:s.w]
        footprint=inside&(abs(s.ox+(xx+.5)*r-x)<=w/2)&(abs(s.oy+(yy+.5)*r-y)<=h/2)
        must(footprint.any(),'heat source misses board')
        external[ids[L,keep]]+=positive(q['W'])*block(footprint)[keep]/footprint.sum()
    theta=np.zeros_like(sink)
    history=[];tol=positive(g.get('tolerance_C',.02))
    steps=int(g.get('max_iterations',35));relax=float(g.get('relax',.7))
    must(0<relax<=1 and 2<=steps<=120 and tol<=.25,'invalid solver settings')
    def as_grid(v):
        return np.where(ids<0,0,v[ids])
    for it in range(1,steps+1):
        s.field=ambient+np.repeat(np.repeat(as_grid(theta),m,axis=1),m,axis=2)[:,:s.h,:s.w]
        s.heat=np.zeros(s.field.shape)
        results=[s.solve(case,None) for case in c['cases']]
        P=external.copy()
        for j in range(N):P[ids[j,keep]]+=block(s.heat[j])[keep]
        copper_loss=sum(t['loss_W'] for t in results)
        must(abs((P-external).sum()-copper_loss)<max(1e-9,copper_loss*1e-5),'power mapping outside board or imbalance')
        target=lin(P)
        err=float(np.max(abs(target-theta)))
        residual=float(abs(target@sink-P.sum()))
        must(np.isfinite(target).all() and residual<max(1e-8,P.sum()*1e-5),'heat balance failed')
        must(target.max()+ambient<200 and target.min()>-1e-5,'temperature out of model range; inspect load and cooling')
        history.append(dict(iteration=it,peak_C=float(ambient+target.max()),copper_W=copper_loss,max_delta_C=err))
        if err<=tol:break
        theta+=relax*(target-theta)
    else:raise ValueError('nonconverged electrothermal iteration')
    T=as_grid(target)+ambient
    T[:,~keep]=np.nan
    maps=[];image=Image.new('RGB',(1140,90+math.ceil(N/2)*385),'#eef4f7')
    draw=ImageDraw.Draw(image);captions=PlotLabels(image);peak=float(np.nanmax(T))
    captions.text((25,18),'稳态板温  /  °C     '+f'环境 {ambient:.1f}     最低 {np.nanmin(T):.2f}     最高 {peak:.2f}',font=font(27),fill='#123847')
    lo=float(np.nanmin(T))
    for j,label in enumerate(s.names):
        y,x=np.unravel_index(np.nanargmax(T[j]),(nr,nc))
        maps.append(dict(layer=label,peak_C=float(T[j,y,x]),cell_center_mm=[s.ox+(x+.5)*m*r,s.oy+(y+.5)*m*r]))
        frac=(np.nan_to_num(T[j],nan=lo)-lo)/max(peak-lo,1e-10)
        rgb=np.stack([np.interp(frac,[0,.35,.7,1],a) for a in zip((32,80,146),(6,158,161),(248,193,70),(196,39,48))],axis=-1).astype('uint8')
        rgb[~keep]=255;tile=Image.fromarray(rgb)
        scale=min(530/nc,305/nr);tile=tile.resize((max(1,int(nc*scale)),max(1,int(nr*scale))),Image.Resampling.NEAREST)
        xx=20+(j%2)*565;yy=86+(j//2)*385
        captions.text((xx,yy),f'{label}    最高 {T[j,y,x]:.2f} °C',font=font(20),fill='#193d50')
        image.paste(tile,(xx,yy+38))
        np.savetxt(out/f'layer-{j+1:02d}.csv',T[j],fmt='%.6f',delimiter=',')
    captions.save(out/'temperature.png')
    return dict(peak_board_C=peak,rise_C=peak-ambient,ambient_C=ambient,hotspots=maps,
                thermal_cell_mm=r*m,upper_left_mm=[s.ox,s.oy],stackup=s.source,heat_balance_W=residual,
                total_W=float(P.sum()),convection_W=float(target@sink),external_W=float(external.sum()),
                copper_W=copper_loss,history=history,dc=results,over_budget=bool(
                ('max_board_C' in g and peak>float(g['max_board_C'])) or
                any(not item['within'] for rec in results for item in rec['budgets'].values())),
                scope='Steady-state board only. Effective planar conductivity, through-thickness dielectric and plated holes, two surface convection boundaries. No junction model.')
