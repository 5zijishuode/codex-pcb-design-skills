"""Measure physical assembly evidence and compare independently specified pin expectations. KiCad 10."""
from pathlib import Path
import argparse,csv,hashlib,json,sys
import pcbnew as k

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):
    sig=digest(path)
    b=k.LoadBoard(str(path))
    if not b or sig!=digest(path):raise ValueError('板文件读取失败或已改变')
    data={}
    for f in b.GetFootprints():
        ref=f.GetReference()
        if not ref or ref in data or '?' in ref:raise ValueError('请处理空位号、重复位号或未编号封装 '+ref)
        side='B' if f.IsFlipped() else 'F'
        pos=f.GetPosition()
        label=f.Reference()
        is_silk=label.GetLayer() in (k.F_SilkS,k.B_SilkS)
        shown=label.IsVisible() and is_silk
        pads={}
        for pad in f.Pads():
            if pad.GetNumber():pads.setdefault(pad.GetNumber(),[]).append(pad.GetNetname())
        data[ref]=dict(value=f.GetValue(),footprint=':'.join(filter(None,[str(f.GetFPID().GetLibNickname()),str(f.GetFPID().GetLibItemName())])) or '未标识库封装',side=side,
           x_mm=k.ToMM(pos.x),y_mm=k.ToMM(pos.y),angle_deg=f.GetOrientationDegrees(),
           dnp=f.IsDNP(),excluded_bom=f.IsExcludedFromBOM(),excluded_pos=f.IsExcludedFromPosFiles(),
           ref_silk=shown,ref_layer=label.GetLayerName(),ref_angle_deg=label.GetTextAngleDegrees(),
           pads={p:sorted(a) for p,a in pads.items()})
    if not data:raise ValueError('没有可复核的器件')
    return sig,data

def review(board,old,checks,out):
    sig,parts=load(board)
    before=None;changes=[]
    if old:
        before,prev=load(old)
        for ref in sorted(set(parts)|set(prev)):
            if ref not in parts or ref not in prev:
                changes.append([ref,'新增' if ref in parts else '移除'])
            else:
                fields=[f for f,v in parts[ref].items() if v!=prev[ref][f]]
                if fields:changes.append([ref,fields])
    items=json.loads(checks.read_text(encoding='utf-8-sig')) if checks else []
    if not isinstance(items,list) or (checks and not items):raise ValueError('请提供非空的预期连接列表')
    results=[]
    for q in items:
        if set(q)!={'ref','pad','net','source'} or not all(isinstance(v,str) and v.strip() for v in q.values()):
            raise ValueError('每个预期均须给出位号、焊盘号、网络名及独立依据')
        nets=parts.get(q['ref'],{}).get('pads',{}).get(q['pad'])
        result='待验证' if not nets else '符合指定网络' if set(nets)=={q['net']} else '连接不符'
        results.append(dict(**q,actual=nets,status=result))
    code=2 if any(q['status']=='待验证' for q in results) else int(any(q['status']=='连接不符' for q in results))
    doc=dict(board_sha256=sig,base_sha256=before,components=parts,component_changes=changes,
        expectations=results,exit_code=code,scope='板文件默认装配属性，仅核对指定连接与元件字段。不能证明通断、电路功能、丝印可读或指定装配变体。')
    out.mkdir(parents=True,exist_ok=False)
    (out/'evidence.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2),encoding='utf8')
    with (out/'assembly.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow('位号 值 封装 板面 页面X_mm 页面Y_mm 角度 不装配 排除BOM 排除坐标 位号在丝印层且启用 位号图层 位号角度'.split())
        def safe(v):
            return "'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v
        for ref,v in sorted(parts.items()):
            w.writerow([safe(ref)]+[safe(x) for field,x in v.items() if field!='pads'])
    lines=['# 装配与关键连接复核','',doc['scope'],'',f'读回 {len(parts)} 个封装。'+(f'相对基准版有 {len(changes)} 个封装的受检字段变化。' if old else '未提供对照版。'),
       '未启用丝印位号的封装请结合装配图和自定义标识复查。CSV 使用 KiCad 页面坐标，不可直接作为贴片机坐标。','']
    if old:
        for ref,fields in changes:lines.append('- '+ref+'　'+str(fields))
    for q in results:
        lines.append('- '+q['ref']+'.'+q['pad']+'　预期 '+q['net']+'　读回 '+str(q['actual'])+'　'+q['status']+'　依据 '+q['source'])
    if not results:lines.append('缺少独立预期连接，未核对功能引脚。')
    (out/'review.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    print(lines[4],len(results),'项预期连接')
    return code

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('pcb',type=Path)
    for arg in ('base','expect','out'):p.add_argument('--'+arg,type=Path,required=arg=='out')
    a=p.parse_args()
    try:sys.exit(review(a.pcb,a.base,a.expect,a.out))
    except Exception as e:print('待验证',e,file=sys.stderr);sys.exit(2)
