"""KiCad 10 multilayer DC sheet network. Inputs in mm, um, degC, A. Never saves the board."""
import argparse, json, math, os, re, sys, hashlib, warnings
from pathlib import Path
os.environ['OPENBLAS_NUM_THREADS']='1'
sys.path.insert(0,str(Path(os.environ.get('PCB_SKILL_TOOLS') or Path(__file__).resolve().parents[3]/'tools').resolve()/'pcb-dc'))
import numpy as np
import pcbnew as p
import sexpdata
import pymupdf as fitz
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve,cg
import pyamg
from PIL import Image,ImageDraw,ImageFont
fitz.TOOLS.set_aa_level(0)
mm=p.ToMM

def require(v,msg):
    if not v:raise ValueError(msg)
def pos(v):
    return mm(v.x),mm(v.y)
def finite(v):
    v=float(v)
    require(math.isfinite(v) and v>0,'expected positive finite number')
    return v
def stack(text,labels,spec):
    if 'stackup' in spec:
        rows=spec['stackup']
        require([r['layer'] for r in rows]==labels,'supply all Cu layers in physical order')
        thickness=[finite(r['um']) for r in rows]
        heights=[float(r['z_mm']) for r in rows]
        source='explicit stackup'
    else:
        m=re.search(r'(?m)^\s*\(stackup\s+',text)
        require(m,'no physical stackup; specify stackup[] in cases JSON')
        start=text.index('(',m.start()); depth=0
        for hit in re.finditer(r'"(?:\\.|[^"\\])*"|[()]',text[start:]):
            if hit[0]=='(':depth+=1
            elif hit[0]==')':depth-=1
            if depth==0:break
        expr=sexpdata.loads(text[start:start+hit.end()])
        heights=[];thickness=[];found=[];z=0;source='board stackup'
        for row in expr[1:]:
            if not isinstance(row,list) or str(row[0])!='layer':continue
            typ=next((str(a[1]) for a in row[2:] if isinstance(a,list) and str(a[0])=='type'),'')
            if typ not in ('copper','core','prepreg'):continue
            ts=[finite(a[1]) for a in row[2:] if isinstance(a,list) and str(a[0])=='thickness']
            require(ts,'stackup thickness missing')
            if typ=='copper':
                found.append(str(row[1]));heights.append(z+sum(ts)/2);thickness.append(sum(ts)*1000)
            z+=sum(ts)
        canonical=['F.Cu']+[f'In{i}.Cu' for i in range(1,len(labels)-1)]+['B.Cu']
        require(found==labels or found==canonical,'stackup order or names do not match enabled Cu layers')
    require(all(math.isfinite(h) for h in heights) and
            all(heights[i]-heights[i-1]>(thickness[i]+thickness[i-1])/2000
                for i in range(1,len(labels))),'nonphysical layer spacing')
    return np.array(thickness),np.array(heights),source

def poly(item,L):
    shape=p.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(shape,L,0,p.FromMM(.002),p.ERROR_INSIDE)
    return shape

class Solver:
    def __init__(self,a,spec):
        self.a=a;self.spec=spec
        self.b=b=p.LoadBoard(str(a.board))
        self.layers=list(b.GetEnabledLayers().CuStack())
        self.names=[str(b.GetLayerName(l)) for l in self.layers]
        require(len(set(self.names))==len(self.layers),'ambiguous Cu names')
        self.um,self.z,self.source=stack(a.board.read_text(encoding='utf8'),self.names,spec)
        self.field=None
        self.heat=None
        self.temp=float(spec.get('temperature_C',20))
        require(-100<=self.temp<=200,'invalid assumed uniform temperature')
        self.rho=1.724e-8*(1+.00393*(self.temp-20))
        self.plating=finite(spec['plating_um']) if 'plating_um' in spec else None
        self.r=r=finite(a.res)
        bb=b.GetBoardEdgesBoundingBox()
        self.ox=mm(bb.GetX())-r; self.oy=mm(bb.GetY())-r
        self.w=math.ceil(mm(bb.GetWidth())/r)+2;self.h=math.ceil(mm(bb.GetHeight())/r)+2
        require(self.w>2 and self.h>2 and self.w*self.h*len(self.layers)<=a.max_grid,
                'grid exceeds --max-grid or invalid outline; use coarser screening resolution')
        b.BuildConnectivity()
        fill=p.ZONE_FILLER(b).Fill(b.Zones())
        require(fill is not False,'zone refill failed')
        b.BuildConnectivity()
        self.pads=[(str(f.GetReference())+'.'+str(t.GetNumber()),t) for f in b.GetFootprints() for t in f.Pads()]
    def raster(self,shapes):
        # Each polygon and its own holes are filled together; overlaps form a copper union.
        with fitz.open() as doc:
            pg=doc.new_page(width=self.w,height=self.h)
            sh=pg.new_shape()
            for ps in shapes:
                for i in range(ps.OutlineCount()):
                    for ring in [ps.Outline(i)]+[ps.Hole(i,h) for h in range(ps.HoleCount(i))]:
                        pts=[((q.x/1e6-self.ox)/self.r,(q.y/1e6-self.oy)/self.r)
                             for q in (ring.CPoint(j) for j in range(ring.PointCount()))]
                        if len(pts)>2:sh.draw_polyline(pts+[pts[0]])
                    sh.finish(color=None,fill=(0,),even_odd=True)
            sh.commit()
            pix=pg.get_pixmap(colorspace=fitz.csGRAY,alpha=False)
            return np.frombuffer(pix.samples,dtype='u1').reshape(self.h,pix.stride)[:,:self.w]<128

    def rho_local(self,temp_C):
        return 1.724e-8*(1+.00393*(temp_C-20))

    def sheet_link(self,j,axis,sel):
        if self.field is None:
            return np.full(sel.sum(),self.um[j]*1e-6/self.rho)
        t=self.field[j]
        mean=(t[:,1:]+t[:,:-1])*.5 if axis==0 else (t[1:,:]+t[:-1,:])*.5
        return self.um[j]*1e-6/self.rho_local(mean[sel])

    def solve(self,c,out):
        b=self.b;layers=self.layers;r=self.r;net=c['net'];N=len(layers)
        ref=c['ref'];terms={}
        for key,value in c['terminals'].items():
            for k in key.split():
                require(k not in terms and k!=ref and math.isfinite(float(value)),'duplicate, invalid or reference injection')
                terms[k]=float(value)
        require(net and terms and any(terms.values()),'empty net or no current')
        pads=[(k,t) for k,t in self.pads if t.GetNetname()==net]
        endpoints={}
        for k in [ref,*terms]:
            pts=[t for s,t in self.pads if s==k]
            require(pts and all(t.GetNetname()==net for t in pts),'pad/net mismatch: '+k)
            endpoints[k]=pts
        native={str(t.m_Uuid.AsString()) for t in b.GetConnectivity().GetConnectedItems(endpoints[ref][0]) if t.GetClass()=='PAD'}
        for k,pts in endpoints.items():
            require(all(t.m_Uuid.AsString() in native for t in pts),'native KiCad disconnected terminal: '+k)
        tracks=[t for t in b.GetTracks() if t.GetNetname()==net]
        zones=[z for z in b.Zones() if z.GetNetname()==net and not z.GetIsRuleArea()]
        holes=[]
        for t in tracks:
            if not isinstance(t,p.PCB_VIA):continue
            top=layers.index(t.TopLayer());bottom=layers.index(t.BottomLayer())
            require(top<bottom,'invalid via span')
            holes.append((t,top,bottom,mm(t.GetDrillValue()),'via'))
        for k,t in pads:
            if t.GetDrillSizeX():
                require(t.GetAttribute()==p.PAD_ATTRIB_PTH and t.GetDrillSizeX()==t.GetDrillSizeY(),'only round plated pad holes supported')
                holes.append((t,0,N-1,mm(t.GetDrillSizeX()),k))
        require(not holes or self.plating,'supply plating_um (finished hole barrel assumption)')
        require(not any(t.IsBackdrilledOrPostMachined(l) for t,*_ in holes for l in layers),
                'backdrilled/post-machined holes need a dedicated model')
        masks=np.zeros((N,self.h,self.w),bool)
        notes=[]
        widths=[mm(t.GetWidth()) for t in tracks if not isinstance(t,p.PCB_VIA)]
        if widths and min(widths)<3*r:notes.append('trace below 3 cells wide; refine grid')
        for j,l in enumerate(layers):
            shapes=[z.GetFilledPolysList(l) for z in zones if z.IsOnLayer(l) and z.HasFilledPolysForLayer(l)]
            shapes += [poly(t,l) for t in tracks if t.IsOnLayer(l) and
                       (not isinstance(t,p.PCB_VIA) or t.FlashLayer(l))]
            shapes += [poly(t,l) for _,t in pads if t.IsOnLayer(l) and t.FlashLayer(l)]
            if shapes:masks[j]=self.raster(shapes)
        # Excise drilled cores. Treat the thin annulus at each barrel wall as an equipotential.
        contacts=[]
        for t,top,bot,d,key in holes:
            x,y=pos(t.GetPosition()); radius=d/(2*r)
            require(radius>=.7,'hole under-resolved; reduce --res')
            cx=(x-self.ox)/r-.5;cy=(y-self.oy)/r-.5
            y0=max(0,int(cy-radius-2));x0=max(0,int(cx-radius-2))
            yy,xx=np.mgrid[y0:min(self.h,int(cy+radius+3)),x0:min(self.w,int(cx+radius+3))]
            dist=np.hypot(xx-cx,yy-cy)
            rings=[]
            for j in range(top,bot+1):
                masks[j,yy[dist<radius],xx[dist<radius]]=False
                if not t.FlashLayer(layers[j]):continue
                take=(dist<radius+1.05)&masks[j,yy,xx]
                require(take.any(),'barrel contact not resolved; reduce --res')
                rings.append((j,yy[take],xx[take]))
            require(len(rings)>=2,'less than two flashed layers for plated hole')
            contacts.append((x,y,d,key,rings))
        count=int(masks.sum())
        require(0<count<=self.a.max_nodes,'no copper or too many copper cells for --max-nodes')
        ids=np.full(masks.shape,-1,np.int32);ids[masks]=np.arange(count,dtype=np.int32)
        edges=[]; barrels=[]
        for x,y,d,key,rings in contacts:
            prev=None
            for j,iy,ix in rings:
                v=ids[j,iy,ix];u=int(v[0])
                require(u>=0 and len(np.unique(v))==len(v),'overlapping hole contacts')
                ids[j,iy,ix]=u
                if prev is not None:
                    k,w=prev
                    # Mean wall diameter = finished bore plus plating.
                    rho=self.rho
                    if self.field is not None:
                        col=int((x-self.ox)/r);row=int((y-self.oy)/r)
                        rho=self.rho_local(.5*(self.field[j,row,col]+self.field[k,row,col]))
                    g=math.pi*(d+self.plating*.001)*self.plating*1e-6/(rho*(self.z[j]-self.z[k]))
                    barrels.append((w,u,g,k,j,x,y,d,key))
                prev=j,u
        by_pad={}
        for name,pts in endpoints.items():
            parts=[]
            for t in pts:
                # Inject on the component face only, so PTH terminals do not bypass their own barrel.
                face=t.GetParentFootprint().GetLayer()
                for j,l in enumerate(layers):
                    if not t.IsOnLayer(l) or (t.GetDrillSizeX() and l!=face):continue
                    at=ids[j][self.raster([poly(t,l)]) & masks[j]]
                    if len(at):parts.append(at)
            require(parts,'no terminal copper: '+name)
            by_pad[name]=np.unique(np.concatenate(parts))
        mark=np.zeros(count,bool)
        for name,idx in by_pad.items():
            require(not mark[idx].any(),'overlapping contacts: '+name)
            mark[idx]=True
        # Sparse Laplacian with one sheet conductance per copper layer.
        def links(j,direction):
            a=ids[j,:,:-1] if direction==0 else ids[j,:-1,:]
            b=ids[j,:,1:] if direction==0 else ids[j,1:,:]
            sel=(a>=0)&(b>=0)&(a!=b)
            return a,b,sel
        for j in range(N):
            for axis in range(2):
                a,b,sel=links(j,axis)
                edges.append((a[sel],b[sel],self.sheet_link(j,axis,sel)))
        if barrels:edges.append(tuple(np.array(col,dtype=dtype) for col,dtype in zip(zip(*barrels),[np.int32,np.int32,float])))
        a,b,g=(np.concatenate(col) for col in zip(*edges))
        graph=sp.csr_matrix((g,(a,b)),shape=(count,count));graph=graph+graph.T
        del edges,a,b,g
        _,lab=sp.csgraph.connected_components(graph,directed=False)
        refnodes=by_pad[ref];live=lab==lab[refnodes[0]]
        rhs=np.zeros(count)
        for k,idx in by_pad.items():
            require(live[idx].all(),'disconnected raster: '+k+'; refine grid')
            if k!=ref:rhs[idx]=terms[k]/len(idx)
        free=live.copy();free[refnodes]=False
        L=sp.diags(np.asarray(graph.sum(axis=1)).ravel())-graph
        del graph,lab
        M=L[free][:,free].tocsr();rhs0=rhs[free];V=np.zeros(count)
        if M.shape[0]<45000:
            V[free]=spsolve(M,rhs0);method='sparse direct'
        else:
            mg=pyamg.smoothed_aggregation_solver(M,symmetry='symmetric',max_coarse=250)
            V[free],info=cg(M,rhs0,rtol=1e-9,atol=0,maxiter=1500,M=mg.aspreconditioner())
            require(info==0,'PCG did not converge')
            method='AMG-PCG'
        amps=L@V
        rel=float(np.linalg.norm(amps[free]-rhs0)/np.linalg.norm(rhs0))
        balance=abs(float(amps[refnodes].sum())+sum(terms.values()))
        require(np.isfinite(V).all() and rel<1e-6 and balance<1e-6*sum(map(abs,terms.values())),'KCL or convergence failure')
        layers_out=[];power=0;images=[]
        for j,name in enumerate(self.names):

            J=np.zeros((self.h,self.w));loss=0.
            for axis in range(2):
                a,b,sel=links(j,axis);g2=np.zeros(a.shape)
                sheet=self.sheet_link(j,axis,sel)
                g2[sel]=((V[a[sel]]-V[b[sel]])*sheet)**2
                q=g2[sel]/sheet
                loss+=q.sum()
                if self.heat is not None:
                    h=self.heat[j]
                    if axis==0:
                        h[:,1:][sel]+=q*.5;h[:,:-1][sel]+=q*.5
                    else:
                        h[1:,:][sel]+=q*.5;h[:-1,:][sel]+=q*.5
                if axis==0:J[:,1:]+=g2*.5;J[:,:-1]+=g2*.5
                else:J[1:]+=g2*.5;J[:-1]+=g2*.5
            J=np.sqrt(J)/r
            yy,xx=np.unravel_index(np.argmax(J),J.shape)
            power+=loss
            islands=int((masks[j]&~live[ids[j]]).sum())
            if islands:notes.append(name+': isolated copper cells excluded')
            layers_out.append(dict(layer=name,copper_um=float(self.um[j]),z_mm=float(self.z[j]),loss_W=float(loss),
                peak_A_mm=float(J.max()),peak_A_mm2=float(J.max()*1000/self.um[j]),
                peak_xy_mm=[self.ox+(xx+.5)*r,self.oy+(yy+.5)*r] if J.max()>0 else None,excluded_cells=islands))
            if not self.a.no_png:images.append(J.astype('f'))
        # Sum positive current entering the planar copper at each physical port.
        # Shared barrel segments are not counted as plane current.
        flow=[{} for _ in self.names]
        def port(j,node,amps_in):
            flow[j][node]=flow[j].get(node,0.)+amps_in
        for j in range(N):
            located=ids[j][masks[j]]
            for name,idx in by_pad.items():
                for node in np.intersect1d(located,idx):
                    port(j,int(node),float(amps[node]) if name==ref else float(rhs[node]))
        via_out=[]
        for a,b,g,i,j,x,y,d,key in barrels:
            I=float((V[a]-V[b])*g);loss=I*I/g;power+=loss
            if self.heat is not None:
                col=int((x-self.ox)/r);row=int((y-self.oy)/r)
                self.heat[i,row,col]+=loss*.5;self.heat[j,row,col]+=loss*.5
            port(i,a,-I);port(j,b,I)
            via_out.append(dict(kind=key,xy_mm=[x,y],drill_mm=d,from_layer=self.names[i],to_layer=self.names[j],
                              current_A=I,resistance_mohm=1000/g,loss_W=loss))
        for j,row in enumerate(layers_out):
            row['planar_in_A']=sum(max(0.,i) for i in flow[j].values())
            row['planar_out_A']=sum(max(0.,-i) for i in flow[j].values())
        work=float(V@rhs)
        require(power>0 and abs(work-power)<power*1e-5,'power balance failed')
        drops={k:float(V[by_pad[k]].mean()*1000) for k in terms}
        budget={}
        for key,actual,exponent in [('drop_mV',max(map(abs,drops.values())),1.),('loss_W',float(power),.5),
                                    ('barrel_A',max((abs(t['current_A']) for t in via_out),default=0.),1.)]:
            if key in c.get('limits',{}):
                limit=finite(c['limits'][key])
                budget[key]=dict(limit=limit,observed=actual,within=actual<=limit,
                             proportional_scale=(limit/actual)**exponent if actual>1.e-12 else None)
        require(set(c.get('limits',{}))==set(budget),'unknown budget key')
        if images:self.plot(images,masks,out,layers_out)
        return dict(name=c['name'],net=net,ref=ref,ref_A=-sum(terms.values()),terminals_A=terms,
                    drop_mV=max(map(abs,drops.values())),terminal_mV=drops,loss_W=float(power),layers=layers_out,
                    barrels=via_out,budgets=budget,solver=method,residual=rel,balance_A=balance,energy_error_W=abs(work-power),
                    png=out.name if images else None,notes=notes)
    def plot(self,images,masks,out,rows):
        yy,xx=np.nonzero(masks.any(axis=0))
        pad=max(3,int(.03*max(np.ptp(xx),np.ptp(yy))))
        sl=np.s_[max(0,yy.min()-pad):yy.max()+pad+1,max(0,xx.min()-pad):xx.max()+pad+1]
        h,w=images[0][sl].shape
        scale=min(620/w,480/h)
        width=max(1,round(w*scale));height=max(1,round(h*scale))
        H=height+94
        peak=max(float(max(map(np.max,images))),1e-12)
        canvas=Image.new('RGB',(1344,112+H*math.ceil(len(images)/2)),'#edf2f6')
        draw=ImageDraw.Draw(canvas)
        def font(size):
            path=os.environ.get('PCB_SKILL_FONT') or 'C:/Windows/Fonts/msyh.ttc'
            return ImageFont.truetype(path,size) if Path(path).is_file() else ImageFont.load_default(size=size)
        colors=np.array([[210,222,233],[39,117,196],[8,167,155],[246,189,54],[201,43,66]])
        def rgb(t):
            return np.stack([np.interp(t,[0,.08,.25,.55,1],row) for row in colors.T],axis=-1).astype('uint8')
        draw.text((22,12),'各铜层直流分布',font=font(27),fill='#133552')
        draw.text((24,58),f'顶视图  /  网格 {self.r:g} mm  /  假定铜温 {self.temp:g} °C  /  色阶仅显示相对大小',font=font(17),fill='#435770')
        canvas.paste(Image.fromarray(rgb(np.linspace(0,1,450)[None,:])).resize((450,14)),(854,28))
        draw.text((854,48),'0',font=font(16),fill='#133552')
        draw.text((1304,48),f'{peak:.3g} A/mm',font=font(16),fill='#133552',anchor='ra')
        for j,img in enumerate(images):
            x=j%2*664+16;y=j//2*H+94
            draw.rounded_rectangle((x,y,x+648,y+H-14),10,fill='white')
            tile=rgb(img[sl]/peak);tile[~masks[j][sl]]=255
            canvas.paste(Image.fromarray(tile).resize((width,height),Image.Resampling.NEAREST),(x+(648-width)//2,y+60))
            row=rows[j]
            draw.text((x+16,y+12),self.names[j],font=font(22),fill='#133552')
            draw.text((x+630,y+16),f"{self.um[j]:g} µm    流入 {row['planar_in_A']:.3f} A    铜损 {1000*row['loss_W']:.3f} mW    峰值 {img.max():.3f} A/mm",font=font(16),fill='#435770',anchor='ra')
        canvas.save(out)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('board',type=Path);ap.add_argument('cases',type=Path)
    ap.add_argument('--out',type=Path,required=True);ap.add_argument('--res',type=float,default=.1)
    ap.add_argument('--max-grid',type=int,default=18000000);ap.add_argument('--max-nodes',type=int,default=2000000)
    ap.add_argument('--no-png',action='store_true')
    a=ap.parse_args()
    require(p.GetBuildVersion().startswith('10.'),'requires KiCad 10')
    spec=json.loads(a.cases.read_text(encoding='utf-8-sig'))
    require(spec.get('cases'),'no cases')
    sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
    src=sha(a.board);case_id=sha(a.cases)
    a.out.mkdir(parents=True)
    s=Solver(a,spec);results=[]
    for k,c in enumerate(spec['cases'],1):
        res=s.solve(c,a.out/f'current-{k:02d}.png')
        print(res['name'],res['drop_mV'],'mV',res['loss_W'],'W',res['solver'],flush=True)
        results.append(res)
    require(src==sha(a.board) and case_id==sha(a.cases),'inputs changed')
    data=dict(board=a.board.name,sha256=src,cases_sha256=case_id,stackup_source=s.source,grid_mm=s.r,
              temperature_C=s.temp,plating_um=s.plating,rho_ohm_m=s.rho,cases=results,
              note=spec.get('note',''),scope='DC estimate, uniform copper temperature. No thermal/AC/SI verification.')
    data['over_budget']=any(not rec['within'] for case in results for rec in case['budgets'].values())
    (a.out/'dc.json').write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
    if data['over_budget']:sys.exit(1)
if __name__=='__main__':
    try:main()
    except Exception as e:print('Unverified:',str(e),file=sys.stderr);sys.exit(2)
