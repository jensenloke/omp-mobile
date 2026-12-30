"""Exercise the installed plugin through the Debian dispatcher and a fresh terminal."""
import os,sys,tempfile,json,time,socket
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import replay as r
def main():
    os.umask(0o077)
    guest = Path(os.environ['PREFIX'])/'var/lib/proot-distro/containers/debian/rootfs'
    base=r.HOME/'.local/share/omp-replays'
    parent=guest/base.relative_to('/')
    adapter=Path.home()/'.local/share/local-ai-mobile'
    r.safe(adapter)
    with tempfile.TemporaryDirectory(dir=parent,prefix='smoke-') as td,socket.socket() as deny:
        folder=Path(td)
        loc=base/folder.name
        for sub in ('agent','work','tmp','daemon'):
            (folder/sub).mkdir(mode=0o700)
        (folder/'agent/models.yml').symlink_to('/home/jensen/.omp/agent/models.yml')
        (folder/'guard.js').write_text(r.GUARD)
        deny.bind(('127.0.0.1',0))
        terminal=r.Terminal(r.command(loc,r.HOME/'.local/bin/omp',None,[],'http://127.0.0.1:'+str(deny.getsockname()[1])))
        try:
            r.wait_start(terminal,folder,0)
            r.check(b'/phone battery' in terminal.data and b'/phone storage' in terminal.data,'new commands missing')
            for name,proof in [('battery',b'android battery health'),('storage',b'shared storage')]:
                start=time.monotonic()
                terminal.send('/phone '+name)
                while time.monotonic()-start<14:
                    if proof in terminal.pump(.10):break
                else:raise r.Failure(name+' did not return evidence')
                r.check('provider' not in r.events(folder),'unexpected provider')
                print(json.dumps(dict(command=name,verified_ui=True,seconds=round(time.monotonic()-start,2),provider_calls=0)),flush=True)
            terminal.send('/exit')
            terminal.pump(25)
            r.check(terminal.status==0,'unclean exit')
        finally:terminal.close()
if __name__=='__main__':main()
