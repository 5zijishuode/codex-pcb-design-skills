from pathlib import Path
import os,sys,math,json
ROOT=Path(__file__).resolve().parents[4]
TOOLS=Path(os.environ.get('PCB_SKILL_TOOLS') or ROOT/'tools').expanduser().resolve()
os.environ['OPENBLAS_NUM_THREADS']='1'
sys.path[:0]=[str(TOOLS/'pcb-dc'),str(TOOLS/'rf'),str(ROOT/'skills/pcb-current-check/scripts')]
import numpy as np
from PIL import Image,ImageFont,ImageDraw
from bilingual import english, resolve


class PlotLabels:
    """Draw the same pixels in both plots, changing only the labels."""
    def __init__(self, image):
        self.image = image
        self.labels = []

    def text(self, position, label, **options):
        self.labels.append((position, label, options))

    def save(self, path):
        for lang in ("zh", "en"):
            frame = self.image.copy()
            draw = ImageDraw.Draw(frame)
            for position, label, options in self.labels:
                draw.text(position, english(label) if lang == "en" else label, **options)
            frame.save(path if lang == "zh" else path.with_suffix(".en.png"))


def must(ok,message):
    if not ok:raise ValueError(message)
def positive(x):
    y=float(x)
    must(math.isfinite(y) and y>0,'positive finite value required')
    return y
def font(size):
    return ImageFont.truetype(os.environ.get('PCB_SKILL_FONT') or 'C:/Windows/Fonts/msyh.ttc',size)
def save(p,x):
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
def chart(path,title,series,xunit,eye=False):
    width=1200;h=242
    im=Image.new('RGB',(width,132+len(series)*h),'#f5f8fa');d=ImageDraw.Draw(im);captions=PlotLabels(im)
    captions.text((40,20),title,font=font(30),fill='#163348')
    for k,(x,y,label) in enumerate(series):
        yy=np.atleast_2d(y)
        low=float(yy.min());high=float(yy.max());span=high-low
        if span<max(abs(high)*1e-8,1e-10):
            span=max(1.,abs(high))*.1;low-=span/2;high+=span/2
        left=142;right=1142;top=117+k*h;bottom=top+156
        captions.text((left,top-35),label,font=font(19),fill='#18374e')
        d.rectangle((left,top,right,bottom),fill='white')
        for j in range(5):
            row=top+j*(bottom-top)/4
            d.line((left,row,right,row),fill='#d6e3e9')
            captions.text((left-10,row),f'{high-j*span/4:.4g}',font=font(15),anchor='rm',fill='#40576a')
        for j in range(6):
            col=left+j*(right-left)/5
            captions.text((col,bottom+5),f'{x[0]+j*(x[-1]-x[0])/5:.4g}',font=font(15),anchor='ma',fill='#40576a')
        xx=left+(x-x[0])/(x[-1]-x[0])*(right-left)
        for line in yy[:400]:
            yp=bottom-(line-low)/span*(bottom-top)
            d.line(list(zip(xx.tolist(),yp.tolist())),fill=['#00766b','#1c5b99','#b95022'][k%3],width=1 if eye else 2)
    captions.text((1142,im.height-36),xunit,font=font(17),anchor='ra',fill='#40576a')
    captions.save(path)
