"""Synchronize a single transparent Metal layer to the desktop display."""
import ctypes as c
from pathlib import Path
import time,sys
from PySide6.QtGui import QImage
from PySide6.QtCore import QTimer,QRectF
from platform_support import resource_root

PTR=c.c_void_p
STEP=c.CFUNCTYPE(None,c.c_double)
class MotionPlayer:
    def __init__(self,widget):
        self.widget=widget
        self.root=resource_root()/'motion'
        self.dll=c.CDLL(str(self.root/'PetMotion.dylib'))
        for name,args,result in [('Create',[PTR,STEP],PTR),('Pixels',[PTR,PTR,PTR,PTR,c.c_int],None),
             ('Transform',[PTR,PTR],None),('Pause',[PTR,c.c_int],None),('End',[PTR],None),('Stats',[PTR,PTR],None)]:
            call=getattr(self.dll,'pet'+name);call.argtypes=args;call.restype=result
        self.callback=STEP(self._step)
        self.last=None;self.clip=None;self.paused=False
        self.uniform=(c.c_float*7)()
        self.buffer=(c.c_int*3)()
        self.handle=self.dll.petCreate(int(widget.winId()),self.callback)
        if not self.handle:raise RuntimeError('Metal display unavailable')
    def pause(self,value):
        if self.handle and self.paused!=value:
            self.paused=value
            self.dll.petPause(self.handle,int(value))
    def close(self):
        if self.handle:self.dll.petEnd(self.handle);self.handle=None
    def stats(self):
        if not self.handle or self.paused:return None
        self.dll.petStats(self.handle,self.buffer)
        return [self.buffer[0]/10,self.buffer[1],self.buffer[2]]
    def _step(self,lead):
        if self.paused or not self.handle:return
        try:self.draw(min(max(0.,lead),.025))
        except Exception:
            import traceback
            traceback.print_exc()
            self.pause(True)
            QTimer.singleShot(0,self.widget.motion_failed)
    def draw(self,lead):
        w=self.widget
        frames=w.frames
        if not frames:return
        clip=id(frames)
        if self.clip!=clip:
            path=self.root/'flows'/(w.asset_path(w.current).stem+'.motion')
            self.flow=path.read_bytes()
            if len(self.flow)!=(len(frames)-1)*65536:raise ValueError('Flow length mismatch '+path.name)
            self.clip=clip;self.last=None
        count=len(frames)
        pos=max(0.,(time.monotonic()+lead-w.started)*1000*count/w.current['durationMs'])
        i=min(count-1,int(pos))
        phase=pos-i if i<count-1 else 0.
        if self.last!=i:
            def data(j):
                pix=frames[j].toImage().convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
                return bytes(pix.constBits())
            a=None if self.last==i-1 else data(i)
            b=data(i+1) if i<count-1 else None
            offset=min(i,count-2)*65536
            self.dll.petPixels(self.handle,a,b,self.flow[offset:offset+65536],frames[i].width())
            self.last=i
        scale=w.current.get('renderScale',1.0)
        x,y=w.current.get('renderOffset',[0.,0.])
        flip=w.movement_mirrored
        self.uniform[:]=(phase,(-1 if flip else 1)/scale,0.,((1 if flip else 0)-(1-scale)/2-x)/scale,0.,1/scale,(scale-1-y)/scale)
        if getattr(w,'dock_edge',None):
            inv,ok=w.dock_transform(QRectF(0,0,1,1)).inverted()
            if ok:
                _,sx,_,tx,_,sy,ty=self.uniform
                self.uniform[:]=(phase,sx*inv.m11(),sx*inv.m21(),tx+sx*inv.dx(),sy*inv.m12(),sy*inv.m22(),ty+sy*inv.dy())
        self.dll.petTransform(self.handle,self.uniform)
