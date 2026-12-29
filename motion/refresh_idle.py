import cv2,numpy as np,sys
from pathlib import Path
sys.path.insert(0,'app')
from video_frames import rgba_frames
cv2.setNumThreads(4)
tracker=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
tracker.setFinestScale(0)
def gray(raw):
 x=np.frombuffer(raw,np.uint8).reshape(512,512,4)
 return cv2.resize(cv2.multiply(cv2.cvtColor(x,cv2.COLOR_RGBA2GRAY),x[:,:,3],scale=1/255.),(256,256),interpolation=cv2.INTER_AREA)
for stem in ['idle','idle2']:
 frames=[gray(b) for b in rgba_frames(next(Path('outputs').rglob(stem+'.webm')),512)]
 assert len(frames)==96
 with open('motion/flows/'+stem+'.motion','wb') as out:
  for a,b in zip(frames,frames[1:]):
   flow=np.dstack([cv2.resize(tracker.calc(i,j,None),(128,128),interpolation=cv2.INTER_AREA) for i,j in [(a,b),(b,a)]])
   out.write(np.rint(np.clip(flow*4,-127,127)).astype('i1').tobytes())
