"""CPython 3.11 worker isolated from pcbnew and NumPy 2."""
from pathlib import Path
import os,json,sys,math,xml.etree.ElementTree as ET
em=Path(os.environ.get('PCB_SKILL_TOOLS') or Path(__file__).resolve().parents[4]/'tools').resolve()/'openEMS'
os.environ['OPENEMS_INSTALL_PATH']=str(em)
sys.path.insert(0,str(em/'py'))
import numpy as np
from CSXCAD import ContinuousStructure
from openEMS import openEMS
m=json.loads(Path('geometry.json').read_text(encoding='utf8'))
job=json.loads(Path('job.json').read_text(encoding='utf8')) if Path('job.json').exists() else {}
cs=ContinuousStructure();grid=cs.GetGrid();grid.SetDeltaUnit(.001)
z=m['z'];f=m['frequency'];s=m['cell'];pad=m['padding']
x,y,X,Y=m['bounds']
coords=[[x-pad,x,X,X+pad],[y-pad,y,Y,Y+pad],[min(z)-pad,*z,max(z)+pad]]
for port in m['ports']:
    for j in (0,1):coords[j].append(port['start'][j])
cells=1
for axis,values in zip('xyz',coords):
    steps=sorted(set(values));lines=[steps[0]]
    for a,b in zip(steps,steps[1:]):
        n=math.ceil((b-a)/s)
        if n>50000:raise ValueError('too many grid lines')
        lines.extend(np.linspace(a,b,n+1)[1:])
    cells*=len(lines)-1
    grid.AddLine(axis,np.array(lines))
if cells>30000000:print('Large grid: review memory before solving',cells)
for i,d in enumerate(m['dielectrics']):
    er=float(d['epsilon_r']);loss=2*math.pi*f*8.8541878128e-12*er*float(d['tan_delta'])
    prop=cs.AddMaterial('substrate_'+str(i),epsilon=er,kappa=loss)
    for shape in m['outline']:
        prop.AddLinPoly(points=np.array(shape).T,norm_dir='z',elevation=z[i+1],length=z[i]-z[i+1],priority=1)
for i,layer in enumerate(m['layers']):
    for j,item in enumerate(layer):
        metal=cs.AddMetal('Cu_%d_group_%d'%(i,j))
        for shape in item['polygons']:
            metal.AddPolygon(points=np.array(shape).T,norm_dir='z',elevation=z[i],priority=10)
if m['holes']:
    air=cs.AddMaterial('hole_air',epsilon=1)
    barrel=cs.AddMetal('barrel') if any(h['wall'] for h in m['holes']) else None
    for h in m['holes']:
        a=[h['x'],h['y'],z[h['bottom']]];b=[h['x'],h['y'],z[h['top']]]
        if h['wall']:barrel.AddCylinder(a,b,h['r']+h['wall'],priority=15)
        air.AddCylinder(a,b,h['r'],priority=20)

f0=job.get('f0',.7*f);fc=job.get('fc',.3*f);maximum=job.get('steps',20000)
active=job.get('active',0);boundary=job.get('boundary','MUR');ports=[]
if m['ports']:
    sim=openEMS(NrTS=maximum,EndCriteria=1e-5)
    sim.SetCSX(cs);sim.SetGaussExcite(f0,fc);sim.SetBoundaryCond([boundary]*6)
    if 'plane' in job:
        plane=job['plane'];k=plane['k'];e=plane['e']
        grids=[np.unique(grid.GetLines(j)) for j in range(3)]
        margin=10 if boundary=='PML_8' else 3
        start=[a[margin] for a in grids];stop=[a[-margin-1] for a in grids]
        if not all(a<b and c<d for a,b,c,d in zip(start,[x,y,min(z)],[X,Y,max(z)],stop)):
            raise ValueError('plane wave source must surround board')
        pw=cs.AddExcitation('incident',exc_type=10,exc_val=e)
        pw.SetPropagationDir(k);pw.SetFrequency(f0);pw.AddBox(start,stop)
        if plane['empty']:
            center=[len(a)//2 for a in grids]
            p0=[a[i] for i,a in zip(center,grids)]
            j=e.index(1);p1=p0.copy();p1[j]=grids[j][center[j]+1]
            length=(p1[j]-p0[j])*.001
            cs.AddProbe('reference',p_type=0,weight=-1).AddBox(p0,p1)
    for i,v in enumerate([] if 'plane' in job and plane['empty'] else m['ports']):
        ports.append(sim.AddLumpedPort(i+1,v['ohm'],v['start'],v['stop'],'z',1. if i==active else 0.,priority=5))
    if 'radiation' in job:
        from openEMS.nf2ff import nf2ff
        nf=job['radiation'];freq=nf['freq']
        margin=(11 if boundary=='PML_8' else 3)
        # Ensure all recording faces are in air beyond the board, outside the absorber.
        grids=[np.unique(grid.GetLines(j)) for j in range(3)]
        start=[a[margin] for a in grids];stop=[a[-margin-1] for a in grids]
        if not all(a<b and c<d for a,b,c,d in zip(start,[x,y,min(z)],[X,Y,max(z)],stop)):
            raise ValueError('insufficient NF2FF air clearance')
        box=nf2ff(cs,'nf2ff',start,stop,frequency=freq)
cs.Write2XML('geometry.xml')
if m['ports']:
    root=ET.Element('openEMS')
    fd=ET.SubElement(root,'FDTD',NumberOfTimesteps=str(maximum),endCriteria='1e-5',f_max=str(f0+fc))
    ET.SubElement(fd,'Excitation',Type='0',f0=str(f0),fc=str(fc))
    ET.SubElement(fd,'BoundaryCond',**{dim+end:boundary for dim in 'xyz' for end in ['min','max']})
    root.append(ET.parse('geometry.xml').getroot())
    ET.ElementTree(root).write('model.xml',encoding='UTF-8',xml_declaration=True)
print('CSXCAD geometry created. FDTD cells:',cells,flush=True)
if job:
    import subprocess
    if cells>3000000:raise ValueError('grid too large')
    with open('solve.log','wb') as fp:
        r=subprocess.run([em/'openEMS.exe','model.xml','--numThreads=4'],stdout=fp,stderr=subprocess.STDOUT,timeout=job['timeout'])
    log=Path('solve.log').read_text(encoding='utf8',errors='replace')
    if r.returncode or 'Time for ' not in log or any(w in log for w in ('Warning:', 'Error:', 'Max. number of timesteps was reached')):
        raise ValueError('openEMS failed to converge or warning, see solve.log')
    freq=np.array(job['freq'])
    for port in ports:port.CalcPort('.',freq)
    if 'plane' in job:
        from openEMS.ports import UI_data
        drive=UI_data('et','.',freq).ui_f_val[0]
        if plane['empty']:
            voltage=np.array([UI_data('reference','.',freq).ui_f_val[0]/length])
        else:voltage=np.array([port.uf_tot for port in ports])
        if not np.isfinite(voltage).all() or min(abs(drive))<1e-5*max(abs(drive)):raise ValueError('invalid plane excitation')
        np.savez('waves.npz',f=freq,a=np.array([drive]),b=voltage)
        sys.exit(0)
    a=np.array([port.uf_inc/np.sqrt(port.Z_ref) for port in ports])
    b=np.array([port.uf_ref/np.sqrt(port.Z_ref) for port in ports])
    if not np.isfinite([a,b]).all() or np.min(np.abs(a[active]))<=np.max(np.abs(a[active]))*1e-4:
        raise ValueError('weak excitation')
    np.savez('waves.npz',f=freq,a=a,b=b)
    if 'radiation' in job:
        if not all(Path('nf2ff_%s_%d.h5'%(q,i)).is_file() for q in 'EH' for i in range(6)):
            raise ValueError('missing field surface')
        step=nf['angle_step_deg']
        theta=np.arange(0.,181.,step);phi=np.arange(0.,360.,step)
        field=box.CalcNF2FF('.',list(freq),theta,phi,radius=nf['distance_m'],center=np.array([(x+X)/2,(y+Y)/2,(min(z)+max(z))/2])*.001)
        pin=np.abs(a[active])**2/2
        np.savez('radiation.npz',f=freq,theta=theta,phi=phi,Prad=field.Prad,pinc=pin,dmax=field.Dmax,E=np.array(field.E_norm),P=np.array(field.P_rad))
