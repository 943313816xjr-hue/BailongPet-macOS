"""Build a personal, local macOS app from verified upstream releases."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import platform
import shutil
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = "https://github.com/jingh12312-rgb/bailong-desktop-pet/releases/download/v0.5.1/"
PYPI = "https://files.pythonhosted.org/packages/"
DOWNLOADS = {
    "source.zip": (UPSTREAM+"bailong-desktop-pet-v0.5.1-source.zip",
        "e75e284d6d5e73a8c4d0844fb41c9973dd0bb6ffa7288fd27e79fe95cf8491ed"),
    "assets.zip": (UPSTREAM+"bailong-desktop-pet-v0.5.1-windows-x64-webm.zip",
        "4b636bf1e92a82a798b01be09cbd658cbfc46c548dd1a38acee31368b9c78580"),
    "uv.whl": (PYPI+"40/a5/8756c38ace102fa13fd4e653e8bc40e1f65924f1c0a0d23350339dac97e5/uv-0.13.7-py3-none-macosx_11_0_arm64.whl",
        "f91a229093163eefca89ea1b220a221d64c3beade05d03519a6584d1797a5a5f"),
    "ffmpeg.whl": (PYPI+"40/5c/f3d8a657d362cc93b81aab8feda487317da5b5d31c0e1fdfd5e986e55d17/imageio_ffmpeg-0.6.0-py3-none-macosx_11_0_arm64.whl",
        "b1ae3173414b5fc5f538a726c4e48ea97edc0d2cdc11f103afee655c463fa742"),
}

def run(*args, **kw):
    subprocess.run([str(a) for a in args], check=True, **kw)

def digest(path):
    h=sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):
            h.update(block)
    return h.hexdigest()

def fetch(cache,name):
    url,expected=DOWNLOADS[name]
    cache.mkdir(parents=True,exist_ok=True)
    dest=cache/name
    if dest.is_file() and digest(dest)==expected:
        return dest
    with tempfile.TemporaryDirectory(dir=cache) as staging:
        tmp=Path(staging)/name
        run('/usr/bin/curl','--proto','=https','-fL','--retry','3','--connect-timeout','25','-o',tmp,url)
        if digest(tmp)!=expected:
            raise RuntimeError('文件校验失败，已停止构建 '+name)
        tmp.replace(dest)
    return dest

def tool(wheel, prefix, target):
    with zipfile.ZipFile(wheel) as z:
        names=[n for n in z.namelist() if PurePosixPath(n).name.startswith(prefix) and not n.endswith('/')]
        if prefix=='uv':names=[n for n in names if n.endswith('/uv')]
        if len(names)!=1:raise RuntimeError('无法定位 '+prefix)
        target.write_bytes(z.read(names[0]))
    target.chmod(0o755)
    return target

def extract(zpath,root,assets=False):
    with zipfile.ZipFile(zpath) as z:
        for f in z.infolist():
            path=PurePosixPath(f.filename)
            if f.is_dir():continue
            if path.is_absolute() or '..' in path.parts or len(path.parts)<2:
                raise ValueError(f.filename)
            rel=PurePosixPath(*path.parts[1:])
            if assets and (rel.parts[:2]!=('outputs','白龙桌宠素材') or rel.suffix not in ('.json','.webm','.webp')):
                continue
            target=root/rel
            target.parent.mkdir(parents=True,exist_ok=True)
            with z.open(f) as src,target.open('xb') as dst:shutil.copyfileobj(src,dst)

def merge(project):
    changes=json.loads((ROOT/'tools/delta.json').read_text())
    for name,item in changes.items():
        file=project/name
        src=file.read_text(encoding='utf-8')
        if sha256(src.encode()).hexdigest()!=item['base']:raise ValueError('上游版本不匹配 '+name)
        for pos,size,new in reversed(item['changes']):
            src=src[:pos]+new+src[pos+size:]
        if sha256(src.encode()).hexdigest()!=item['result']:raise ValueError('合并校验失败 '+name)
        compile(src,name,'exec')
        file.write_text(src,encoding='utf-8')
    for file in (ROOT/'app').glob('*.py'):shutil.copyfile(file,project/'app'/file.name)
    shutil.copytree(ROOT/'motion',project/'motion',ignore=shutil.ignore_patterns('__pycache__','flows','*.dylib'))
    (project/'motion/flows').mkdir()
    # Defer signing until the local assets, decoder and renderer are present.
    stage=(project/'work/build_macos.py').read_text().split('# Re-sign after resources/plist changes.')[0]
    (project/'work/stage.py').write_text(stage)

def package(project,py,ffmpeg,dest):
    run(py,'work/stage.py',cwd=project,env=dict(os.environ,PYINSTALLER_CONFIG_DIR=str(project.parent/'pyi-cache')))
    with tempfile.TemporaryDirectory(dir=project.parent) as stage:
        app=Path(stage)/'BailongPet.app'
        run('ditto','--noextattr','--norsrc',project/'dist-macos/BailongPet.app',app)
        resources=app/'Contents/Resources'
        native=app/'Contents/Frameworks'
        (resources/'tools').mkdir(exist_ok=True)
        (resources/'motion').mkdir(exist_ok=True)
        run('ditto','--noextattr','--norsrc',project/'motion/flows',resources/'motion/flows')
        for src,rel in [(project/'motion/PetMotion.dylib','motion/PetMotion.dylib'),(ffmpeg,'tools/ffmpeg')]:
            target=native/src.name
            shutil.copyfile(src,target)
            target.chmod(0o755)
            (resources/rel).symlink_to('../../Frameworks/'+src.name)
        for name in ['ASSETS.md','README.md']:
            shutil.copyfile(project/name,resources/('UPSTREAM-'+name))
        run('codesign','--force','--deep','--sign','-',app)
        run('codesign','--verify','--deep','--strict',app)
        if dest.exists():raise FileExistsError(dest)
        with tempfile.TemporaryDirectory(dir=dest.parent) as drop:
            copy=Path(drop)/app.name
            run('ditto','--noextattr','--norsrc',app,copy)
            run('codesign','--verify','--deep',copy)
            copy.rename(dest)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache',type=Path,default=ROOT/'.cache')
    parser.add_argument('--out',type=Path,default=ROOT/'dist')
    parser.add_argument('--ffmpeg',type=Path,help='Use a local, standalone arm64 FFmpeg with libvpx instead of the pinned download')
    args=parser.parse_args()
    if platform.system()!='Darwin' or platform.machine()!='arm64' or int(platform.mac_ver()[0].split('.')[0])<26:
        raise SystemExit('此版本面向 macOS 26 及以上的 Apple Silicon Mac。')
    dest=args.out.resolve()/'BailongPet.app'
    if dest.exists():raise SystemExit('请先移走已有构建，避免覆盖 '+str(dest))
    dest.parent.mkdir(parents=True,exist_ok=True)
    cache=args.cache.resolve()
    with tempfile.TemporaryDirectory(prefix='Bailong-') as scratch:
        root=Path(scratch)
        project=root/'upstream'
        print('1/5  下载并校验原作者的 v0.5.1 文件',flush=True)
        extract(fetch(cache,'source.zip'),project)
        extract(fetch(cache,'assets.zip'),project,True)
        if len(list((project/'outputs').rglob('*.webm')))!=35:raise RuntimeError('动画素材不完整')
        merge(project)
        print('2/5  准备隔离的 Python 环境和解码器',flush=True)
        uv=shutil.which('uv') or tool(fetch(cache,'uv.whl'),'uv',root/'uv')
        if args.ffmpeg:
            ffmpeg=root/'ffmpeg'
            shutil.copyfile(args.ffmpeg.resolve(),ffmpeg)
            ffmpeg.chmod(0o755)
        else:
            ffmpeg=tool(fetch(cache,'ffmpeg.whl'),'ffmpeg-mac',root/'ffmpeg')
        os.environ['PATH']=str(root)+':'+os.environ['PATH']
        if 'libvpx-vp9' not in subprocess.check_output([ffmpeg,'-hide_banner','-decoders'],text=True):
            raise RuntimeError('解码器不支持 VP9 透明通道')
        for key in ('runtime','flow'):
            env=root/key
            run(uv,'venv','--python','3.12',env)
            run(uv,'pip','sync','--python',env/'bin/python',ROOT/(key+'.txt'))
        py=root/'runtime/bin/python'
        flow=root/'flow/bin/python'
        print('3/5  编译 Metal 模块并生成 35 段动画的光流',flush=True)
        run('bash','motion/build.sh',cwd=project)
        for name in ('prepare','idle_flow','refresh_idle'):
            run(flow,'motion/'+name+'.py',cwd=project)
        print('4/5  验证透明动画和待机循环',flush=True)
        run(flow,ROOT/'tests/check_frames.py',cwd=project)
        print('5/5  构建本地应用并检查签名',flush=True)
        package(project,py,ffmpeg,dest)
    print('构建完成。请把应用移到个人应用程序文件夹后打开。\n'+str(dest))

if __name__=='__main__':main()
