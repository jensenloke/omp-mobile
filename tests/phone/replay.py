"""Replay trusted single-line user messages in a disposable copy of the OMP 35B profile.
Native Termux Python, standard library only. No production session is resumed or modified.
"""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import pty
import select
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import termios
import time
import unicodedata
import uuid

HOME = Path('/home/jensen')
MODEL = 'qwen4-35b-a3b-32k'
TASK = 'mobile-task-v1'
GUARD = """
import {appendFileSync} from "node:fs";
import {isDeepStrictEqual} from "node:util";
export default function safety(api) {
  const dir=process.env.PI_CODING_AGENT_DIR;
  const allowed=JSON.parse(process.env.OMP_REPLAY_READS);
  const schedule=JSON.parse(process.env.OMP_REPLAY_SCHEDULE||'null');
  let turn=0;
  let used=new Set();
  function log(kind) {appendFileSync(dir+"/events",kind+"\\n",{mode:0o600});}
  api.on("tool_call",event=>{
    const {i,...args}=event.input||{};
    const group=schedule ? schedule[turn]||[] : allowed;
    const index=group.findIndex(x=>isDeepStrictEqual(args,x));
    if(event.toolName==="workbench" && index>=0 && (!schedule || !used.has(index)) &&
       allowed.some(x=>isDeepStrictEqual(args,x))){
      used.add(index);
      log("allowed");
      return;
    }
    log("blocked");
    return {block:true,reason:"Replay permits only listed read-only Workbench inputs. Action blocked."};
  });
  api.on("before_provider_request",()=>{log("provider");});
  api.on("agent_end",()=>{turn++;used.clear();log("end");});
  log("ready");
}
"""


class Failure(Exception):
    pass


def check(flag, msg):
    if not flag:
        raise Failure(msg)


def text(msg):
    c = msg.get('content', [])
    return c if isinstance(c, str) else ''.join(x.get('text', '') for x in c if x.get('type') == 'text')


def read_rows(path):
    return [json.loads(x) for x in path.read_bytes().splitlines() if x.strip()]


def prompts(args, root):
    if args.session_id:
        sid = str(uuid.UUID(args.session_id))
        paths = list((root/'.omp/agent/sessions').glob('*/*_' + sid + '.jsonl'))
        check(len(paths) == 1 and not paths[0].is_symlink(), 'missing or ambiguous source journal')
        rows = read_rows(paths[0])
        check([r['id'] for r in rows if r['type'] == 'session'] == [sid], 'source session ID mismatch')
        turns = []
        for r in rows:
            if r['type'] != 'message' or r['message']['role'] != 'user':
                continue
            c = r['message']['content']
            check(isinstance(c, str) or all(b['type'] == 'text' for b in c), 'non-text user input')
            turns.append(text(r['message']))
    else:
        turns = json.loads(args.turns.read_bytes())
    check(isinstance(turns, list) and 1 <= len(turns) <= 32, 'expected 1–32 turns')
    for t in turns:
        check(isinstance(t, str) and t.strip() and len(t.encode()) <= 2048 and
              not t.lstrip().startswith(('/', '!', '$', '@')) and
              all(unicodedata.category(c) not in ('Cc', 'Cf', 'Zp', 'Zl') for c in t),
              'only plain, single-line conversational prompts allowed')
    check(all(0 < n < len(turns) for n in args.resume_after), 'resume needs a subsequent turn')
    return turns


def reads(inputs):
    allowed = []
    for raw in inputs:
        x = json.loads(raw)
        check(isinstance(x, dict) and all(type(v) is str for v in x.values()), 'read inputs must use strings')
        check((x.keys() == {'command'} and x['command'] in {
            'df -h /sdcard', 'free -h', 'termux-battery-status', 'getprop ro.product.model'}) or
            x == {'op': 'phone_review', 'query': 'screenshots'} or x == {'op': 'device_stats'},
            'only fixed device reads or metadata review allowed')
        allowed.append(x)
    return allowed


def journal(folder):
    paths = list((folder/'agent/sessions').rglob('*.jsonl'))
    if not paths:
        return None, [], []
    check(len(paths) == 1 and not paths[0].is_symlink(), 'unexpected journal path or duplicate')
    rows = read_rows(paths[0])
    ids = [x['id'] for x in rows if x['type'] == 'session']
    check(len(ids) == 1 and str(uuid.UUID(ids[0])) == ids[0], 'journal header missing')
    messages = [x['message'] for x in rows if x['type'] == 'message']
    states = [x.get('data') for x in rows if x.get('customType') == TASK]
    return (paths[0].name, ids[0]), messages, states


def events(folder):
    f = folder/'agent/events'
    return f.read_text().splitlines() if f.exists() else []


def safe(adapter):
    # A hot handset should pause between inputs. Do not throw away a
    # verified conversation prefix just because the next turn has to wait.
    for sample in range(41):
        status = json.loads(subprocess.check_output(['termux-battery-status'],timeout=10,
                                                    stderr=subprocess.DEVNULL))
        free = int(next(l for l in Path('/proc/meminfo').read_text().splitlines()
                        if l.startswith('MemAvailable:')).split()[1]) // 1024
        check(status['percentage']>20 and status['temperature']>0,'device needs power or a valid thermal reading')
        if status['temperature']>=39:
            reason='cooling'
        elif free<1500:
            reason='free memory'
        else:
            reason='idle provider'
            lock=adapter/'inference.lock'
            try:
                if lock.exists():
                    with lock.open('r') as f:
                        fcntl.flock(f,fcntl.LOCK_SH | fcntl.LOCK_NB)
                if not (adapter/'inference-queue.json').exists():
                    return
            except BlockingIOError:
                pass
        if sample%4==0:
            print('Waiting for '+reason,flush=True)
        time.sleep(15)
    raise Failure('provider remains busy, hot, or low on memory')


def command(loc, launcher, sid, allow, proxy):
    env = ['PI_CODING_AGENT_DIR=' + str(loc/'agent'), 'OMP_DAEMON_DIR=' + str(loc/'daemon'),
           'TMPDIR=' + str(loc/'tmp'), 'OMP_SKIP_SETUP=1', 'TERM=xterm-256color', 'LANG=C.UTF-8',
           'NO_PROXY=localhost,127.0.0.1', 'no_proxy=localhost,127.0.0.1',
           'OMP_REPLAY_READS=' + json.dumps(allow)]
    if Path(launcher).name == 'omp-candidate': env.append('OMP_MOBILE_DAILY=1')
    env.extend(k + '=' + proxy for key in ('HTTP_PROXY','HTTPS_PROXY','ALL_PROXY') for k in (key,key.lower()))
    return ['proot-distro', 'login', 'debian', '--user', 'jensen', '--work-dir', str(loc/'work'),
            '--', 'env', *env, str(launcher), *(['--resume', sid] if sid else ['35b']),
            '-e', str(loc/'guard.js')]


def launcher_for(plugin, folder, loc, guest):
    if not plugin:
        return HOME/'.local/bin/omp'
    import shlex
    check(plugin.is_absolute() and '..' not in plugin.parts, 'use an absolute Debian candidate path')
    candidate = guest/plugin.relative_to('/')
    check((candidate/'src/index.js').is_file(), 'candidate plugin unavailable')
    src = (guest/'home/jensen/.local/bin/omp-phone').read_text()
    assignment = 'mobile="$HOME/.local/share/omp-mobile"'
    check(src.count(assignment) == 1, 'unrecognised launcher layout')
    # The versioned daily override wins over the default assignment on 35B.
    # Change only the effective assignment in this disposable launcher.
    current = installed_plugin(guest/'home/jensen')
    if current.name != 'omp-mobile':
        assignment = 'mobile="$HOME/.local/share/' + current.name + '"'
        check(src.count(assignment) == 1, 'ambiguous versioned launcher')
    check(sum(line.strip().startswith('mobile=') for line in src.splitlines())
          == (1 if current.name == 'omp-mobile' else 2), 'unrecognised mobile override')
    out = folder/'omp-candidate'
    out.write_text(src.replace(assignment, 'mobile=' + shlex.quote(str(plugin))))
    out.chmod(0o700)
    return loc/'omp-candidate'


class Terminal:
    def __init__(self, cmd):
        self.pid, self.fd = pty.fork()
        if not self.pid:
            try:
                os.execvp(cmd[0], cmd)
            finally:
                os._exit(127)
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack('HHHH', 40, 136, 0, 0))
        self.data = bytearray()
        self.status = None

    def pump(self, duration):
        end = time.monotonic() + duration
        while time.monotonic() < end and self.status is None:
            if select.select([self.fd], [], [], 0.1)[0]:
                try:
                    raw = os.read(self.fd, 65536)
                except OSError:
                    raw = b''
                self.data.extend(raw)
                if len(self.data) > 524288:
                    del self.data[:-262144]
            done, status = os.waitpid(self.pid, os.WNOHANG)
            if done:
                self.status = os.waitstatus_to_exitcode(status)
        out = self.data.lower()
        check(not any(t in out for t in (b'lease claim timed out', b'persistence failed',
              b'could not close session', b'exit without saving')), 'session persistence failure')
        check(not any(t in out for t in (b'allow phone file read?', b'approve bash',
              b'allow this command?', b'allow once', b'approve execution')), 'approval surfaced, no input sent')
        return out

    def send(self, line):
        check(self.status is None, 'UI exited early')
        self.data.clear()
        data = line.encode()
        check(os.write(self.fd, data) == len(data), 'short PTY write')
        self.pump(0.28)
        check(self.status is None, 'UI stopped during input')
        os.write(self.fd, b'\r')

    def close(self):
        if self.status is None:
            # Never send Enter on a failure path, even to close the UI.
            for sig in (signal.SIGTERM, signal.SIGKILL):
                try:
                    os.killpg(self.pid, sig)
                except ProcessLookupError:
                    pass
                for _ in range(25):
                    if os.waitpid(self.pid, os.WNOHANG)[0]:
                        self.status = -sig
                        break
                    time.sleep(0.1)
                if self.status is not None:
                    break
        os.close(self.fd)


def wait_start(ui, folder, offset):
    start = time.monotonic()
    while time.monotonic() - start < 50 and ui.status is None:
        out = ui.pump(.25)
        if b'35b' in out and (b'32k' in out or b'qwen' in out) and 'ready' in events(folder)[offset:]:
            break
    else:
        raise Failure('35B PTY or safety extension failed to start')
    startup = ui.pump(2.5)
    # OMP's year-end recap can open before the editor in fresh disposable
    # sessions. Escape dismisses the offer, Enter would start a presentation.
    if all(label in startup for label in (b'wrapped', b'is ready', b'play', b'not now')):
        check(os.write(ui.fd, b'\x1b') == 1, 'could not dismiss Wrapped')
        ui.pump(1)
    ui.send('/phone')
    limit = time.monotonic() + 20
    while time.monotonic() < limit and ui.status is None:
        if b'profile phone' in ui.pump(.3):
            ui.pump(.7)
            return
    raise Failure('daily phone plugin unavailable')


def observe(ui, folder, before, prompt, timeout, adapter, allow):
    header, prior, old_states = before
    stats = adapter/'last-stats.json'
    stamp = stats.stat().st_mtime_ns if stats.is_file() else 0
    measurements = []
    start = time.monotonic()
    marker = len(events(folder))
    ui.send(prompt)
    while time.monotonic() - start < timeout and ui.status is None:
        ui.pump(.2)
        if stats.is_file() and stats.stat().st_mtime_ns > stamp:
            try:
                tick = stats.stat().st_mtime_ns
                last = json.loads(stats.read_bytes())
                measurements.append({k:last[k] for k in ('generated','context','total_ms','first_ms',
                    'prefill_tokens','prefix_reused') if type(last.get(k)) in (float,int)})
                stamp = tick
            except (json.JSONDecodeError, FileNotFoundError, UnicodeDecodeError):
                pass
        ev = events(folder)[marker:]
        if 'end' not in ev or ev[-1] != 'end':
            continue
        try:
            now = journal(folder)
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue
        head, msgs, states = now
        check(not header or head == header, 'session identity changed')
        check(msgs[:len(prior)] == prior and states[:len(old_states)] == old_states, 'journal prefix changed')
        new = msgs[len(prior):]
        if len(new) < 2 or new[-1]['role'] != 'assistant' or new[-1].get('stopReason') == 'toolUse':
            continue
        ui.pump(1.4)
        if ev != events(folder)[marker:] or now != journal(folder):
            continue
        check([text(m).strip() for m in new if m['role']=='user'] == [prompt.strip()], 'prompt mismatch')
        check(new[0]['role'] == 'user' and new[-1].get('stopReason') == 'stop' and text(new[-1]).strip(),
              'no successful assistant stop')
        check(all(m.get('model') == MODEL and m.get('provider') == 'phone' for m in new if m['role']=='assistant'),
              'wrong model')
        calls = [c for m in new if m['role']=='assistant' and isinstance(m.get('content'),list)
                 for c in m['content'] if c.get('type') == 'toolCall']
        results = [m for m in new if m['role'] == 'toolResult']
        check(len(set(x['id'] for x in calls)) == len(calls), 'duplicate tool call ID')
        check(sorted((x['id'],x['name']) for x in calls)==sorted((x['toolCallId'],x['toolName']) for x in results),
              'unmatched tool receipt')
        successful = {m['toolCallId'] for m in results if m.get('isError') is not True}
        check(len(successful) <= ev.count('allowed'), 'unobserved successful tool')
        for c in calls:
            if c['id'] in successful:
                x = {k:v for k,v in c['arguments'].items() if k != 'i'}
                check(c['name']=='workbench' and x in allow, 'unapproved tool receipt')
        if calls and len(states)>len(old_states) and 'ids' in states[-1]:
            check(states[-1]['ids'][-len(calls):]==[c['id'] for c in calls], 'checkpoint not linked to the actual tool calls')
        answer = text(new[-1])
        public = dict(elapsed_s=round(time.monotonic()-start,2), calls=len(calls),
                      receipts=len(results), errors=sum(bool(m.get('isError')) for m in results),
                      attempted_provider_requests=ev.count('provider'), stats_updates=len(measurements),
                      blocked=ev.count('blocked'),
                      allowed=ev.count('allowed'), task_entries=len(states)-len(old_states),
                      menu_fallback=answer.endswith('No tool was called.'), reply_chars=len(answer))
        return now, public, dict(reply=answer, tasks=states[len(old_states):], stats=measurements,
             tool_calls=[dict(name=c['name'],arguments=c.get('arguments')) for c in calls],
             results=[dict(name=m['toolName'],isError=m.get('isError')) for m in results])
    raise Failure('timed out or PTY exited without a durable completed turn')


def schedule(case):
    storage={"command":"df -h /sdcard"}
    battery={"command":"termux-battery-status"}
    screens={"op":"phone_review","query":"screenshots"}
    return {"today":[[],[storage,screens],[],[]],"dec17":[[],[storage,battery],[],[]],
            "history":[[],[storage]],"controls":[[battery],[battery],[],[]]}[case]


def drive(folder, location, launcher, inputs, args, allow, proxy, adapter, report):
    before = (None, [], [])
    ui = None
    try:
        for i, prompt in enumerate(inputs, 1):
            safe(adapter)
            if ui is None:
                offset = len(events(folder))
                cmd = command(location, launcher, before[0][1] if before[0] else None, allow, proxy)
                if getattr(args,"case",None):
                    groups=schedule(args.case)
                    check(len(groups)==len(inputs),'turn count differs from scenario')
                    cmd.insert(cmd.index('env')+1,'OMP_REPLAY_SCHEDULE='+json.dumps(groups[i-1:]))
                ui = Terminal(cmd)
                wait_start(ui, folder, offset)
                if before[0]:
                    check(before == journal(folder), 'reopen changed the journal')
                    report['reopened'] += 1
            before, public, private = observe(ui, folder, before, prompt, args.timeout, adapter, allow)
            print(json.dumps(dict(turn=i, **public)), flush=True)
            report['turns'].append(dict(turn=i, **public, **private))
            if getattr(args,'report',None):
                # A dead SSH connection must not erase evidence already verified.
                with args.report.with_suffix('.progress').open('a') as out:
                    print(json.dumps(dict(turn=i,**public)),file=out,flush=True)
                    os.fsync(out.fileno())
            if i in args.resume_after or i == len(inputs):
                ui.send('/exit')
                ui.pump(45)
                check(ui.status == 0, 'unclean /exit')
                ui.close()
                ui = None
                check(before == journal(folder), 'messages or task entries changed on exit')
                report['clean_exits'] += 1
        report['verified'] = True
    finally:
        if ui:
            report['diagnostics'] = dict(events=events(folder), status=ui.status,
                flags=[s for s in ('35b','profile phone','error','timeout','failed','denied',
                 'not found','unknown command','missing','offline','connection refused','low memory')
                 if s.encode() in ui.data.lower()])
            ui.close()


def installed_plugin(root):
    script=(root/'.local/bin/omp-phone').read_text()
    prefix='mobile="$HOME/.local/share/omp-daily-'
    lines=[line.strip() for line in script.splitlines() if line.strip().startswith(prefix)]
    if not lines: return HOME/'.local/share/omp-mobile'
    check(len(lines)==1 and lines[0].endswith('"'), 'ambiguous daily launcher')
    tag=lines[0][len(prefix):-1]
    check(len(tag)==12 and set(tag)<=set('0123456789abcdef'), 'invalid daily release')
    return HOME/'.local/share'/('omp-daily-'+tag)


def run(args, report):
    guest = Path(os.environ['PREFIX'])/'var/lib/proot-distro/containers/debian/rootfs'
    root = guest/HOME.relative_to('/')
    adapter = Path.home()/'.local/share/local-ai-mobile'
    inputs = prompts(args, root)
    allow = reads(args.allow_input)
    plugin = args.plugin_dir or installed_plugin(root)
    source = guest/plugin.relative_to('/')/'src/phone-output.js'
    report['plugin_hash'] = hashlib.sha256(source.read_bytes()).hexdigest()
    daily=source.with_name('daily.js')
    if daily.is_file():
        report['daily_hash']=hashlib.sha256(daily.read_bytes()).hexdigest()
    report['candidate'] = bool(args.plugin_dir)
    base = HOME/'.local/share/omp-replays'
    parent = guest/base.relative_to('/')
    parent.mkdir(exist_ok=True, mode=0o700)
    with tempfile.TemporaryDirectory(dir=parent, prefix='test-') as td, socket.socket() as deny:
        folder = Path(td)
        loc = base/folder.name
        for sub in ('agent','work','tmp','daemon'):
            (folder/sub).mkdir(mode=0o700)
        (folder/'agent/models.yml').symlink_to('/home/jensen/.omp/agent/models.yml')
        (folder/'guard.js').write_text(GUARD)
        launcher = launcher_for(args.plugin_dir, folder, loc, guest)
        deny.bind(('127.0.0.1',0))
        proxy = 'http://127.0.0.1:' + str(deny.getsockname()[1])
        drive(folder, loc, launcher, inputs, args, allow, proxy, adapter, report)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument('--session-id')
    source.add_argument('--turns', type=Path)
    p.add_argument('--resume-after', type=int, action='append', default=[])
    p.add_argument('--allow-input', action='append', default=[])
    p.add_argument('--timeout', type=int, default=240)
    p.add_argument('--plugin-dir', type=Path)
    p.add_argument('--case',choices=['today','dec17','history','controls'])
    p.add_argument('--report', type=Path)
    args = p.parse_args()
    os.umask(0o077)
    report = dict(verified=False, turns=[], reopened=0, clean_exits=0)
    stream = args.report.open('x') if args.report else None
    try:
        run(args, report)
    except Exception as exc:
        report['failure'] = str(exc) if isinstance(exc,Failure) else type(exc).__name__
        import traceback
        report['stage'] = [(x.name,x.lineno) for x in traceback.extract_tb(exc.__traceback__) if Path(x.filename).name==Path(__file__).name]
    finally:
        if stream:
            with stream:
                json.dump(report,stream,indent=2)
                stream.write('\n')
    print(json.dumps({k:v for k,v in report.items() if k!='turns'}),flush=True)
    return 0 if report['verified'] else 1


if __name__ == '__main__':
    sys.exit(main())
