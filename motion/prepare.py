from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess, cv2, numpy as np, time
cv2.setNumThreads(1)
def solve(path):
    target=Path("motion/flows")/(path.stem+".motion")
    if target.exists():return
    def sequence():
        with subprocess.Popen(["ffmpeg","-v","error","-threads","1","-c:v","libvpx-vp9","-i",str(path),"-vf","scale=256:256:flags=area","-filter_threads","1","-pix_fmt","rgba","-f","rawvideo","-"],stdout=subprocess.PIPE) as p:
            while (buf:=p.stdout.read(256*256*4)):
                rgba=np.frombuffer(buf,np.uint8).reshape(256,256,4)
                gray=cv2.cvtColor(rgba,cv2.COLOR_RGBA2GRAY)
                yield cv2.multiply(gray,rgba[:,:,3],scale=1/255.)
            assert p.wait()==0
    track=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    def flow(a,b):
        v=track.calc(a,b,None)
        return cv2.resize(v,(128,128),interpolation=cv2.INTER_AREA)
    seq=sequence()
    previous=next(seq)
    count=1
    tmp=target.with_suffix('.part')
    with tmp.open('wb') as f:
        for gray in seq:
            velocity=np.dstack([flow(previous,gray),flow(gray,previous)])
            f.write(np.rint(np.clip(velocity*4,-127,127)).astype('i1').tobytes())
            previous=gray
            count+=1
    assert count>2 and tmp.stat().st_size==(count-1)*65536
    tmp.replace(target)
    print(path.stem,count,flush=True)
paths=sorted(Path('outputs').rglob('*.webm'),key=lambda p:(not p.stem.startswith('idle'),p.name))
with ThreadPoolExecutor(4) as pool:list(pool.map(solve,paths))
