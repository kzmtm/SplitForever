"""Read the two relevant columns of a visible /list panel. Never send a guess."""
import json,re
from pathlib import Path
import numpy as np
from PIL import Image
from functools import lru_cache

@lru_cache
def refs():
    data=json.loads(Path(__file__).with_name('digits.json').read_text())
    return {k:np.array(v,dtype=float).reshape(18,-1) for k,v in data.items()}

def match(a,cy,x,width,slope,keys):
    yy,xx=np.mgrid[-9:9,0:width]
    values=a[cy+yy,np.rint(xx+x-slope*yy).astype(int)]
    if np.max(values)<53:
        return '',0,0
    # Allow for subpixel antialiasing and compressed color.
    vals=np.stack([np.roll(values,(dy,dx),(0,1)) for dy in (-1,0,1) for dx in (-1,0,1)])
    vals=vals.reshape(9,-1)
    vals=vals-vals.mean(axis=1)[:,None]
    vals/=np.maximum(1,np.linalg.norm(vals,axis=1)[:,None])
    scores=[]
    for k in keys:
        t=refs()[k].ravel()
        t=t-t.mean()
        scores.append((float((vals@t).max()/np.linalg.norm(t)),k))
    scores.sort(reverse=True)
    score,k=scores[0]
    return k,score,score-(scores[1][0] if len(scores)>1 else 0)

def scan(image,debug=False):
    # Normalize coordinates for the server skin shown in the user's example.
    pic=np.asarray(image.convert('RGB').resize((2048,857),Image.Resampling.BILINEAR),dtype=np.int16)
    ids=np.clip(pic[:,310:401].mean(axis=2)-125,0,120)
    sat=np.ptp(pic[:,725:875],axis=2)
    digits=[k for k in refs() if k.isdigit()]
    rows={}
    for i in range(1,16):
        y=round(250+(i-1)*22.85)
        if (ids[y-8:y+8]>65).sum()<80:
            # A faded ID must not hide the remaining rows.
            continue
        idparts=[match(ids,y,12+20*j,20,0,[k for k in refs() if k.startswith('i')]) for j in range(3)]
        head=match(sat,y,18,18,.36,['hash'])
        if debug:
            print(i,y,idparts,head)
        if head[1]<.50 or any(v[1]<.55 or v[2]<.025 for v in idparts):
            continue
        actual=int(''.join(v[0][1:] for v in idparts))
        if not 1<=actual<=650 or (actual-i)%15:
            continue
        parts=[]
        for j in range(5):
            x=36+15.6*j
            patch=sat[y-9:y+9,round(x)+3:round(x)+13]
            if (patch>62).sum()<7:
                break
            parts.append(match(sat,y,x,16,.36,digits+(['-'] if j==0 else [])))
        if debug:
            print(parts)
        text=''.join(p[0] for p in parts)
        if (not re.fullmatch(r'-?[0-9]{1,3}',text) or
                any(v[1]<.62 or v[2]<.025 for v in parts)):
            continue
        rows[actual]=text
    return rows

def find(rows,wanted):
    found=[i for i,n in rows.items() if 1<=i<=650 and n==wanted]
    return found[0] if len(found)==1 else None

def next_button(img):
    # Only the positive, forward-pointing icon in the single-page-step position.
    a=np.array(img.resize((2048,857),Image.Resampling.BILINEAR).convert('RGB').crop((1360,591,1415,623))).mean(axis=2)
    rim=[a[y-591,x-1360] for x,y in [(1373,607),(1403,607),(1387,598),(1387,616),(1399,613)]]
    return min(rim)>175 and a[14:19,22:31].mean()<min(rim)-45

def page_number(rows):
    pages={(i-1)//15+1 for i in rows}
    return next(iter(pages)) if len(pages)==1 else None
