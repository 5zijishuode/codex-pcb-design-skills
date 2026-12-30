"""Compact package model with prescribed board and case boundaries and variable dissipation."""
from common import *
def run(c,base,out):
    r1,r2=positive(c['r_jb_KW']),positive(c['r_jc_KW'])
    cap=positive(c['Cj_JK']);t=0.;temp=float(c['initial_C'])
    tau=cap/(1/r1+1/r2);pts=[(0,temp)];segments=[]
    for v in c['profile']:
        dt=positive(v['duration_s']);p=float(v['W']);tb=float(v['board_C']);tc=float(v['case_C'])
        must(p>=0 and all(map(math.isfinite,[p,tb,tc,temp])) and min(tb,tc,temp)>-273.15,'invalid thermal profile')
        eq=(p+tb/r1+tc/r2)*tau/cap
        ts=np.unique(np.r_[np.linspace(0,dt,81),np.linspace(0,min(dt,9*tau),81)])[1:]
        for step in ts:pts.append((t+step,eq+(temp-eq)*math.exp(-step/tau)))
        t+=dt;temp=pts[-1][1]
        segments.append(dict(end_s=t,steady_C=eq,end_C=temp))
    must(segments,'empty thermal profile')
    a=np.array(pts);peak=float(a[:,1].max());idx=int(a[:,1].argmax())
    np.savetxt(out/'junction.csv',a,header='time_s,Tj_C',comments='',delimiter=',')
    chart(out/'junction.png',str(c['ref'])+'  ·  结温响应',[(a[:,0],a[:,1],'结温 (°C)')],'时间 (s)')
    m=float(c['limit_C'])-peak if 'limit_C' in c else None
    return dict(ref=c['ref'],peak_C=peak,peak_s=float(a[idx,0]),tau_s=tau,segments=segments,margin_C=m,
                over_budget=m is not None and m<0,warnings=[] if m is not None else ['未给结温限值'])
