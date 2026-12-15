#!/usr/bin/env python3
"""Bounded text-file operations in the phone-lab workspace.

This interface intentionally cannot execute commands. Requests and responses are
single JSON objects on stdin and stdout. Existing files require an expected hash.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import stat
import sys

MAX_BYTES = 256 * 1024
MAX_INPUT = 2 * MAX_BYTES + 4096
MAX_ENTRIES = 500
MAX_DEPTH = 12
EXTENSIONS = {
    ".py",
    ".js",
    ".mjs",
    ".cjs",
    ".ts",
    ".tsx",
    ".jsx",
    ".html",
    ".css",
    ".json",
    ".toml",
    ".yaml",
    ".yml",
    ".md",
    ".txt",
    ".sh",
    ".c",
    ".h",
    ".cpp",
    ".rs",
    ".go",
    ".sql",
}
SPECIAL_NAMES = {"Makefile", ".gitignore"}
PART = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}$")
DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_NONBLOCK", 0)


class WorkspaceError(Exception):
    pass


def parts(path, *, directory=False):
    if not isinstance(path, str):
        raise WorkspaceError("path must be a string")
    if directory and path == ".":
        return []
    items = path.split("/")
    if not 1 <= len(items) <= MAX_DEPTH:
        raise WorkspaceError("invalid path depth")
    for i, item in enumerate(items):
        if not PART.fullmatch(item) and not (i == len(items) - 1 and item in SPECIAL_NAMES):
            raise WorkspaceError("invalid path component")
    if (
        not directory
        and items[-1] not in SPECIAL_NAMES
        and Path(items[-1]).suffix.lower() not in EXTENSIONS
    ):
        raise WorkspaceError("file type is not supported")
    return items


def digest(data):
    return hashlib.sha256(data).hexdigest()


class Workspace:
    def __init__(self, root):
        # root is chosen by the caller. The CLI opens both components relative to
        # the home descriptor to reject substituted symlinked project directories.
        self.fd = os.open(root, DIR_FLAGS)

    @classmethod
    def for_phone(cls):
        fd = os.open(str(Path.home()), DIR_FLAGS)
        try:
            for item in ("projects", "phone-lab"):
                next_fd = os.open(item, DIR_FLAGS, dir_fd=fd)
                os.close(fd)
                fd = next_fd
            obj = cls.__new__(cls)
            obj.fd = fd
            return obj
        except Exception:
            os.close(fd)
            raise

    def close(self):
        os.close(self.fd)

    def parent(self, items):
        fd = os.dup(self.fd)
        try:
            for part in items:
                new_fd = os.open(part, DIR_FLAGS, dir_fd=fd)
                os.close(fd)
                fd = new_fd
            return fd
        except Exception:
            os.close(fd)
            raise

    @staticmethod
    def read_file(parent, name):
        fd = os.open(name, FILE_FLAGS, dir_fd=parent)
        try:
            metadata = os.fstat(fd)
            if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
                raise WorkspaceError("only unlinked regular files are supported")
            if metadata.st_size > MAX_BYTES:
                raise WorkspaceError("file is too large")
            chunks, size = [], 0
            while True:
                chunk = os.read(fd, min(65536, MAX_BYTES + 1 - size))
                if not chunk:
                    break
                chunks.append(chunk)
                size += len(chunk)
                if size > MAX_BYTES:
                    raise WorkspaceError("file is too large")
            data = b"".join(chunks)
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError as exc:
                raise WorkspaceError("file must be UTF-8 text") from exc
            if "\x00" in text:
                raise WorkspaceError("file must be UTF-8 text")
            return text, digest(data), metadata
        finally:
            os.close(fd)

    def run(self, request):
        if not isinstance(request, dict):
            raise WorkspaceError("request must be an object")
        operation = request.get("op")
        if operation == "list":
            items = parts(request.get("path", "."), directory=True)
            fd = self.parent(items)
            try:
                names = sorted(os.listdir(fd))
                if len(names) > MAX_ENTRIES:
                    raise WorkspaceError("directory has too many entries")
                result = []
                for name in names:
                    try:
                        st = os.stat(name, dir_fd=fd, follow_symlinks=False)
                        if stat.S_ISDIR(st.st_mode) and PART.fullmatch(name):
                            result.append({"name": name, "type": "directory"})
                        elif (
                            stat.S_ISREG(st.st_mode)
                            and st.st_nlink == 1
                            and (
                                name in SPECIAL_NAMES
                                or (PART.fullmatch(name) and Path(name).suffix.lower() in EXTENSIONS)
                            )
                        ):
                            result.append({"name": name, "type": "file", "bytes": st.st_size})
                    except FileNotFoundError:
                        continue
                return {"ok": True, "entries": result}
            finally:
                os.close(fd)
        if operation == "mkdir":
            items = parts(request.get("path"), directory=True)
            if not items:
                raise WorkspaceError("workspace already exists")
            parent = self.parent(items[:-1])
            try:
                os.mkdir(items[-1], 0o700, dir_fd=parent)
                return {"ok": True}
            finally:
                os.close(parent)
        if operation not in {"read", "write", "replace"}:
            raise WorkspaceError("unknown operation")
        items = parts(request.get("path"))
        parent = self.parent(items[:-1])
        try:
            name = items[-1]
            if operation == "read":
                value, sha, _ = self.read_file(parent, name)
                return {"ok": True, "content": value, "sha256": sha}
            if "expected_sha256" not in request:
                raise WorkspaceError("expected_sha256 is required, null for a new file")
            expected = request["expected_sha256"]
            metadata = None
            if expected is not None:
                if not isinstance(expected, str) or not re.fullmatch(r"[a-f0-9]{64}", expected):
                    raise WorkspaceError("expected_sha256 must be a lowercase SHA-256")
                value, actual, metadata = self.read_file(parent, name)
                if actual != expected:
                    raise WorkspaceError("file changed since it was read")
            elif operation == "replace":
                raise WorkspaceError("replace requires an existing file hash")
            if operation == "write":
                value = request.get("content")
                if not isinstance(value, str):
                    raise WorkspaceError("content must be a string")
            else:
                old, new = request.get("old"), request.get("new")
                if not isinstance(old, str) or not old or not isinstance(new, str):
                    raise WorkspaceError("old must be non-empty and new must be a string")
                if value.count(old) != 1:
                    raise WorkspaceError("old text must match exactly once")
                value = value.replace(old, new, 1)
            if "\x00" in value:
                raise WorkspaceError("content must be UTF-8 text")
            try:
                data = value.encode("utf-8")
            except UnicodeEncodeError as exc:
                raise WorkspaceError("content must be UTF-8 text") from exc
            if len(data) > MAX_BYTES:
                raise WorkspaceError("file is too large")
            temp = ".phone-lab-" + secrets.token_hex(16)
            fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=parent)
            try:
                if metadata is not None:
                    os.fchmod(fd, stat.S_IMODE(metadata.st_mode) & 0o777)
                with os.fdopen(fd, "wb") as stream:
                    stream.write(data)
                    stream.flush()
                    os.fsync(stream.fileno())
                if expected is None:
                    # link fails rather than overwriting a file created in the meantime.
                    os.link(temp, name, src_dir_fd=parent, dst_dir_fd=parent, follow_symlinks=False)
                else:
                    # Recheck immediately before atomic replacement. Other programs
                    # running as this user can still race this advisory check.
                    _, current, now = self.read_file(parent, name)
                    if current != expected or (now.st_dev, now.st_ino) != (
                        metadata.st_dev,
                        metadata.st_ino,
                    ):
                        raise WorkspaceError("file changed since it was read")
                    os.replace(temp, name, src_dir_fd=parent, dst_dir_fd=parent)
                return {"ok": True, "sha256": digest(data), "bytes": len(data)}
            finally:
                try:
                    os.unlink(temp, dir_fd=parent)
                except FileNotFoundError:
                    pass
        finally:
            os.close(parent)


def main():
    try:
        raw = sys.stdin.buffer.read(MAX_INPUT + 1)
        if len(raw) > MAX_INPUT:
            raise WorkspaceError("request too large")
        request = json.loads(raw)
        workspace = Workspace.for_phone()
        try:
            response = workspace.run(request)
        finally:
            workspace.close()
        print(json.dumps(response, ensure_ascii=True))
    except (ValueError, OSError, WorkspaceError) as exc:
        # Keep the response useful without exposing a traceback or host paths.
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=True))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
