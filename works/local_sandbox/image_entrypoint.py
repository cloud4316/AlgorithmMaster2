#!/usr/bin/python3 -I
"""Entrypoint для утверждённого образа. НИКОГДА не запускать на хосте.

Привязка: /opt/am-runner/entrypoint.py, uid=65532, tmpfs /work, read-only rootfs.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import selectors
import signal
import stat
import subprocess
import sys
import time

# При запуске Python -I доверенный read-only каталог намеренно добавляется явно.
if __name__ == '__main__':
    sys.path.insert(0, '/opt/am-runner')
    from protocol import Job, MAX_WIRE, MAX_OUTPUT, MAX_FILE, MAX_TOTAL_FILES, load_json
else:
    from .protocol import Job, MAX_WIRE, MAX_OUTPUT, MAX_FILE, MAX_TOTAL_FILES, load_json

WORK = Path('/work')
SAFE_ENV = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'HOME': '/work', 'TMPDIR': '/tmp',
            'PYTHONIOENCODING': 'utf-8'}


def _execution_guard():
    # Это только предохранитель, НЕ гарантия контейнеризации. Границу обеспечивает
    # утверждённая VM/daemon, inspect до старта и независимая приёмка.
    if sys.platform != 'linux' or os.getuid() != 65532 or os.getgid() != 65532:
        raise RuntimeError('not an approved container process')
    if Path(__file__).resolve() != Path('/opt/am-runner/entrypoint.py') or Path.cwd() != WORK:
        raise RuntimeError('invalid runner location')
    if not os.statvfs('/').f_flag & os.ST_RDONLY or not WORK.is_mount():
        raise RuntimeError('unexpected root/work mounts')


def _write_file(name, text):
    fd = os.open(WORK / name, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as f:
        f.write(text.encode('utf-8'))


def _read_file(name):
    try:
        fd = os.open(WORK / name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return None
    with os.fdopen(fd, 'rb') as f:
        st = os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size > MAX_FILE:
            return None
        data = f.read(MAX_FILE + 1)
    if len(data) > MAX_FILE:
        return None
    try:
        text = data.decode('utf-8', 'strict')
        return text if '\x00' not in text else None
    except UnicodeError:
        return None


def _run_process(argv, data, timeout):
    """Внутри контейнера: ограниченные неблокирующие stdout/stderr и deadline."""
    p = subprocess.Popen(argv, cwd=WORK, env=SAFE_ENV, shell=False, stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True, close_fds=True)
    output = {'out': bytearray(), 'err': bytearray()}
    pending = memoryview(data)
    deadline = time.monotonic() + timeout
    result = 'success'
    selector = selectors.DefaultSelector()
    try:
        for stream, name, event in ((p.stdout, 'out', selectors.EVENT_READ),
                                    (p.stderr, 'err', selectors.EVENT_READ),
                                    (p.stdin, 'in', selectors.EVENT_WRITE)):
            os.set_blocking(stream.fileno(), False)
            selector.register(stream, event, name)
        while selector.get_map():
            left = deadline - time.monotonic()
            if left <= 0:
                result = 'timeout'
                break
            for key, _ in selector.select(min(0.1, left)):
                stream, name = key.fileobj, key.data
                try:
                    if name == 'in':
                        if pending:
                            n = os.write(stream.fileno(), pending[:4096])
                            pending = pending[n:]
                        if not pending:
                            selector.unregister(stream)
                            stream.close()
                    else:
                        chunk = os.read(stream.fileno(), 4096)
                        if not chunk:
                            selector.unregister(stream)
                            stream.close()
                        elif len(output[name]) + len(chunk) > MAX_OUTPUT:
                            result = 'resource_limit'
                            break
                        else:
                            output[name].extend(chunk)
                except BlockingIOError:
                    continue
                except BrokenPipeError:
                    if name != 'in':
                        raise
                    selector.unregister(stream)
                    stream.close()
            if result != 'success':
                break
        if result == 'success':
            try:
                if p.wait(timeout=max(0.01, deadline - time.monotonic())) != 0:
                    result = 'student_execution_error'
            except subprocess.TimeoutExpired:
                result = 'timeout'
    finally:
        selector.close()
        # Уничтожаем процессную группу, даже если исходный процесс завершился;
        # оставшиеся в другом сеансе процессы затем уничтожаются при rm контейнера.
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        p.wait(timeout=2)
        for stream in (p.stdin, p.stdout, p.stderr):
            if not stream.closed:
                stream.close()
    def decode(data):
        # Замена invalid UTF-8 может расширить вывод; повторно ограничиваем UTF-8.
        return bytes(data).decode('utf-8', 'replace').replace('\x00', '\ufffd').encode('utf-8')[:MAX_OUTPUT].decode('utf-8', 'ignore')
    return result, decode(output['out']), decode(output['err'])


def _program(job):
    if job.language == 'python':
        _write_file('submission.py', (job.prelude + '\n' if job.prelude else '') + job.code)
        return None, ['/usr/bin/python3', '-I', '-B', '/work/submission.py']
    if job.language == 'javascript':
        _write_file('submission.js', job.code)
        return None, ['/usr/bin/node', '--max-old-space-size=128', '/work/submission.js']
    if job.language == 'cpp':
        _write_file('submission.cpp', job.code)
        return ['/usr/bin/g++', '-std=c++17', '-O0', '/work/submission.cpp', '-o', '/work/program'], ['/work/program']
    if job.language == 'c':
        _write_file('submission.c', job.code)
        return ['/usr/bin/gcc', '-std=c17', '-O0', '/work/submission.c', '-o', '/work/program'], ['/work/program']
    if job.language == 'java':
        _write_file('Main.java', job.code)
        return ['/usr/bin/javac', '-J-Xmx128m', '-proc:none', '/work/Main.java'], ['/usr/bin/java', '-Xmx128m', '-XX:ActiveProcessorCount=1', '-cp', '/work', 'Main']
    raise RuntimeError('unsupported language')


def execute(job):
    _execution_guard()
    for name, contents in job.files:
        if contents is not None:
            _write_file(name, contents)
    compile_argv, run_argv = _program(job)
    if compile_argv:
        status, stdout, stderr = _run_process(compile_argv, b'', 7.0)
        if status != 'success':
            return {'version': 1, 'status': status, 'stdout': stdout, 'stderr': stderr, 'files': {}}
    status, stdout, stderr = _run_process(run_argv, job.stdin.encode('utf-8'), 7.0)
    files = {}
    total = 0
    if status == 'success':
        for name, _ in job.files:
            content = _read_file(name)
            if content is not None:
                total += len(content.encode('utf-8'))
                if total > MAX_TOTAL_FILES:
                    status = 'resource_limit'
                    files = {}
                    break
                files[name] = content
    return {'version': 1, 'status': status, 'stdout': stdout, 'stderr': stderr, 'files': files}


def main():
    try:
        if sys.argv[1:] != ['--protocol-v1']:
            return 2
        _execution_guard()
        job = Job.from_mapping(load_json(sys.stdin.buffer.read(MAX_WIRE + 1)))
        result = execute(job)
        data = json.dumps(result, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        if len(data) > MAX_WIRE:
            return 2
        sys.stdout.buffer.write(data)
        sys.stdout.buffer.flush()
        return 0
    except Exception:
        # Отказ инфраструктуры без stacktrace, путей и данных задания.
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
