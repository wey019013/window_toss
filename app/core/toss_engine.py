"""Pure physical-pixel geometry; no Qt coordinates enter this module."""
import math
from .models import Rect

VECTORS={'left':(-1,0),'right':(1,0),'up':(0,-1),'down':(0,1)}

def destination(rect,source,target,mode='preserve'):
    if mode not in ('preserve','center','maximize'): raise ValueError('placement mode')
    w,h=min(rect.width,target.width),min(rect.height,target.height)
    if min(w,h,source.width,source.height)<=0: raise ValueError('empty rectangle')
    cx,cy=rect.center
    rx,ry=(cx-source.left)/source.width,(cy-source.top)/source.height
    if mode=='center': rx=ry=.5
    x=round(target.left+rx*target.width-w/2)
    y=round(target.top+ry*target.height-h/2)
    x=max(target.left,min(x,target.right-w)); y=max(target.top,min(y,target.bottom-h))
    return Rect(x,y,x+w,y+h)

def directional_monitor(monitors,source_id,direction,angle=65):
    source=next((m for m in monitors if m.id==source_id),None)
    if not source or direction not in VECTORS: return None
    vx,vy=VECTORS[direction]; sx,sy=source.rect.center; candidates=[]
    for m in monitors:
        if m.id==source_id: continue
        x,y=m.rect.center; dx,dy=x-sx,y-sy; distance=math.hypot(dx,dy)
        if not distance: continue
        cosine=(dx*vx+dy*vy)/distance
        if cosine<=0: continue
        theta=math.degrees(math.acos(max(-1,min(1,cosine))))
        if theta<=angle: candidates.append((theta,distance,m.id,m))
    return min(candidates,key=lambda c:c[:3])[3] if candidates else None

def gesture_direction(samples,start,minimum_distance=100,minimum_speed=800,interval_ms=150,angle=35):
    if len(samples)<2: return None
    end=samples[-1]; recent=[s for s in samples if s[0]>=end[0]-interval_ms/1000]
    if len(recent)<2: return None
    first=recent[0]; dt=end[0]-first[0]
    dx,dy=end[1]-first[1],end[2]-first[2]
    if dt<=0 or math.hypot(dx,dy)/dt<minimum_speed: return None
    if math.hypot(end[1]-start[0],end[2]-start[1])<minimum_distance: return None
    direction='right' if dx>=0 else 'left'
    deviation=math.degrees(math.atan2(abs(dy),abs(dx)))
    if abs(dy)>abs(dx):
        direction='down' if dy>=0 else 'up'
        deviation=math.degrees(math.atan2(abs(dx),abs(dy)))
    return direction if deviation<=angle else None
