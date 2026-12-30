"""Read-only KiCad to CSXCAD extraction. Build XML in an isolated NumPy 1.x worker."""
from common import *
import multilayer_dc as dc
import re,subprocess,xml.etree.ElementTree as ET
sys.path.insert(0,str(TOOLS/'cfd'))
import shapely as sh
p=dc.p
def parts(g):
    if g.is_empty:return
    if g.geom_type=='Polygon':
        if g.area>1e-12:yield g
    elif hasattr(g,'geoms'):
        for a in g.geoms:yield from parts(a)
def ring(ch):
    return [(q.x/1e6,-q.y/1e6) for q in (ch.CPoint(i) for i in range(ch.PointCount()))]
def convert(ps):
    g=[]
    for i in range(ps.OutlineCount()):
        poly=sh.Polygon(ring(ps.Outline(i)),[ring(ps.Hole(i,j)) for j in range(ps.HoleCount(i))])
        g.extend(parts(sh.make_valid(poly)))
    return sh.union_all(g)
def polygons(g):
    for face in parts(g):
        pieces=list(parts(sh.constrained_delaunay_triangles(face))) if face.interiors else [face]
        must(abs(sum(x.area for x in pieces)-face.area)<1e-7*max(1,face.area),'polygon area mismatch')
        for x in pieces:yield list(x.exterior.coords)[:-1]
def media(c,text,N):
    if 'dielectrics' in c:m=c['dielectrics']
    elif 'epsilon_r' in c or 'tan_delta' in c:m=[dict(epsilon_r=c['epsilon_r'],tan_delta=c['tan_delta'])]*(N-1)
    else:
        must('stackup' not in c,'显式叠层需要介质参数')
        m=[]
        for a in re.findall(r'\(layer\s+"dielectric [^"]+"(?:[^()]|\([^()]*\))*\)',text):
            row=dc.sexpdata.loads(a)
            vals=lambda k:[float(x[1]) for x in row[2:] if isinstance(x,list) and str(x[0])==k]
            must(len(vals('thickness'))==len(vals('epsilon_r'))==len(vals('loss_tangent'))==1,'介质参数不足或多材料，请按层给 dielectrics')
            m.append(dict(epsilon_r=vals('epsilon_r')[0],tan_delta=vals('loss_tangent')[0]))
    must(len(m)==N-1 and all(1<=positive(x['epsilon_r']) and 0<=float(x['tan_delta'])<1 for x in m),'介质层数量或参数无效')
    return m
def run(c,base,out):
    file=(base/c['board']).resolve(strict=True);text=file.read_text(encoding='utf-8-sig')
    b=p.LoadBoard(str(file));b.BuildConnectivity()
    must(p.ZONE_FILLER(b).Fill(b.Zones()) is not False,'铺铜重算失败');b.BuildConnectivity()
    layers=list(b.GetEnabledLayers().CuStack());N=len(layers)
    labels=[str(b.GetLayerName(l)) for l in layers];must(len(set(labels))==N,'重复层名')
    um,z,source=dc.stack(text,labels,c);z=(z[0]-z).tolist()
    ps=p.SHAPE_POLY_SET()
    must(b.GetBoardPolygonOutlines(ps,False,None,False,True),'板框无效')
    outline=convert(ps);must(outline.area>0,'板框为空')
    mask=list(polygons(outline))
    tracks=list(b.GetTracks());pads=[t for f in b.GetFootprints() for t in f.Pads()]
    zones=[zone for zone in b.Zones() if not zone.GetIsRuleArea()]
    holes=[];bores=[[] for _ in layers];notes=[]
    for t in tracks+pads:
        via=isinstance(t,p.PCB_VIA)
        if via:
            top,bot=layers.index(t.TopLayer()),layers.index(t.BottomLayer());d=t.GetDrillValue()/1e6;plated=True
        elif isinstance(t,p.PAD) and t.GetDrillSizeX():
            must(t.GetDrillSizeX()==t.GetDrillSizeY(),'槽孔需要单独建模')
            top,bot=0,N-1;d=t.GetDrillSizeX()/1e6;plated=t.GetAttribute()==p.PAD_ATTRIB_PTH
        else:continue
        must(top<bot and d>0 and not any(t.IsBackdrilledOrPostMachined(l) for l in layers),'背钻、后加工或无效孔跨层')
        wall=positive(c['plating_um'])/1000 if plated else 0
        x,y=dc.pos(t.GetPosition());y=-y
        holes.append(dict(x=x,y=y,top=top,bottom=bot,r=d/2,wall=wall,net=str(t.GetNetname())))
        for j in range(top,bot+1):bores[j].append(sh.Point(x,y).buffer(d/2,quad_segs=12))
    model=dict(units='mm',axis='KiCad X, -KiCad Y, F.Cu = 0, upward Z',outline=mask,bounds=outline.bounds,holes=holes,labels=labels,z=z,copper_um=um.tolist(),source=source,dielectrics=media(c,text,N),layers=[],ports=[],cell=positive(c['cell_mm']),padding=positive(c['padding_mm']),frequency=positive(c['frequency_Hz']))
    drawings=[*b.GetDrawings(),*(t for f in b.GetFootprints() for t in f.GraphicalItems())]
    maps=[];counts=[]
    for j,l in enumerate(layers):
        group={}
        def add(t,ps):
            g=convert(ps)
            if not g.is_empty:group.setdefault(str(t.GetNetname()) if hasattr(t,'GetNetname') else '',[]).append(g)
        for zone in zones:
            if zone.IsOnLayer(l) and zone.HasFilledPolysForLayer(l):add(zone,zone.GetFilledPolysList(l))
        for t in tracks+pads+drawings:
            if t.IsOnLayer(l) and (not isinstance(t,(p.PCB_VIA,p.PAD)) or t.FlashLayer(l)):add(t,dc.poly(t,l))
        drill=sh.union_all(bores[j]);layer={};faces=[]
        for net,items in group.items():
            cu=sh.union_all(items).difference(drill).intersection(outline)
            if cu.is_empty:continue
            layer[net]=cu
            faces.append(dict(net=net,polygons=list(polygons(cu))))
        if layer:
            geos=list(layer.values());pairs=sh.STRtree(geos).query(geos,predicate='intersects')
            if np.any(pairs[0]!=pairs[1]):notes.append(labels[j]+' 不同网络铜形相交，检查 DRC 或有意短接。')
        maps.append(layer);model['layers'].append(faces)
        counts.append(dict(name=labels[j],nets=len(layer),area_mm2=sum(a.area for a in layer.values())))
    must(any(maps),'未提取到铜')
    must(len(c.get('ports',[]))<=64,'端口数量过多')
    for port in c.get('ports',[]):
        x,y=map(float,port['xy_mm']);pt=sh.Point(x,-y)
        a=labels.index(port['signal_layer']);r=labels.index(port['reference_layer'])
        must(a!=r and port['signal_net']!=port['reference_net'],'端口需不同层、不同网络')
        for i,key in [(a,'signal_net'),(r,'reference_net')]:
            must(port[key] and port[key] in maps[i] and maps[i][port[key]].contains(pt),'端口未落在指定的真实铜面')
        lo,hi=sorted([a,r])
        must(not any(g.covers(pt) for layer in maps[lo+1:hi] for g in layer.values()),'端口穿过中间铜')
        must(not any(max(lo,v['top'])<min(hi,v['bottom']) and math.hypot(x-v['x'],-y-v['y'])<=v['r']+v['wall'] for v in holes),'端口穿孔')
        must(all(q['start'][:2]!=[x,-y] for q in model['ports']),'重复端口位置')
        model['ports'].append(dict(start=[x,-y,z[r]],stop=[x,-y,z[a]],ohm=positive(port['ohm'])))
    save(out/'geometry.json',model)
    script=Path(__file__).with_name('csx_worker.py')
    with (out/'csx.log').open('wb') as log:
        result=subprocess.run([sys.executable,str(script)],cwd=out,stdout=log,stderr=subprocess.STDOUT,timeout=240)
    must(result.returncode==0,'CSXCAD 建模失败，见 csx.log')
    xml=ET.parse(out/'geometry.xml')
    must(xml.find('.//Metal') is not None and xml.find('.//LinPoly') is not None,'CSXCAD 模型不完整')
    grid=[int(xml.find('.//'+a+'Lines').get('Qty')) for a in 'XYZ']
    solver=None
    if c.get('solve') is True:
        must(model['ports'],'求场需要端口')
        must(math.prod(grid)<=3000000,'自动求场上限为 300 万网格点，已保留模型')
        must(not notes,'模型中存在不同网络的铜接触，已保留模型，请先处理')
        with (out/'solve.log').open('wb') as log:
            proc=subprocess.run([TOOLS/'openEMS/openEMS.exe','model.xml','--numThreads=2'],cwd=out,stdout=log,stderr=subprocess.STDOUT,timeout=450)
        log=(out/'solve.log').read_text(encoding='utf8',errors='replace')
        must(proc.returncode==0 and 'Time for ' in log and 'Max. number of timesteps was reached' not in log,'求场出错或未达到衰减目标，请查 solve.log')
        must('Warning:' not in log and 'Error:' not in log,'求场有警告，需检查 solve.log')
        probes=[]
        for i in range(len(model['ports'])):
            for quantity,unit in [('ut','V'),('it','A')]:
                name='port_%s_%d'%(quantity,i+1)
                data=np.loadtxt(out/name,comments='%')
                must(len(data)>10 and np.isfinite(data).all() and np.all(np.diff(data[:,0])>0),'探针异常')
                peak=float(np.max(np.abs(data[:,1])))
                must(i or peak>0,'无激励响应')
                probes.append((data[:,0]*1e9,data[:,1],f'端口 {i+1}  /  {unit}'))
        solver=dict(probes=len(probes),excitation_center_Hz=model['frequency']*.7,bandwidth_half_Hz=model['frequency']*.3)
        if len(probes)<=16:chart(out/'ports.png','openEMS  ·  端口时域响应',probes,'时间 (ns)')
    if not model['ports']:notes.append('未配置端口，仅导出几何和网格。')
    if any(h['wall'] and h['wall']<model['cell'] for h in holes):notes.append('孔壁比网格细，求场前需局部加密并核对孔壁连通性。')
    notes.append('铜为理想导体薄片，端口、网格收敛与远场边界需复核。未计算 S 参数。')
    # Layer gallery, same physical scale for every panel
    x0,y0,x1,y1=outline.bounds;sc=min(530/(x1-x0),280/(y1-y0))
    im=Image.new('RGB',(1200,356*((N+1)//2)),'#f3f6f9');dr=ImageDraw.Draw(im);captions=PlotLabels(im)
    for j,layer in enumerate(model['layers']):
        a=600*(j%2)+32;v=356*(j//2)+14
        captions.text((a,v),f'{labels[j]}   /   z = {z[j]:.4g} mm     ·     {len(layer)} 个网络组',font=font(22),fill='#17364a')
        def draw(r,color):dr.polygon([(a+(x-x0)*sc,v+44+(y1-y)*sc) for x,y in r],fill=color)
        for r in mask:draw(r,'#183e49')
        for item in layer:
            for r in item['polygons']:draw(r,'#ffc16b')
    captions.save(out/'layers.png')
    return dict(solver=solver,layers=counts,holes=len(holes),mesh=grid,ports=len(model['ports']),warnings=notes,board_area_mm2=outline.area,stackup=source)
