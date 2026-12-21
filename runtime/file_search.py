"""Bounded, descriptor-relative file discovery and text extraction."""
import json
import os
import re
import resource
import stat
import subprocess
import tempfile
from pathlib import Path

DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
FILE = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
MAX_FILE = 2 * 1024 * 1024
TEXT = {'.txt', '.md', '.csv', '.json', '.py', '.js', '.html', '.xml', '.log', '.yaml', '.yml', '.toml'}

def safe(s):
    return ''.join(c if (c.isprintable() or c in '\n\t') and not (0x202a <= ord(c) <= 0x202e or 0x2066 <= ord(c) <= 0x2069) else '?' for c in s)

def safe_name(s):
    return safe(s).replace("\n", "?").replace("\t", "?")

def root(which):
    if which == '.':
        from workspace import Workspace
        w = Workspace.for_phone()
        return w.fd
    if which not in ('Download', 'Documents', 'DCIM/Camera'):
        raise ValueError('Choose Download, Documents, DCIM/Camera or .')
    fd = os.open('/sdcard', DIR)
    try:
        for part in which.split('/'):
            nxt = os.open(part, DIR, dir_fd=fd)
            os.close(fd)
            fd = nxt
        return fd
    except BaseException:
        os.close(fd)
        raise

def parts(path):
    if not isinstance(path, str) or len(path) > 512:
        raise ValueError('Invalid path')
    p = path.split('/')
    if len(p) > 12 or any(not x or x in ('.', '..') or len(x) > 255 or '\x00' in x for x in p):
        raise ValueError('Invalid relative path')
    return p

def matches_query(name, query):
    name, query = name.casefold(), query.casefold()
    if query == '@images':
        return name.endswith(('.jpg', '.jpeg', '.png', '.webp', '.heic', '.heif', '.gif', '.bmp'))
    if re.fullmatch(r'\.[a-z0-9]{1,10}', query):
        return name.endswith(query)
    return query in name

def find(req):
    if set(req) - {'op', 'path', 'query', 'order', 'limit'}:
        raise ValueError('Unexpected argument')
    where = req.get('path')
    query = req.get('query', '')
    order = req.get('order', 'name')
    limit = req.get('limit', '10')
    if not isinstance(query, str) or len(query) > 100 or order not in ('largest', 'newest', 'oldest', 'name') or not isinstance(limit, str) or not re.fullmatch(r'(?:[1-9]|1[0-9]|20)', limit):
        raise ValueError('Invalid search arguments')
    fd = root(where)
    rows = []
    scanned = 0
    truncated = False
    def walk(d, prefix, depth):
        nonlocal scanned, truncated
        with os.scandir(d) as entries:
            for e in entries:
                scanned += 1
                if scanned > 5000:
                    truncated = True
                    return
                try:
                    st = e.stat(follow_symlinks=False)
                    name = prefix + e.name
                    if stat.S_ISREG(st.st_mode) and matches_query(e.name, query):
                        rows.append((name, st.st_size, st.st_mtime_ns))
                    elif stat.S_ISDIR(st.st_mode) and depth < 8:
                        child = os.open(e.name, DIR, dir_fd=d)
                        try: walk(child, name + '/', depth + 1)
                        finally: os.close(child)
                except OSError:
                    truncated = True
                    continue
                if truncated: return
    try: walk(fd, '', 0)
    finally: os.close(fd)
    key = {'name': lambda x: (x[0].casefold(), x[0]), 'largest': lambda x: (-x[1], x[0]), 'newest': lambda x: (-x[2], x[0]), 'oldest': lambda x: (x[2], x[0])}[order]
    rows.sort(key=key)
    return {'ok': True, 'op': 'find', 'path': where, 'order': order, 'truncated': truncated, 'matches': [{'path': safe_name(n), 'bytes': s, 'modified_ns': t} for n,s,t in rows[:int(limit)]]}

def extract(req):
    if set(req) - {'op', 'path', 'query'}:
        raise ValueError('Unexpected argument')
    p = parts(req.get('path'))
    query = req.get('query', '')
    if not isinstance(query, str) or len(query) > 100:
        raise ValueError('Invalid query')
    where = p.pop(0) if p[0] in ('Download', 'Documents') else '.'
    if not p: raise ValueError('Expected a file')
    fd = root(where)
    try:
        for part in p[:-1]:
            nxt = os.open(part, DIR, dir_fd=fd)
            os.close(fd); fd = nxt
        f = os.open(p[-1], FILE, dir_fd=fd)
        try:
            st = os.fstat(f)
            if not stat.S_ISREG(st.st_mode) or st.st_size > MAX_FILE: raise ValueError('File is not regular or exceeds 2 MiB')
            suffix = Path(p[-1]).suffix.lower()
            if suffix not in TEXT and suffix != '.pdf': raise ValueError('Unsupported file type')
            data = b''
            while len(data) <= MAX_FILE:
                chunk = os.read(f, min(65536, MAX_FILE + 1 - len(data)))
                if not chunk: break
                data += chunk
            if len(data) > MAX_FILE: raise ValueError('File exceeds 2 MiB')
        finally: os.close(f)
    finally: os.close(fd)
    if suffix == '.pdf':
        with tempfile.TemporaryFile() as output:
            subprocess.run(['/usr/bin/pdftotext', '-enc', 'UTF-8', '-', '-'], input=data, stdout=output, stderr=subprocess.DEVNULL, timeout=10, check=True, preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_FSIZE, (1024 * 1024, 1024 * 1024)))
            if output.tell() > 1024 * 1024: raise ValueError('Extracted text too large')
            output.seek(0); data = output.read()
    text = data.decode('utf-8', errors='strict')
    lines = text.splitlines()
    if query: lines = [line for line in lines if query.casefold() in line.casefold()]
    joined = '\n'.join(lines)
    return {'ok': True, 'op': 'extract', 'path': safe_name(req['path']), 'query': safe(query), 'text': safe(joined[:8000]), 'truncated': len(joined) > 8000}
