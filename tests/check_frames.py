"""Run inside the local build tree. No desktop, API key or chat is needed."""
import sys
from pathlib import Path
import cv2
import numpy as np
sys.path.insert(0,str(Path.cwd()/'app'))
from video_frames import rgba_frames

cv2.setNumThreads(1)
clips=sorted(Path('outputs').rglob('*.webm'))
if len(clips)!=35:raise RuntimeError('Expected 35 clips')
total=0
for path in clips:
    stem=path.stem
    field=Path('motion/flows')/(stem+'.motion')
    size=field.stat().st_size
    if not size or size%65536:raise ValueError(field)
    count=0
    for b in rgba_frames(path,512):
        im=np.frombuffer(b,np.uint8).reshape(512,512,4)
        alpha=im[:,:,3]
        if alpha.min()!=0 or alpha.max()<200:raise ValueError(f'Alpha missing {path} {count}')
        if stem in ('idle','idle2'):
            n,_=cv2.connectedComponents((alpha>15).astype('uint8'),connectivity=8)
            if n!=2:raise ValueError(f'Unexpected idle fragment {path} {count}')
        count+=1
    if count!=size//65536+1:raise ValueError(f'Flow mismatch {path}')
    total+=count
if total!=4426:raise RuntimeError(f'Unexpected frame count {total}')
print(f'OK · {len(clips)} clips · {total} frames')
