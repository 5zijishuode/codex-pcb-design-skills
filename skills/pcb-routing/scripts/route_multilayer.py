"""Local KiCad 10 DSN->SES routing trials. Import only NEW, whole, specified nets into an isolated copy."""
import argparse,collections,hashlib,json,math,os,re,shutil,subprocess,sys
from pathlib import Path
import pcbnew as pcb

TOOLS=Path(os.environ.get('PCB_SKILL_TOOLS') or Path(__file__).resolve().parents[3]/'tools').resolve()
CLI=os.environ.get('KICAD_CLI') or str(Path(sys.executable).with_name('kicad-cli.exe'))
def check(v,msg):
    if not v: raise ValueError(msg)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
def execute(cmd,wd,label,timeout):
    with (wd/(label+'.log')).open('wb') as f:
        r=subprocess.run(list(map(str,cmd)),cwd=wd,stdout=f,stderr=subprocess.STDOUT,timeout=timeout)
    check(r.returncode==0,f'{label} failed ({r.returncode}); see {label}.log')
def drc(path,label):
    wd=path.parent
    report=wd/(label+'.json')
    execute([CLI,'pcb','drc','--refill-zones','--severity-all','--format','json','-o',report,path],wd,label,300)
    d=json.loads(report.read_text(encoding='utf8'))
    check(d['source']==path.name or Path(d['source']).name==path.name,'wrong DRC source')
    check(set(d['included_severities'])>={'error','warning','exclusion'},'incomplete report')
    c=collections.Counter(v['severity'] for v in d['violations'])
    return dict(errors=c['error'],warnings=c['warning'],excluded=c['exclusion'],
                ignored=d['ignored_checks'],unconnected=len(d['unconnected_items']))
def geom(t):
    v=isinstance(t,pcb.PCB_VIA)
    def point(p):return (p.x,p.y)
    values=(t.GetClass(),t.GetNetname(),t.IsLocked(),point(t.GetStart()),point(t.GetEnd()))
    if v:return values+(t.TopLayer(),t.BottomLayer(),t.GetDrillValue(),t.GetWidth(t.TopLayer()))
    return values+(t.GetLayer(),t.GetWidth(),point(t.GetMid()) if isinstance(t,pcb.PCB_ARC) else None)
def original(b,nets):
    return collections.Counter(geom(t) for t in b.GetTracks() if t.GetNetname() not in nets)
def components(b):
    return sorted((f.GetReference(),f.GetPosition().x,f.GetPosition().y,f.GetLayer(),f.GetOrientationDegrees(),
                   sorted((a.GetNumber(),a.GetNetname(),a.GetPosition().x,a.GetPosition().y) for a in f.Pads()))
                  for f in b.GetFootprints())
def copy_design(src,wd):
    wd.mkdir()
    for suffix in ['.kicad_pcb','.kicad_pro','.kicad_dru']:
        p=src.with_suffix(suffix)
        if p.is_file():shutil.copy2(p,wd/p.name)
    return wd/src.name
def names(b):return {i:b.GetLayerName(i) for i in b.GetEnabledLayers().CuStack()}
def trial(engine,src,out,a,nets,allowed,old,parts,before):
    wd=out/engine
    file=copy_design(src,wd)
    board=pcb.LoadBoard(str(file))
    layers=names(board)
    restricted=[s for s in layers.values() if s not in allowed]
    dsn=wd/'job.dsn';ses=wd/'job.ses'
    check(pcb.ExportSpecctraDSN(board,str(dsn)),'DSN export failed')
    text=dsn.read_text(encoding='utf8').replace('(type route)','(type protect)')
    base=['-de',dsn,'-do',ses,'-mp',a.passes]
    if engine=='fastroute':
        exe=Path(os.environ.get('FASTROUTE_EXE') or TOOLS/'fastroute-0.2.0/fastroute.exe').resolve()
        check(digest(exe)=='9aa21b3110e36abf5f892118d3e97871cbfdd41aedb4f000e0ed1f53d7e9ea08','FastRoute binary differs from tested release')
        for layer in restricted:
            regex=r'(\(layer\s+"?'+re.escape(layer)+r'"?\s+\(type\s+)signal(?=\))'
            text,n=re.subn(regex,r'\g<1>power',text)
            check(n==1,'unrecognised DSN layer: '+layer)
        cmd=[exe,*base,'--multi-start=1','--max-time='+str(a.timeout),'--report='+str(wd/'engine.json')]
        for key in ('pairs','tune'):
            p=getattr(a,key)
            if p:cmd+=['--'+key+'='+str(p.resolve(strict=True))]
        if a.heights:
            h=list(map(float,a.heights.split(',')))
            check(len(h)==len(layers) and all(math.isfinite(z) for z in h)
                  and all(x<y for x,y in zip(h,h[1:])),'incorrect layer elevations')
            cmd+=['--layer-heights='+a.heights]
    else:
        rt=TOOLS/'kicad-mcp-2.10.0/runtime'
        jar=Path(os.environ.get('FREEROUTING_JAR') or rt/'freerouting.jar').resolve()
        java=Path(os.environ.get('FREEROUTING_JAVA') or rt/'jdk-25.0.5.1+2-jre/bin/java.exe').resolve()
        cmd=[java,'-Djava.awt.headless=true','-jar',jar,*base,'--gui.enabled=false',
             '--usage_and_diagnostic_data.disable_analytics=true','--api_server.enabled=false',
             '--user_data_path='+str(wd/'userdata')]
        if restricted:
            check(not any('"' in s or '\n' in s for s in restricted),'invalid layer name')
            rules=wd/'job.rules'
            rules.write_text('(rules PCB job\n (autoroute_settings\n'+''.join(
                '  (layer_rule "'+s+'" (active off))\n' for s in restricted)+' ))\n',encoding='utf8')
            cmd+=['-dr',rules]
    dsn.write_text(text,encoding='utf8')
    dump(wd/'command.json',list(map(str,cmd)))
    execute(cmd,wd,'engine',a.timeout+15)
    check(ses.is_file() and ses.stat().st_size,'missing SES')
    check(pcb.ImportSpecctraSES(board,str(ses)),'SES import failed')
    # Never save the imported board: it may contain omitted or rearranged protected copper.
    result=pcb.LoadBoard(str(file))
    length=0; vias=0; usage=collections.Counter()
    for t in list(board.GetTracks()):
        net=t.GetNetname()
        if net not in nets:continue
        if isinstance(t,pcb.PCB_VIA):
            check(t.TopLayer()==pcb.F_Cu and t.BottomLayer()==pcb.B_Cu,'HDI via needs separate process verification')
            vias+=1
        else:
            name=layers[t.GetLayer()]
            check(name in allowed,'trace on protected layer '+name)
            usage[name]+=1
            check(pcb.ToMM(t.GetWidth())+1e-7>=a.min_width,'trace below specified minimum')
            length+=pcb.ToMM(t.GetLength())
        item=t.Duplicate(); item.SetNet(result.FindNet(net)); result.Add(item)
    check(usage,'no allowed traces imported')
    result.BuildConnectivity()
    pcb.ZONE_FILLER(result).Fill(result.Zones())
    check(pcb.SaveBoard(str(file),result),'candidate write failed')
    verify=pcb.LoadBoard(str(file))
    check(original(verify,nets)==old and components(verify)==parts,'non-target geometry changed')
    check(collections.Counter(geom(t) for t in result.GetTracks())==collections.Counter(geom(t) for t in verify.GetTracks()),'routing readback mismatch')
    after=drc(file,'after')
    eligible=(after['errors']==0 and after['unconnected']<before['unconnected'] and
              after['warnings']<=before['warnings'] and after['excluded']<=before['excluded'] and
              after['ignored']==before['ignored'])
    return dict(engine=engine,candidate=str(file),sha256=digest(file),eligible=eligible,
                after=after,added_mm=round(length,5),vias=vias,segments=dict(usage))
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('board',type=Path);ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--net',action='append',required=True,help='exact net name, repeat as needed')
    ap.add_argument('--layers',required=True,help='comma-separated signal layer names, board order')
    ap.add_argument('--engine',choices=['both','fastroute','freerouting'],default='both')
    ap.add_argument('--passes',type=int,default=15);ap.add_argument('--timeout',type=int,default=180)
    ap.add_argument('--min-width',type=float,default=0)
    ap.add_argument('--pairs',type=Path);ap.add_argument('--tune',type=Path);ap.add_argument('--heights')
    a=ap.parse_args()
    check(0<a.passes<=1000 and a.timeout>0 and math.isfinite(a.min_width) and a.min_width>=0,'invalid budget')
    check(not(a.pairs or a.tune or a.heights) or a.engine=='fastroute','pair/tune options require --engine fastroute')
    check(not(a.pairs or a.tune) or a.heights,'timing options require --heights in mm')
    src=a.board.resolve(strict=True); out=a.out.resolve()
    check(src.suffix=='.kicad_pcb' and pcb.GetBuildVersion().startswith('10.'),'requires KiCad 10 PCB')
    def inputs():
        return {p.name:digest(p) for p in [src,src.with_suffix('.kicad_pro'),src.with_suffix('.kicad_dru')] if p.is_file()}
    fingerprint=inputs(); out.mkdir(parents=True)
    base=copy_design(src,out/'baseline')
    board=pcb.LoadBoard(str(base)); layers=names(board)
    nets=set(a.net);allowed=set(a.layers.split(','))
    check(allowed<=set(layers.values()) and '' not in allowed,'unknown signal layer')
    pads=collections.Counter(p.GetNetname() for f in board.GetFootprints() for p in f.Pads())
    for n in nets:
        check(n and pads[n]>=2,'missing net or too few pads: '+n)
    occupied={t.GetNetname() for t in board.GetTracks()}|{z.GetNetname() for z in board.Zones()}
    check(not occupied.intersection(nets),'existing traces/vias/zones on selected nets: '+str(occupied.intersection(nets)))
    old=original(board,nets);parts=components(board)
    before=drc(base,'before')
    check(before['unconnected']>0,'no unrouted connections')
    trials=[]
    for engine in (['fastroute','freerouting'] if a.engine=='both' else [a.engine]):
        try:trials.append(trial(engine,base,out,a,nets,allowed,old,parts,before))
        except Exception as ex:trials.append(dict(engine=engine,eligible=False,error=str(ex)))
    check(inputs()==fingerprint,'project changed during routing')
    good=sorted([t for t in trials if t['eligible']],key=lambda t:(t['after']['unconnected'],t['after']['warnings'],t['vias'],t['added_mm']))
    best=good[0] if good else None
    code=2 if not best else (1 if best['after']['unconnected'] else 0)
    report=dict(inputs=fingerprint,nets=sorted(nets),signal_layers=sorted(allowed),before=before,trials=trials,
                selected=best['engine'] if best else None,exit_code=code,
                scope='PCB candidates only. No schematic parity, SI, PI or timing sign-off. Source unchanged.')
    dump(out/'summary.json',report)
    print(json.dumps(report,ensure_ascii=False))
    return code
if __name__=='__main__':
    try:sys.exit(main())
    except Exception as ex:print('No validated result: '+str(ex),file=sys.stderr);sys.exit(2)
