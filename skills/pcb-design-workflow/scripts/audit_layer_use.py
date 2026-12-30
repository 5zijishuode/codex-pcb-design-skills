"""Audit saved KiCad 10 fills and straight trace reference projections, read only.
Use the KiCad Python with pcbnew and Shapely 2.1+ (or --pylib). Refill and DRC
on a working copy before running. See references/stack-choice-zh.md for scope.
"""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json, math, sys
from pathlib import Path

def arguments():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument('board', type=Path, help='saved .kicad_pcb')
    a.add_argument('--out', required=True, type=Path, help='output .json file')
    a.add_argument('--ground', default='GND', help='one exact reference net name')
    a.add_argument('--power', default='', help='comma separated exact power net names')
    a.add_argument('--exclude', default='', help='other nets excluded from signal scan, e.g. /SW')
    a.add_argument('--origin', choices=['grid','page'], default='grid')
    a.add_argument('--escape', type=float, default=.31, help='mm beyond same-net drilled lands to exclude')
    a.add_argument('--margin', type=float, default=.15, help='extra mm to check around projected centrelines')
    a.add_argument('--pylib', type=Path, help='local directory containing compatible Shapely 2')
    a.add_argument('--strict', action='store_true', help='exit 2 on GND gaps, missing fills or unsupported signal arcs')
    x = a.parse_args()
    if x.board.suffix.lower() != '.kicad_pcb' or not x.board.is_file():
        a.error('expected an existing .kicad_pcb file')
    if x.out.suffix.lower() != '.json' or x.out.resolve()==x.board.resolve():
        a.error('write to a separate .json report')
    if not x.ground or min(x.margin,x.escape)<0 or not math.isfinite(x.margin+x.escape):
        a.error('nonempty ground and finite nonnegative clearances required')
    return x

def initialize(a):
    global p, sh, pt, line, union
    if a.pylib:
        sys.path.insert(0, str(a.pylib.resolve()))
    else:
        # Only the installed skill can use its adjacent, pre-existing local toolkit.
        root = Path(__file__).resolve().parent.parent
        if root.name=='pcb-design-workflow' and root.parent.name=='skills':
            import os
            vendor = Path(os.environ.get('PCB_SKILL_TOOLS') or root.parent.parent/'tools').resolve()/'cfd'
            if (vendor/'shapely'/'__init__.py').is_file():
                sys.path.append(str(vendor))
    try:
        import pcbnew as p
        import shapely as sh
        from shapely import Point as pt, LineString as line, union_all as union
    except ImportError as e:
        raise SystemExit('Requires KiCad Python + Shapely 2 (--pylib PATH). '+str(e))

def names(text):
    return {s.strip() for s in text.split(',') if s.strip()}

def pieces(geom):
    return [q for q in sh.get_parts(geom) if not q.is_empty and q.area>1e-8]

def mm(x):
    return round(x,6)

def audit(a):
    path = a.board.resolve()
    checksum = sha256(path.read_bytes()).hexdigest()
    board = p.LoadBoard(str(path))
    layers = list(board.GetEnabledLayers().CuStack())
    if len(layers)<2:
        raise SystemExit('needs at least two copper layers')
    if a.origin=='grid':
        o = board.GetDesignSettings().GetGridOrigin()
        ox,oy = o.x,o.y
    else:
        ox,oy = 0,0
    def xy(v):
        return ((v.x-ox)*1e-6,(v.y-oy)*1e-6)
    def coords(v):
        return [mm(x) for x in v]
    def chain(c):
        return [xy(c.CPoint(i)) for i in range(c.PointCount())]
    def shape(q):
        gs=[]
        for i in range(q.OutlineCount()):
            shell=chain(q.COutline(i))
            if len(shell)<3:
                continue
            holes=[chain(q.CHole(i,j)) for j in range(q.HoleCount(i))]
            poly=sh.Polygon(shell,holes)
            # KiCad may emit fractured polygons with doubled zero-area bridges.
            gs.append(poly if poly.is_valid else poly.buffer(0))
        return union(gs)
    def copper(obj,layer):
        q=p.SHAPE_POLY_SET()
        obj.TransformShapeToPolygon(q,layer,0,2000,p.ERROR_INSIDE)
        return shape(q)
    def name(layer):
        return board.GetLayerName(layer)
    g=a.ground
    rails=names(a.power)
    ignore=names(a.exclude)
    if g in rails or ignore & (rails|{g}):
        raise SystemExit('ground, power and other exclusions must be disjoint')
    selected={g}|rails
    unknown=[n for n in sorted(selected|ignore) if not board.FindNet(n)]
    if unknown:
        raise SystemExit('unknown net name(s), check hierarchy prefix: '+', '.join(unknown))
    pairs=[(u,v) for i,u in enumerate(layers) for v in layers[max(0,i-1):i]+layers[i+1:i+2]]
    holes=defaultdict(list)
    pads=defaultdict(list)
    connections=defaultdict(list)
    escape=defaultdict(list)
    traces=defaultdict(list)
    zones=defaultdict(list)
    ordinary=defaultdict(list)
    layer_type={0:'signal',1:'power',2:'mixed',3:'jumper'}
    lengths=defaultdict(Counter)
    segments=[]
    arcs=[]
    empty=[]
    all_zones=[]
    drilled=[]
    for f in board.GetFootprints():
        for pad in f.Pads():
            n=pad.GetNetname()
            hole=pad.GetDrillSizeX()>0
            if hole:
                q=p.SHAPE_POLY_SET()
                pad.TransformHoleToPolygon(q,0,1500,p.ERROR_OUTSIDE)
                drill=shape(q)
                for l in layers:
                    holes[l].append(drill)
            if not n or (not hole and n not in selected):
                continue
            tag=f.GetReference()+'.'+pad.GetNumber()
            for l in layers:
                if not pad.IsOnLayer(l):
                    continue
                land=copper(pad,l)
                if n in selected:
                    pads[l,n].append(land)
                    if hole and pad.GetAttribute()==p.PAD_ATTRIB_PTH:
                        connections[l,n].append((tag,land,coords(xy(pad.GetPosition()))))
                elif hole:
                    escape[l,n].append(land)
    for t in board.GetTracks():
        n=t.GetNetname()
        if t.GetClass()=='PCB_VIA':
            pos=xy(t.GetPosition())
            drill=pt(pos).buffer(t.GetDrillValue()/2e6,quad_segs=32)
            span=[l for l in layers if t.IsOnLayer(l)]
            for l in span:
                holes[l].append(drill)
                land=pt(pos).buffer(t.GetWidth(l)/2e6,quad_segs=32)
                if n in selected:
                    pads[l,n].append(land)
                    connections[l,n].append(('via',land,coords(pos)))
                elif n:
                    escape[l,n].append(land)
            drilled.append(dict(net=n,xy=coords(pos),layers=[name(l)for l in span]))
            continue
        l=t.GetLayer()
        lengths[l][n]+=t.GetLength()/1e6
        if n in selected:
            traces[l,n].append(copper(t,l))
        elif n not in ignore:
            if t.GetClass()!='PCB_TRACK':
                arcs.append(dict(net=n,layer=name(l),uuid=t.m_Uuid.AsString()))
            else:
                segments.append((n,l,line([xy(t.GetStart()),xy(t.GetEnd())])))
    for z in board.Zones():
        if z.GetIsRuleArea():
            continue
        n=z.GetNetname()
        for l in layers:
            if not z.IsOnLayer(l):
                continue
            geom=shape(z.GetFilledPolysList(l))
            td=bool(z.IsTeardropArea())
            if not td:
                item=dict(layer=name(l),net=n,label=z.GetZoneName(),priority=z.GetAssignedPriority(),
                          pre_drill_fill_mm2=mm(geom.area),polygons=len(pieces(geom)))
                all_zones.append(item)
                if geom.is_empty or not z.IsFilled():
                    empty.append(item)
                ordinary[l,n].append(geom)
            if n in selected:
                zones[l,n].append(geom)
    report=dict(board_sha256=checksum,kicad=p.GetBuildVersion(),origin=a.origin,origin_page_mm=[ox/1e6,oy/1e6],
                ground=g,power=sorted(rails),other_exclusions=sorted(ignore),escape_mm=a.escape,
                margin_mm=a.margin,via_count=len(drilled),zones=all_zones,empty_or_unfilled=empty,
                unscanned_signal_objects=arcs,layer_use=[],references=[])
    refs={}
    for i,l in enumerate(layers):
        hole=union(holes[l])
        row=dict(physical=i+1,id=l,layer=name(l),type=layer_type.get(board.GetLayerType(l),'other'),
                 routed_mm={n:mm(v) for n,v in sorted(lengths[l].items())},pours={},planes={})
        report['layer_use'].append(row)
        for (k,n),gs in ordinary.items():
            if k==l:
                row['pours'][n]=mm(union(gs).difference(hole).area)
        for n in sorted(selected):
            key=(l,n)
            fill=union(zones[key])
            metal=union([fill,*pads[key],*traces[key]]).difference(hole)
            refs[key]=metal
            if metal.is_empty:
                continue
            parts=[]
            for piece in sorted(pieces(metal),key=lambda x:-x.area):
                if fill.is_empty or not piece.intersects(fill):
                    continue
                ints=[(nm,loc) for nm,land,loc in connections[key] if piece.intersects(land)]
                parts.append(dict(area_mm2=mm(piece.area),through_contacts=len(ints),
                         vias=[loc for nm,loc in ints if nm=='via'],pth=[nm for nm,loc in ints if nm!='via'],
                         bounds_mm=[mm(v) for v in piece.bounds]))
            row['planes'][n]=dict(copper_mm2=mm(metal.area),fill_components=parts)
    relief={k:union(v).buffer(a.escape) for k,v in escape.items()}
    for l,r in pairs:
        if not any(m==l for _,m,_ in segments):
            continue
        gd=refs[r,g]
        pw=union([refs[r,n] for n in sorted(rails)])
        stable=gd.buffer(-a.margin,quad_segs=4) if a.margin else gd
        bynet=defaultdict(Counter)
        intervals=[]
        for n,m,s in segments:
            if m!=l:
                continue
            rest=s.difference(relief[m,n]) if (m,n) in relief else s
            if rest.is_empty or rest.length<1e-6:
                continue
            gaps=rest.difference(gd)
            stat=bynet[n]
            stat['checked_mm']+=rest.length
            stat['outside_gnd_mm']+=gaps.length
            stat['outside_gnd_and_power_mm']+=gaps.difference(pw).length
            stat['outside_margin_mm']+=rest.difference(stable).length
            for q in sh.get_parts(gaps):
                if q.length<=.0001:
                    continue
                intervals.append(dict(net=n,mm=mm(q.length),start=coords(q.coords[0]),end=coords(q.coords[-1]),
                                 adjacent_power=[k for k in sorted(rails) if q.intersection(refs[r,k]).length>.0001]))
        keys=['checked_mm','outside_gnd_mm','outside_gnd_and_power_mm','outside_margin_mm']
        report['references'].append(dict(signal_layer=name(l),adjacent=name(r),
                 **{k:mm(sum(row[k] for row in bynet.values())) for k in keys},
                 by_net={n:{k:mm(v[k])for k in keys} for n,v in sorted(bynet.items())},
                 gaps=sorted(intervals,key=lambda x:-x['mm'])))
    report['scope']=[
        'Saved fills only. Refill, DRC, check stack and inspect thermal relief and current paths separately.',
        'Ground copper around a single drilled land may be just its annulus. Inspect small components against filled artwork.',
        'One adjacent layer per row. Copper = zone + pads + tracks + vias minus drills. Graphics and footprint zones excluded.',
        'Pour areas exclude teardrops. Fill components include touching copper and count plated contact footprints, not independent paths.',
        'Straight track centrelines outside same-net drilled land plus escape. Margin is radial clearance from centre, not trace edge.',
        'Power overlap is not proof of a return path. Check plane continuity, reference changes, stitching and decoupling independently.',
        'Check custom padstacks, removed unused lands, blind/buried holes, curved traces, slots and cut-outs in KiCad.',
        'No impedance, coupling, EMI, temperature, safety limit or current rating is derived.']
    if sha256(path.read_bytes()).hexdigest()!=checksum:
        raise SystemExit('board changed during audit, discard results and run again')
    return report

def main():
    a=arguments()
    initialize(a)
    result=audit(a)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    for r in result['references']:
        print(r['signal_layer'],'->',r['adjacent'],'checked',r['checked_mm'],'outside GND',r['outside_gnd_mm'],
              'outside GND+power',r['outside_gnd_and_power_mm'],'mm')
    print('empty/unfilled',len(result['empty_or_unfilled']),'unscanned',len(result['unscanned_signal_objects']))
    if a.strict and (result['empty_or_unfilled'] or result['unscanned_signal_objects'] or
                     any(r['outside_gnd_mm']>.0001 for r in result['references'])):
        sys.exit(2)
if __name__=='__main__':
    main()
