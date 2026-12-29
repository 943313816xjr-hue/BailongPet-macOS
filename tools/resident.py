"""Opt-in LaunchAgent for the current user's local installation."""
import argparse
import os
from pathlib import Path
import plistlib
import subprocess

LABEL='local.bailongpet.resident'
DOMAIN=f'gui/{os.getuid()}'
APP=Path.home()/'Applications/BailongPet.app'
FILE=Path.home()/'Library/LaunchAgents'/f'{LABEL}.plist'

def definition(app):
    exe=app/'Contents/MacOS/BailongPet'
    return dict(Label=LABEL,ProgramArguments=[str(exe)],RunAtLoad=True,
                KeepAlive={'SuccessfulExit':False},ThrottleInterval=30,
                LimitLoadToSessionType='Aqua')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['enable','disable','status'])
    action=p.parse_args().action
    job=definition(APP)
    if FILE.exists():
        old=plistlib.loads(FILE.read_bytes())
        if old.get('ProgramArguments')!=job['ProgramArguments'] or old.get('Label')!=LABEL:
            raise SystemExit('存在同名的其他启动项，未更改。')
    loaded=subprocess.run(['launchctl','print',DOMAIN+'/'+LABEL],capture_output=True).returncode==0
    if action=='status':
        print('已加载' if loaded else '未加载',FILE)
    elif action=='enable':
        if not os.access(job['ProgramArguments'][0],os.X_OK):
            raise SystemExit('请先将应用放到 '+str(APP))
        if loaded:
            print('已经启用。')
            return
        FILE.parent.mkdir(parents=True,exist_ok=True)
        if not FILE.exists():
            with FILE.open('xb') as stream:plistlib.dump(job,stream)
        subprocess.run(['launchctl','bootstrap',DOMAIN,str(FILE)],check=True)
        print('已启用登录常驻。')
    elif FILE.exists():
        if loaded:subprocess.run(['launchctl','bootout',DOMAIN+'/'+LABEL],check=True)
        FILE.unlink()
        print('已关闭登录常驻，聊天记录保留。')

if __name__=='__main__':main()
