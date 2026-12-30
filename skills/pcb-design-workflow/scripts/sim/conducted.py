"""Receiver voltage spectrum from an explicit network, line amplitudes for stationary tones."""
from common import *
import transient
def spectrum(t,y,start,fmin,fmax):
    duration=t[-1]-start
    must(duration*fmin>=4 and 0<fmin<fmax,'至少覆盖最低频率四周期')
    part=t[t>=start];dt=max(np.diff(np.r_[start,part]))
    must(dt*fmax<=.101,'最高分析频率至少需要每周期 10 个采样')
    n=int(np.ceil(duration/dt));must(16<=n<=2000000,'波形过长或过短')
    v=np.interp(start+np.arange(n)*duration/n,t,y)
    w=np.hanning(n);s=np.fft.rfft((v-v.mean())*w)
    f=np.fft.rfftfreq(n,duration/n);select=(f>=fmin)&(f<=fmax)
    must(select.sum()>=3,'有效谱线过少')
    rms=np.abs(s[select])*math.sqrt(2)/w.sum()
    return f[select],20*np.log10(np.maximum(rms,1e-24)*1e6)
def run(c,base,out):
    probe=c['receiver'];must(probe in c['vectors'] and probe.startswith('v('),'指定接收端电压')
    tran=transient.run(c,base,out);d=np.loadtxt(out/'tran.dat')
    start=float(c['measure_from_s'])
    f,db=spectrum(d[:,0],d[:,1+c['vectors'].index(probe)],start,positive(c['start_Hz']),positive(c['end_Hz']))
    np.savetxt(out/'spectrum.csv',np.c_[f,db],delimiter=',',header='Hz,dBuV_RMS_line',comments='')
    chart(out/'spectrum.png','传导干扰  ·  接收端电压',[(f/1e6,db,'Hann 窗单谱线  /  dBµV')],'频率  /  MHz')
    i=int(db.argmax())
    return dict(receiver=probe,peak_dBuV=db[i],peak_Hz=f[i],bin_Hz=f[1]-f[0],warnings=tran['warnings']+['由指定网络和稳态窗计算。未模拟标准接收机带宽、准峰值或平均值检波。'])
