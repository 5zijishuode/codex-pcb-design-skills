"""Matched channel SI with scikit-rf. RLGC in SI units, or measured s2p / paired s4p."""
from common import *
import skrf as rf
from scipy.signal import max_len_seq

def channel(c,base):
    ref=positive(c['reference_ohm'])
    if 'touchstone' in c:
        path=(base/c['touchstone']).resolve(strict=True)
        n=rf.Network(str(path))
        must(n.nports in (2,4),'expected 2 or 4 port')
        must(n.f.size>=4 and np.all(np.diff(n.f)>0) and n.f[0]>=0,'invalid frequency axis')
        n.renormalize(ref)
        mode='single-ended';cross=None
        if n.nports==4:
            ports=c['ports_inP_inN_outP_outN']
            must(sorted(ports)==[1,2,3,4],'invalid differential pair mapping')
            n.renumber([i-1 for i in ports],[0,1,2,3]);n.se2gmm(p=2)
            mode='differential';cross=float(np.max(np.abs(n.s[:,3,0])))
        return n,mode,cross
    r=c['rlgc'];z=positive(r['length_m'])
    must(32<=int(r.get('points',2049))<=200001,'invalid frequency point count')
    f=np.linspace(0,positive(r['max_Hz']),int(r.get('points',2049)))
    must(32<=len(f)<=200001,'frequency point count outside 32..200001')
    R=float(r['R_ohm_m']);L=positive(r['L_H_m']);G=float(r['G_S_m']);C=positive(r['C_F_m'])
    must(R>=0 and G>=0,'negative R or G')
    Z=R+2j*np.pi*f*L;Y=G+2j*np.pi*f*C
    g=np.sqrt(Z*Y)*z
    m=np.ones_like(g);np.divide(np.sinh(g),g,out=m,where=abs(g)>0)
    A=np.cosh(g);B=Z*z*m;C1=Y*z*m
    den=2*A+B/ref+C1*ref
    s=np.empty((len(f),2,2),complex)
    s[:,0,0]=s[:,1,1]=(B/ref-C1*ref)/den
    s[:,1,0]=s[:,0,1]=2/den
    return rf.Network(frequency=rf.Frequency.from_f(f,unit='hz'),s=s,z0=ref),'RLGC',None

def eye_sim(c,f,t,out):
    rate=positive(c['bit_rate_bps']);rise=positive(c['rise_s']);amp=positive(c['swing_V'])
    must(f[0]==0 and abs(t[0].imag)<1e-6,'eye requires a measured or modelled real DC point')
    must(f[-1]>=max(3*rate,.8/rise),'insufficient channel bandwidth for selected eye')
    must(np.max(np.diff(f))<rate/4,'frequency grid too sparse for eye')

    must(np.max(abs(np.angle(t[1:]*t[:-1].conj())))<2.6,'phase undersampled')
    bits=np.tile(max_len_seq(7)[0],8)
    spb=64
    vin=np.repeat(bits.astype(float)*amp,spb)
    freq=np.fft.rfftfreq(len(vin),d=1/(spb*rate))
    sig=rise/2.563103
    H=np.interp(freq,f,t.real,right=0)+1j*np.interp(freq,f,t.imag,right=0)
    outsignal=np.fft.irfft(np.fft.rfft(vin)*H*np.exp(-.5*(2*np.pi*freq*sig)**2),len(vin))
    # Periodic steady state. Align integer UI by cross-correlation, then report the largest sampled eye.
    y=outsignal.reshape(-1,spb)
    corr=np.fft.ifft(np.fft.fft(y.mean(1))*np.fft.fft(bits.astype(float)).conj()).real
    lag=int(corr.argmax())
    options=[]
    for delay in [lag-1,lag,lag+1]:
        bit=np.roll(bits,delay)
        gap=y[bit==1].min(axis=0)-y[bit==0].max(axis=0)
        options.append((float(gap.max()),delay,gap))
    gap,delay,gaps=max(options,key=lambda x:x[0])
    best=int(np.argmin(np.where(gaps>=gap-1e-7*amp,np.abs(np.arange(spb)-spb*.5),np.inf)))
    frame=np.roll(outsignal,spb//2-best)
    traces=np.column_stack([frame.reshape(-1,spb),np.roll(frame,-spb).reshape(-1,spb)])
    np.savetxt(out/'eye.csv',traces[:127],delimiter=',',fmt='%.9g')
    chart(out/'eye.png','匹配终端 · PRBS7 眼图',[(np.arange(2*spb)/spb,traces[:127],'幅值  /  V')],'时间  /  UI',True)
    return dict(vertical_opening_V=gap,sample_phase_UI=best/spb,aligned_delay_UI_mod127=delay%127,
                samples_per_UI=spb,pattern='periodic PRBS7, Gaussian edges, matched reference; no jitter or receiver model')

def run(c,base,out):
    must(('rlgc' in c)!=('touchstone' in c),'choose exactly one channel input')
    n,mode,cross=channel(c,base)
    must(np.isfinite(n.s).all(),'invalid S-parameters')
    f=n.f;h=n.s[:,1,0];refl=n.s[:,0,0]
    db=lambda v:20*np.log10(np.maximum(abs(v),1e-15))
    ins=-db(h);ret=-db(refl)
    gd=np.asarray(n.group_delay[:,1,0]).real*1e9
    fg=positive(c['at_Hz'])
    must(f[0]<=fg<=f[-1] and np.isfinite(gd).all(),'evaluation frequency outside available band or delay invalid')
    np.savetxt(out/'channel.csv',np.column_stack([f,ins,ret,gd]),delimiter=',',header='Hz,insertion_loss_dB,return_loss_dB,group_delay_ns',comments='')
    chart(out/'channel.png','通道频率响应 · scikit-rf',[(f*1e-9,ins,'插入损耗  /  dB'),(f*1e-9,ret,'输入回波损耗  /  dB'),(f*1e-9,gd,'群时延  /  ns')],'频率  /  GHz')
    peak=float(np.linalg.svd(n.s,compute_uv=False).max())
    result=dict(mode=mode,at_Hz=fg,insertion_loss_dB=float(np.interp(fg,f,ins)),return_loss_dB=float(np.interp(fg,f,ret)),
                group_delay_ns=float(np.interp(fg,f,gd)),peak_singular_value=peak,passive_sampled=peak<=1.0001,
                max_diff_to_common_magnitude=cross,ref_ohm=float(n.z0[0,0].real),points=len(f))
    if 'eye' in c:
        try:result['eye']=eye_sim(c['eye'],f,h,out)
        except (ValueError,KeyError) as error:result['warnings']=['眼图未验证，已保留频域结果。'+str(error)]
    return result
