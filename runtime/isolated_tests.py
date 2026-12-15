#!/usr/bin/env python3
"""Run small in-memory Python unittest projects under Linux seccomp.

Input: {"files": {"main.py": "...", "test_main.py": "..."},
        "test": "test_main.py"}. The API returns one JSON object on stdout.
This tool is designed for a local agent: the child cannot access the host file
system or network, execute processes, or create threads after seccomp loads.
"""
import json
import os
import re
import selectors
import signal
import subprocess
import sys
import tempfile
import time

MAX_INPUT = 512 * 1024
MAX_OUTPUT = 64 * 1024
WALL_SECONDS = 12


def validate(request):
    if not isinstance(request, dict) or set(request) != {"files", "test"}:
        raise ValueError("expected files and test")
    files = request["files"]
    if not isinstance(files, dict) or not 1 <= len(files) <= 20:
        raise ValueError("files must contain 1 to 20 Python files")
    for name, content in files.items():
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}\.py", name):
            raise ValueError("filenames must be simple Python module names")
        if not isinstance(content, str) or len(content.encode("utf-8")) > 128 * 1024:
            raise ValueError("source must be text and at most 128 KiB per file")
    test = request["test"]
    if not isinstance(test, str) or not test.startswith("test_") or test not in files:
        raise ValueError("test must identify an included test_*.py file")
    if len(json.dumps(request).encode()) > MAX_INPUT:
        raise ValueError("project exceeds size limit")
    return request


def read_request():
    raw = sys.stdin.buffer.read(MAX_INPUT + 1)
    if len(raw) > MAX_INPUT:
        raise ValueError("request exceeds size limit")
    return validate(json.loads(raw))


def sandbox():
    # Imported and loaded before untrusted code is compiled or executed.
    import ctypes
    import errno
    import resource

    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (5, 5))
    resource.setrlimit(resource.RLIMIT_AS, (512 * 1024 * 1024, 512 * 1024 * 1024))
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
    resource.setrlimit(resource.RLIMIT_NOFILE, (16, 16))
    os.closerange(3, 65536)
    libc = ctypes.CDLL(None, use_errno=True)
    libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]
    if libc.prctl(38, 1, 0, 0, 0) != 0:  # PR_SET_NO_NEW_PRIVS
        raise RuntimeError("cannot set no_new_privs")
    lib = ctypes.CDLL("libseccomp.so.2", use_errno=True)
    lib.seccomp_init.argtypes = [ctypes.c_uint32]
    lib.seccomp_init.restype = ctypes.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    lib.seccomp_syscall_resolve_name.restype = ctypes.c_int
    lib.seccomp_rule_add_array.argtypes = [
        ctypes.c_void_p,
        ctypes.c_uint32,
        ctypes.c_int,
        ctypes.c_uint,
        ctypes.c_void_p,
    ]
    lib.seccomp_rule_add_array.restype = ctypes.c_int
    lib.seccomp_load.argtypes = [ctypes.c_void_p]
    lib.seccomp_load.restype = ctypes.c_int
    # Default is EPERM, explicitly allowing only Python interpreter syscalls.
    ctx = lib.seccomp_init(0x00050000 | errno.EPERM)
    if not ctx:
        raise RuntimeError("seccomp_init failed")
    allowed = (
        "read",
        "write",
        "close",
        "brk",
        "mmap",
        "mprotect",
        "munmap",
        "mremap",
        "madvise",
        "clock_gettime",
        "clock_nanosleep",
        "nanosleep",
        "gettimeofday",
        "rt_sigaction",
        "rt_sigprocmask",
        "rt_sigreturn",
        "sigaltstack",
        "futex",
        "sched_yield",
        "getpid",
        "gettid",
        "getrandom",
        "restart_syscall",
        "exit",
        "exit_group",
    )
    for name in allowed:
        number = lib.seccomp_syscall_resolve_name(name.encode())
        if number < 0:
            # Some optional syscalls have no number on a particular architecture.
            continue
        if lib.seccomp_rule_add_array(ctx, 0x7FFF0000, number, 0, None) != 0:
            raise RuntimeError("seccomp rule failed: " + name)
    if lib.seccomp_load(ctx) != 0:
        raise RuntimeError("seccomp_load failed")
    # Fail closed if the kernel did not actually deny a filesystem operation.
    try:
        fd = os.open("/dev/null", os.O_RDONLY)
    except PermissionError:
        return
    else:
        os.close(fd)
        raise RuntimeError("seccomp verification failed")


def child():
    # Preload dependencies before disabling disk access. Import hooks below never
    # consult disk for project files; all untrusted compilation occurs later.
    import collections, ctypes, datetime, decimal, errno, functools, hashlib, importlib.abc, resource
    import importlib.util, io, itertools, math, operator, random, statistics
    import traceback, typing, unittest

    request = read_request()
    sources = {k[:-3]: v for k, v in request["files"].items()}

    class SourceLoader(importlib.abc.MetaPathFinder, importlib.abc.Loader):
        def find_spec(self, fullname, path=None, target=None):
            if fullname in sources:
                return importlib.util.spec_from_loader(fullname, self)
            return None

        def create_module(self, spec):
            return None

        def exec_module(self, module):
            name = module.__name__
            module.__file__ = "<" + name + ".py>"
            exec(compile(sources[name], module.__file__, "exec"), module.__dict__)

    finder = SourceLoader()
    sys.meta_path[:] = [finder]
    sandbox()
    # Prove the guard ran before executing source, then use only in-memory input.
    try:
        module = importlib.import_module(request["test"][:-3])
        suite = unittest.defaultTestLoader.loadTestsFromModule(module)
        result = unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite)
        if result.testsRun == 0:
            print("No tests discovered")
            return 2
        return 0 if result.wasSuccessful() else 1
    except BaseException:
        traceback.print_exc()
        return 1


def run(request):
    if not sys.platform.startswith("linux"):
        raise RuntimeError("sandbox requires Linux")
    python = "/usr/bin/python3"
    if not os.path.isfile(python):
        raise RuntimeError("/usr/bin/python3 unavailable")
    payload = json.dumps(validate(request)).encode()
    with tempfile.TemporaryDirectory(prefix="phone-tests-") as directory:
        proc = subprocess.Popen(
            [python, "-IB", os.path.abspath(__file__), "--child"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            cwd=directory,
            env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
            close_fds=True,
            start_new_session=True,
        )
        sel = None
        # Input is bounded and child reads it immediately.
        try:
            proc.stdin.write(payload)
            proc.stdin.close()
            sel = selectors.DefaultSelector()
            sel.register(proc.stdout, selectors.EVENT_READ)
            output = bytearray()
            deadline = time.monotonic() + WALL_SECONDS
            truncated = False
            timed_out = False
            while True:
                left = deadline - time.monotonic()
                if left <= 0:
                    timed_out = True
                    break
                ready = sel.select(min(left, 0.2))
                if ready:
                    block = os.read(proc.stdout.fileno(), 8192)
                    if not block:
                        break
                    output.extend(block)
                    if len(output) > MAX_OUTPUT:
                        truncated = True
                        del output[MAX_OUTPUT:]
                        break
                if proc.poll() is not None and not ready:
                    break
            if timed_out or truncated:
                os.killpg(proc.pid, signal.SIGKILL)
            proc.wait(timeout=2)
            # A clean exit without a runner summary is not a passing suite.
            # Test output itself remains untrusted, like any project-supplied code.
            success = re.search(rb"Ran [1-9][0-9]* tests? in [^\n]+\n\s*OK(?: \([^\n]+\))?\s*$", output)
            return {
                "ok": proc.returncode == 0 and bool(success) and not timed_out and not truncated,
                "exit_code": proc.returncode,
                "timeout": timed_out,
                "output_limited": truncated,
                "output": output.decode("utf-8", "replace"),
            }
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
            if sel is not None:
                sel.close()
            proc.stdout.close()
            proc.stdin.close()


def main():
    try:
        if sys.argv[1:] == ["--child"]:
            return child()
        if sys.argv[1:]:
            raise ValueError("no arguments expected")
        print(json.dumps(run(read_request()), ensure_ascii=False))
        return 0
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
