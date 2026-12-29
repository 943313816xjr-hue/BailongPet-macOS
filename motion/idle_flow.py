import cv2,numpy as np,sys
from pathlib import Path
sys.path.insert(0,'app')
from video_frames import rgba_frames
cv2.setNumThreads(4)
tracker=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
tracker.setFinestScale(0)
def gray(raw):
 x=np.frombuffer(raw,np.uint8).reshape(512,512,4)
 return cv2.multiply(cv2.cvtColor(x,cv2.COLOR_RGBA2GRAY),x[:,:,3],scale=1/255.)
for stem,bounds in [('idle',[(8,12),(56,63)]),('idle2',[(6,12),(58,62)])]:
 frames=[gray(b) for b in rgba_frames(next(Path('outputs').rglob(stem+'.webm')),512)]
 for start,end in bounds:
  a,b=frames[start],frames[end]
  flow=np.dstack([cv2.resize(tracker.calc(i,j,None),(256,256),interpolation=cv2.INTER_AREA) for i,j in [(a,b),(b,a)]])
  np.rint(np.clip(flow*128,-32767,32767)).astype('<i2').tofile('motion/flows/%s-%d-%d.bridge'%(stem,start,end))
