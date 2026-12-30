"""Read saved KiCad PCB geometry. Write review candidates only, never change a board.
Run with KiCad's Python + pcbnew. Coordinates in mm, y downward.
"""
import argparse
from collections import Counter,defaultdict
from hashlib import sha256
from itertools import combinations
import json
from math import atan2, degrees, dist, sqrt
from pathlib import Path

UNIT=1000000
TILE=4*UNIT
def bins(x,y,u,v):
    for i in range(min(x,u)//TILE,max(x,u)//TILE+1):
        for j in range(min(y,v)//TILE,max(y,v)//TILE+1):
            yield i,j

def sub(a,b):
    return a[0]-b[0],a[1]-b[1]

def cross(a,b):
    return a[0]*b[1]-a[1]*b[0]

def length45(a,b):
    x,y=map(abs,sub(a,b))
    return (max(x,y)+(sqrt(2)-1)*min(x,y))/UNIT

def direction(a,b):
    x,y=sub(b,a)
    return round(degrees(atan2(y,x))%360,5)

def angle(a,b):
    return abs(((a-b)+180)%360-180)

def on(a,b,q):
    return (cross(sub(b,a),sub(q,a))==0 and min(a[0],b[0])<=q[0]<=max(a[0],b[0])
            and min(a[1],b[1])<=q[1]<=max(a[1],b[1]))

def graph(lines,through):
    """Split at internal end points, actual same-net junctions and via/pad centres.
    All arithmetic before a line-line division uses integer nanometres.
    """
    spatial=defaultdict(list)
    cut=[{a,b} for a,b,*_ in lines]
    for i,(a,b,*_) in enumerate(lines):
        candidate=set()
        for tile in bins(*a,*b):
            candidate.update(spatial[tile])
            spatial[tile].append(i)
        r=sub(b,a)
        for j in candidate:
            c,d,*_=lines[j]
            s=sub(d,c);k=cross(r,s);diff=sub(c,a)
            if k==0:
                if cross(diff,r):continue
                for q in [a,b,c,d]:
                    if on(a,b,q) and on(c,d,q):
                        cut[i].add(q);cut[j].add(q)
            else:
                u=cross(diff,s)/k;v=cross(diff,r)/k
                if 0<=u<=1 and 0<=v<=1:
                    q=(round(a[0]+u*r[0]),round(a[1]+u*r[1]))
                    cut[i].add(q);cut[j].add(q)
    for q in through:
        for i in spatial.get((q[0]//TILE,q[1]//TILE),[]):
            if on(lines[i][0],lines[i][1],q):cut[i].add(q)
    adj=defaultdict(set);edges=defaultdict(list);zero=[]
    for i,(a,b,w,locked) in enumerate(lines):
        if a==b:zero.append(a);continue
        nodes=sorted(cut[i])
        for u,v in zip(nodes,nodes[1:]):
            adj[u].add(v);adj[v].add(u)
            edges[u,v].append((w,locked))
    return adj,edges,zero

def scan(lines,through,anchor,xy,net,layer,details):
    adj,edges,zero=graph(lines,through)
    anchors={q:anchor(q) for q in adj}
    def rec(category,**obj):
        details[category].append(dict(net=net,layer=layer,**obj))
    def edge(a,b):
        return tuple(sorted((a,b)))
    def locked(ids):
        return any(lock for k in ids for _,lock in edges[k])
    for q in zero:rec('zero_length',xy=xy(q))
    for k,items in edges.items():
        if len(items)>1:
            rec('overlap',path=[xy(k[0]),xy(k[1])],length_mm=round(dist(*k)/UNIT,5),
                widths_mm=sorted(w for w,_ in items),locked=locked([k]))
    stops=set()
    for q,ends in sorted(adj.items()):
        if anchors[q] or len(ends)!=2:stops.add(q)
        if len(ends)<2:continue
        turn=min(angle(direction(q,a),direction(q,b)) for a,b in combinations(ends,2))
        item=dict(xy=xy(q),included_deg=round(turn,4),ends=len(ends),
                  anchor=anchors[q],locked=locked([edge(q,a) for a in ends]))
        if len(ends)>2:
            if turn<89.99:rec('acute_branch',**item)
            else:rec('junction',**item)
        elif turn<=90.01:
            kind='at_contact' if anchors[q] else ('right_angle' if turn>=89.99 else 'acute')
            rec(kind,**item)
        elif turn>=179.99 and not anchors[q]:
            widths={w for a in ends for w,_ in edges[edge(a,q)]}
            if len(widths)==1:rec('straight_split',**item)
    seen=set()
    for start in sorted(stops):
        for first in sorted(adj[start]):
            if edge(start,first) in seen:continue
            current=[start,first];seen.add(edge(start,first))
            while current[-1] not in stops:
                end=current[-1]
                nxt=next(q for q in adj[end] if q!=current[-2])
                if edge(end,nxt) in seen:break
                seen.add(edge(end,nxt));current.append(nxt)
            links=list(zip(current,current[1:]))
            directions=[direction(a,b) for a,b in links]
            moves=[v for i,v in enumerate(directions) if not i or angle(v,directions[i-1])>.01]
            if len(moves)<2:continue
            length=sum(dist(a,b)/UNIT for a,b in links)
            direct=length45(current[0],current[-1])
            extra=length-direct
            changes=len(moves)-1
            is45=all(abs(d/45-round(d/45))<.0001 for d in moves)
            delta=tuple(map(abs,sub(current[0],current[-1])))
            minimum=0 if min(delta)==0 or delta[0]==delta[1] else 1
            kinds=[]
            if current[-1]==current[0]:kinds.append('closed')
            if is45:
                if extra>.2:kinds.append('longer_than_45_template')
                if changes>=minimum+2:kinds.append('extra_turns')
                if changes>1 and any(angle(u,v)>90.01 for u,v in combinations(moves,2)):
                    kinds.append('reversal')
            if not kinds:continue
            rec('review_paths',reasons=kinds,bends=changes,length_mm=round(length,5),
                template_mm=round(direct,5) if is45 else None,excess_mm=round(extra,5) if is45 else None,
                start=anchors[start],end=anchors[current[-1]],path=[xy(q) for q in current],
                locked=locked([edge(a,b) for a,b in links]))
    # Self-contained loops without pads or junctions have no natural chain endpoint.
    if len(seen)<len(edges):
        rec('unanchored_cycle',unvisited_segments=len(edges)-len(seen))

def audit(filename,origin):
    import pcbnew as p
    filename=Path(filename).resolve()
    h=sha256(filename.read_bytes()).hexdigest()
    board=p.LoadBoard(str(filename))
    if not board:raise RuntimeError('Cannot load board')
    def pos(v):return int(v.x),int(v.y)
    o=(0,0)
    if origin=='grid':
        o=pos(board.GetDesignSettings().GetGridOrigin())
    elif origin=='aux':
        o=pos(board.GetDesignSettings().GetAuxOrigin())
    def xy(q):return [round((q[i]-o[i])/UNIT,6) for i in (0,1)]
    def group(item):
        code=item.GetNetCode()
        return code if code>0 else ('unassigned',str(item.m_Uuid.AsString()))
    groups=defaultdict(list);holes=defaultdict(list);pads=defaultdict(list)
    endpoints=defaultdict(set);names={};enabled=Counter()
    counts=Counter();net_len=defaultdict(float);alltd=Counter();td_layers=Counter()
    for t in board.GetTracks():
        typ=t.GetClass();key=group(t);names[key]=t.GetNetname() or '(no net)'
        if typ=='PCB_VIA':
            counts['vias']+=1;holes[key].append(t)
            if t.GetTeardropsEnabled():enabled['via']+=1
            continue
        l=t.GetLayer();entry=(key,l)
        net_len[names[key]]+=t.GetLength()/UNIT
        if getattr(t,'GetTeardropsEnabled',lambda:False)():enabled['track']+=1
        if typ!='PCB_TRACK':
            counts['other_or_arc']+=1
            endpoints[entry].update((pos(t.GetStart()),pos(t.GetEnd())))
            continue
        counts['straight_segments']+=1
        groups[entry].append((pos(t.GetStart()),pos(t.GetEnd()),round(t.GetWidth()/UNIT,6),bool(t.IsLocked())))
    for f in board.GetFootprints():
        for pad in f.Pads():
            if pad.GetNetCode()<=0:continue
            pads[group(pad)].append((f.GetReference()+'.'+pad.GetNumber(),pad))
            if pad.GetTeardropsEnabled():
                enabled['pth' if pad.GetDrillSizeX() else 'smd']+=1
    for z in board.Zones():
        if z.GetIsRuleArea() or not z.IsTeardropArea():continue
        counts['native_td']+=1;layer=z.GetLayer()
        if z.HasFilledPolysForLayer(layer) and z.GetFilledPolysList(layer).OutlineCount()>0:
            counts['filled_td']+=1
            td_layers[str(board.GetLayerName(layer))]+=1
            alltd[z.GetNetname()]+=1
    details=defaultdict(list)
    for k in ('right_angle','acute','acute_branch','overlap','zero_length','junction','straight_split','at_contact','review_paths','unanchored_cycle'):
        details[k]=[]
    for (key,l),lines in groups.items():
        bounds=defaultdict(list);through=set(endpoints[(key,l)])
        for ref,pad in pads[key]:
            if not pad.IsOnLayer(l):continue
            through.add(pos(pad.GetPosition()))
            r=pad.GetBoundingBox()
            for j in bins(r.GetLeft(),r.GetTop(),r.GetRight(),r.GetBottom()):
                bounds[j].append((ref,pad))
        vias={}
        for t in holes[key]:
            if t.IsOnLayer(l):vias[pos(t.GetPosition())]='via'
        through.update(vias)
        def anchor(q):
            for ref,pad in bounds.get((q[0]//TILE,q[1]//TILE),[]):
                if pad.HitTest(p.VECTOR2I(*q)):return ref
            if q in vias:return 'via'
            if q in endpoints[(key,l)]:return 'arc_or_other_endpoint'
            return ''
        scan(lines,through,anchor,xy,names[key],str(board.GetLayerName(l)),details)
    for k,v in details.items():
        counts[k]=len(v)
        v.sort(key=lambda t:(t['net'],t['layer'],t.get('xy',[]),t.get('path',[])))
    details['review_paths'].sort(key=lambda t:(-(t['excess_mm'] or 0),-t['bends']))
    counts['native_td']+=0;counts['filled_td']+=0
    assert sha256(filename.read_bytes()).hexdigest()==h
    return dict(board=filename.name,sha256=h,kicad=p.GetBuildVersion(),
                coordinates=dict(unit='mm',origin=origin,origin_page_mm=[v/UNIT for v in o],y='down'),
                counts=dict(counts),teardrops=dict(enabled=dict(enabled),filled_by_layer=dict(td_layers),
                filled_by_net=dict(sorted(alltd.items()))),length_mm=round(sum(net_len.values()),5),
                lengths_by_net_mm={n:round(z,5) for n,z in sorted(net_len.items())},details=dict(details),
                scope='Saved geometry, straight same-net same-layer centrelines. Pad/via contacts and branches are separate. Arc endpoints stop analysis. The 45-degree distance ignores obstacles, tuning and return paths. No write, no DRC, no automatic rerouting.')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('board',type=Path)
    ap.add_argument('--origin',choices=['page','grid','aux'],default='page')
    ap.add_argument('--out',type=Path,help='Write JSON outside the board file. Without --out print JSON.')
    ap.add_argument('--check-bends',action='store_true',help='Exit 2 on free right/acute bends, acute branches, overlap or zero length')
    ap.add_argument('--check-teardrops',action='store_true',help='Exit 3 when no native filled teardrops or native areas lack a fill')
    a=ap.parse_args()
    if a.board.suffix.lower()!='.kicad_pcb' or not a.board.is_file():ap.error('Specify a .kicad_pcb file')
    if a.out and (a.out.suffix.lower()!='.json' or a.out.resolve()==a.board.resolve() or (a.out.exists() and a.out.samefile(a.board))):ap.error('Output must be a separate .json')
    data=audit(a.board,a.origin)
    payload=json.dumps(data,ensure_ascii=False,indent=2)
    if a.out:
        a.out.parent.mkdir(parents=True,exist_ok=True)
        a.out.write_text(payload+'\n',encoding='utf8')
        print(json.dumps(data['counts'],ensure_ascii=False))
    else:print(payload)
    c=data['counts']
    if a.check_bends and any(c[k] for k in ('right_angle','acute','acute_branch','zero_length','overlap')):raise SystemExit(2)
    if a.check_teardrops and (not c['filled_td'] or c['filled_td']!=c['native_td']):raise SystemExit(3)

if __name__=='__main__':main()
