"""Four action tiles. Coordinates are in unscaled HUD pixels."""
import math

BASE=158
WIDTH,HEIGHT,GAP=52,62,5
TOP=BASE+3
BOTTOM=TOP+2*HEIGHT+GAP+9
POSITIONS={'gas':(142,TOP),'left':(85,TOP+HEIGHT+GAP),
           'brake':(142,TOP+HEIGHT+GAP),'right':(199,TOP+HEIGHT+GAP)}
IDLE='#929b98'
ACTIVE='#56efbd'
INK='#0e1d24'

def levels(sample,mode='Auto'):
    left,right,gas,brake,raw=sample or (False,False,False,False,0)
    analog=bool(raw) and mode!='Keyboard'
    if analog:
        axis=max(-1,min(1,raw/65536))
        left,right=max(0,-axis),max(0,axis)
    elif mode=='Smooth':
        left=right=0
    else:
        left,right=int(bool(left)),int(bool(right))
    return dict(left=left,right=right,gas=int(bool(gas)),brake=int(bool(brake))),analog

def percent(level):
    if level==1:
        return '100%'
    if level<.001:
        return '<0.1%'
    if level>.999:
        return '>99.9%'
    return f'{level*100:.1f}'.removesuffix('.0')+'%'

def draw(rect,put,sample,cfg):
    colors=cfg.get('colors',{})
    ink=colors.get('ink',INK)
    values,analog=levels(sample,cfg.get('steering','Auto'))
    for key,(x,y) in POSITIONS.items():
        level=values[key]
        end=y+HEIGHT
        rect(x-1,y-1,x+WIDTH+1,end+1,'#283635')
        rect(x,y,x+WIDTH,end,colors.get('idle',IDLE))
        if level:
            rect(x,end-HEIGHT*level,x+WIDTH,end,colors.get(key,ACTIVE))
        value=percent(level) if analog and level and key in ('left','right') else ''
        label=cfg[key] if cfg.get('keylabels') else ''
        if label:
            size=20 if len(label)==1 else min(15,74//len(label))
            put(x+WIDTH/2,y+(20 if value else 31),label,size,ink,'center','Consolas')
        if value:
            put(x+WIDTH/2,y+(44 if label else 31),value,13 if len(value)<6 else 11,ink,'center','Consolas')

def demo(t):
    ms=t%17000
    if ms<8000:
        return (3000<=ms<4500,5000<=ms<6500,ms>=3000,6500<=ms<7700,0)
    return (False,False,True,ms>15000,round(65536*math.sin((ms-8000)*math.pi/2250)))
