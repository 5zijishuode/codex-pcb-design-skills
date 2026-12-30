"""Read-only KiCad 10 board metrics. Use together with native DRC and engineering review."""
import argparse, hashlib, json, math, sys
from pathlib import Path
import pcbnew as k

def require(ok, msg):
    if not ok: raise ValueError(msg)

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def run(board_path, cfg):
    require(board_path.suffix.lower()=='.kicad_pcb','需要 KiCad PCB')
    sig=sha(board_path)
    b=k.LoadBoard(str(board_path))
    require(b and sig==sha(board_path),'读板失败或文件已变化')
    values={};pads={}
    def net(n):
        return values.setdefault(n,dict(track_mm=0.0,min_width_mm=None,vias=0,layers=set(),pads=0,neck_xy_mm=None))
    def xy(p):
        return [k.ToMM(p.x), k.ToMM(p.y)]
    for f in b.GetFootprints():
        for p in f.Pads():
            n=p.GetNetname()
            if n:net(n)['pads']+=1
            pads.setdefault((f.GetReference(),p.GetNumber()),[]).append((xy(p.GetPosition()),n))
    for t in b.GetTracks():
        if not t.GetNetname():continue
        row=net(t.GetNetname())
        if t.GetClass()=='PCB_VIA':
            row['vias']+=1
            continue
        require(t.GetClass() in ('PCB_TRACK','PCB_ARC'),'未知走线类型')
        row['layers'].add(t.GetLayerName())
        row['track_mm']+=k.ToMM(t.GetLength())
        width=k.ToMM(t.GetWidth())
        if row['min_width_mm'] is None or width<row['min_width_mm']:
            row['min_width_mm']=width
            row['neck_xy_mm']=xy(t.GetStart())
    for row in values.values():
        row['layers']=sorted(row['layers'])
        row['track_mm']=round(row['track_mm'],6)
    rules=cfg.get('checks',[])
    require(set(cfg)<= {'checks'} and isinstance(rules,list),'需要 checks 列表')
    results=[]
    for q in rules:
        require(isinstance(q,dict) and set(q)<=set('metric net pads source limit'.split()),'检查字段未知')
        m=q['metric'];limit=q['limit']
        require(type(limit) in (int,float) and math.isfinite(limit) and limit>=0 and str(q.get('source') or '').strip(),'缺少有效目标或来源')
        v=None;target=None
        if m=='pad_distance_mm':
            pair=q['pads']
            require(len(pair)==2 and all(isinstance(a,list) and len(a)==2 for a in pair) and pair[0]!=pair[1] and 'net' not in q,'需要两个不同的位号和焊盘号')
            hits=[pads.get(tuple(a),[]) for a in pair]
            target=' / '.join('.'.join(a) for a in pair)
            if all(len(h)==1 for h in hits):
                v=round(math.dist(hits[0][0][0],hits[1][0][0]),6)
        else:
            require(m in ('min_width_mm','track_mm','vias') and 'pads' not in q,'检查指标无效')
            target=q['net']
            row=values.get(target)
            if row and (row['layers'] or (m=='vias' and row['vias'])):v=row[m]
        bad=v is not None and (v<limit if m=='min_width_mm' else v>limit)
        results.append(dict(**q,target=target,value=v,status='待验证' if v is None else '不满足' if bad else '满足该项'))
    code=2 if any(x['value'] is None for x in results) else int(any(x['status']=='不满足' for x in results))
    return dict(sha256=sig,version=k.GetBuildVersion(),layers=b.GetCopperLayerCount(),nets=values,results=results,exit_code=code)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('pcb',type=Path);ap.add_argument('--rules',type=Path)
    ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args()
    try:
        cfg=json.loads(a.rules.read_text(encoding='utf-8-sig')) if a.rules else {}
        doc=run(a.pcb.resolve(strict=True),cfg)
        a.out.mkdir(parents=True,exist_ok=False)
        (a.out/'geometry.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2),encoding='utf8')
        lines=['# PCB 几何复核','',f"KiCad {doc['version']}，{doc['layers']} 层。板文件 SHA256 为 `{doc['sha256']}`。",'',
               '长度为全网各段与圆弧总和，含分支，未计孔深。最小线宽只统计布线段。坐标采用 KiCad 页面坐标，单位 mm。焊盘中心直线距离只用于布局筛查。','',
               '须另查回流、连通、实铜、时序和制造约束。无检查目标时只列测量值。','']
        def clean(x):return str(x).replace('|','/').replace('\n',' ').replace('<','&lt;').replace('>','&gt;')
        if doc['results']:
            lines+=['|对象|指标|目标|读回|结论|要求来源|','|---|---|---|---|---|---|']
            for item in doc['results']:
                tag={'min_width_mm':'最小线宽 mm','track_mm':'总线长 mm','vias':'过孔数','pad_distance_mm':'焊盘中心距 mm'}[item['metric']]
                op='≥' if item['metric']=='min_width_mm' else '≤'
                lines.append('|'+ '|'.join(map(clean,[item['target'],tag,op+str(item['limit']),item['value'] if item['value'] is not None else '缺测',item['status'],item['source']]))+'|')
        lines+=['','|网络|焊盘数|布线层|总线长 mm|过孔数|最小线宽 mm|最窄段起点 mm|','|---|---|---|---|---|---|---|']
        for n,row in sorted(doc['nets'].items()):
            lines.append('|'+ '|'.join(map(clean,[n,row['pads'],', '.join(row['layers']) or '无',row['track_mm'],row['vias'],row['min_width_mm'] or '无',row['neck_xy_mm'] or '无']))+'|')
        (a.out/'geometry.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
        return doc['exit_code']
    except Exception as e:
        print('待验证',e,file=sys.stderr)
        return 2
if __name__=='__main__': sys.exit(main())
