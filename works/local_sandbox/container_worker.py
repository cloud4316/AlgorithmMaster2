"""Опциональный Linux rootless Docker worker; не активирует автоматическое оценивание.

Контейнерная граница требует независимой приёмки на выделенной Linux VM.
Windows, удалённый или привилегированный daemon: отказ до передачи задания.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import stat
import signal
import subprocess
import sys
import threading
import time
import uuid

from .protocol import Job, Outcome, ProtocolError, MAX_WIRE, load_json

IMAGE_RE = re.compile(r'sha256:[a-f0-9]{64}\Z')
ID_RE = re.compile(r'[a-f0-9]{64}\Z')
NAME_RE = re.compile(r'am-runner-[a-f0-9]{32}\Z')
LABEL = 'org.algorithmmaster.runner'
ENTRYPOINT = '/opt/am-runner/entrypoint.py'
TMPFS = {'/work': 'rw,nosuid,nodev,size=64m,mode=0700,uid=65532,gid=65532',
         '/tmp': 'rw,noexec,nosuid,nodev,size=16m,mode=1777'}
MEMORY = 512 * 1024 * 1024
NANO_CPUS = 750_000_000
PIDS = 64
COMMAND_SECONDS = 8.0
JOB_SECONDS = 20.0
CAPTURE_LIMIT = 256_000
CONTAINER_ENV = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'HOME': '/work',
                 'TMPDIR': '/tmp', 'PYTHONIOENCODING': 'utf-8'}


class Denied(RuntimeError):
    """Непроверенная конфигурация, ошибка инфраструктуры или неопределённый результат."""


def require(condition, detail):
    if not condition:
        raise Denied(detail)


def _mapping(obj):
    require(isinstance(obj, dict), 'expected object')
    return obj


def _one_object(data):
    result = load_json(data, CAPTURE_LIMIT)
    require(isinstance(result, list) and len(result) == 1, 'unexpected inspect result')
    return _mapping(result[0])


def _empty(value):
    return value in (None, '', [], {})


@dataclass(frozen=True)
class Config:
    image_id: str
    docker_binary: Path
    socket: Path
    empty_cli_config: Path
    lock_path: Path

    @classmethod
    def load(cls, filename):
        # Только Linux, обычный uid, root-owned immutable approval record.
        require(sys.platform.startswith('linux') and hasattr(os, 'geteuid') and os.geteuid() > 0,
                'dedicated non-root Linux worker required')
        p = Path(filename)
        require(p.is_absolute() and p.resolve() == p, 'absolute nonsymlink approval file required')
        fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, 'rb') as f:
            info = os.fstat(f.fileno())
            require(stat.S_ISREG(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o022,
                    'root-owned approval record required')
            raw = f.read(4097)
        obj = load_json(raw, 4096)
        require(isinstance(obj, dict) and set(obj) == {'version', 'approved', 'dedicated_vm_verified', 'approved_image_id', 'docker_binary'},
                'invalid approval record')
        require(type(obj['version']) is int and obj['version'] == 1 and obj['approved'] is True and
                obj['dedicated_vm_verified'] is True,
                'worker not approved')
        image = obj['approved_image_id']
        require(isinstance(image, str) and IMAGE_RE.fullmatch(image), 'immutable approved image ID required')
        binary = Path(obj['docker_binary'])
        require(binary in (Path('/usr/bin/docker'), Path('/usr/local/bin/docker')) and binary.resolve() == binary,
                'approved local Docker executable required')
        meta = binary.stat()
        require(stat.S_ISREG(meta.st_mode) and meta.st_uid == 0 and not meta.st_mode & 0o022,
                'root-owned Docker executable required')
        uid = os.geteuid()
        base = Path('/run/user') / str(uid)
        socket = base / 'docker.sock'
        cli = base / 'am-runner-empty-config'
        lock = base / 'am-runner.lock'
        for path in (base, socket, cli):
            require(path.resolve() == path, 'symlinked runtime location refused')
        meta = base.stat()
        require(stat.S_ISDIR(meta.st_mode) and meta.st_uid == uid and not meta.st_mode & 0o077,
                'private runtime directory required')
        meta = socket.stat()
        require(stat.S_ISSOCK(meta.st_mode) and meta.st_uid == uid and not meta.st_mode & 0o022,
                'private local rootless socket required')
        meta = cli.stat()
        require(stat.S_ISDIR(meta.st_mode) and meta.st_uid == uid and not meta.st_mode & 0o077 and not any(cli.iterdir()),
                'empty private Docker CLI config required')
        return cls(image, binary, socket, cli, lock)


@dataclass(frozen=True)
class CommandResult:
    code: int
    stdout: bytes
    stderr: bytes
    limit: bool = False
    timeout: bool = False


def bounded_command(argv, data=None, *, env, limit=CAPTURE_LIMIT, timeout=COMMAND_SECONDS):
    """Без shell. Потоки ограничены, deadline распространяется на CLI stdin/stdout/stderr."""
    process = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               shell=False, env=env, close_fds=True, start_new_session=True)
    buffers = [bytearray(), bytearray()]
    oversize = threading.Event()
    pipe_error = threading.Event()

    def kill_session():
        # start_new_session создаёт собственную группу CLI; не затрагиваем daemon
        # и другие задачи. При timeout/зависших pipes уничтожаем только её.
        try:
            if sys.platform.startswith('linux'):
                os.killpg(process.pid, signal.SIGKILL)
            elif process.poll() is None:
                process.kill()
        except ProcessLookupError:
            pass

    def read(pipe, index):
        try:
            while True:
                block = pipe.read(4096)
                if not block:
                    return
                target = buffers[index]
                if len(target) + len(block) > limit:
                    oversize.set()
                    return
                target.extend(block)
        except OSError:
            pipe_error.set()

    def write():
        try:
            if data is not None:
                process.stdin.write(data)
                process.stdin.flush()
        except (BrokenPipeError, OSError):
            # Команда имеет право закрыть stdin; её статус и протокол проверяются отдельно.
            pass
        finally:
            process.stdin.close()

    threads = [threading.Thread(target=read, args=(process.stdout, 0), daemon=True),
               threading.Thread(target=read, args=(process.stderr, 1), daemon=True),
               threading.Thread(target=write, daemon=True)]
    for thread in threads:
        thread.start()
    deadline = time.monotonic() + timeout
    timed_out = False
    try:
        while process.poll() is None:
            if oversize.is_set() or pipe_error.is_set() or time.monotonic() >= deadline:
                timed_out = time.monotonic() >= deadline
                kill_session()
                break
            time.sleep(0.01)
        process.wait(timeout=2)
        for thread in threads:
            thread.join(timeout=max(0.0, min(0.5, deadline - time.monotonic())))
        if any(thread.is_alive() for thread in threads):
            kill_session()
            for thread in threads:
                thread.join(timeout=0.5)
            raise Denied('CLI pipe did not close by deadline')
        if pipe_error.is_set():
            raise Denied('CLI I/O failure')
        return CommandResult(process.returncode, bytes(buffers[0]), bytes(buffers[1]), oversize.is_set(), timed_out)
    finally:
        if process.poll() is None:
            kill_session()
            process.wait(timeout=2)
        # Не закрываем буферизированный pipe под заблокированным reader.
        if not threads[0].is_alive():
            process.stdout.close()
        if not threads[1].is_alive():
            process.stderr.close()


@contextmanager
def exclusive(config):
    import fcntl
    fd = os.open(config.lock_path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    try:
        meta = os.fstat(fd)
        require(stat.S_ISREG(meta.st_mode) and meta.st_uid == os.geteuid() and not meta.st_mode & 0o077,
                'unsafe worker lock')
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        os.lseek(fd, 0, os.SEEK_SET)
        require(os.read(fd, 32) == b'', 'worker quarantine: administrator review required')
        # Записываем durable in-flight marker до любых команд daemon; при сбое
        # процесса или cleanup остаётся marker, следующий запуск запрещён.
        os.lseek(fd, 0, os.SEEK_SET)
        os.write(fd, b'in-flight\n')
        os.fsync(fd)
        yield fd
    finally:
        os.close(fd)


def validate_info(info):
    info = _mapping(info)
    options = info.get('SecurityOptions')
    require(isinstance(options, list) and all(isinstance(x, str) for x in options), 'missing security options')
    require('name=rootless' in options and 'name=seccomp,profile=builtin' in options,
            'rootless with builtin seccomp required')
    # Docker rootless не поддерживает AppArmor (см. official Known limitations).
    # Это НЕ основание считать MAC включённым: обязательна отдельная VM,
    # attest root-owned approval record, отсутствие shared FS и секретов.
    require(info.get('OSType') == 'linux' and info.get('CgroupVersion') == '2' and
            info.get('CgroupDriver') == 'systemd', 'delegated cgroup v2 required')
    for key in ('MemoryLimit', 'SwapLimit', 'PidsLimit', 'CPUCfsQuota'):
        require(info.get(key) is True, 'runtime limits unavailable')


def validate_environment(entries):
    require(isinstance(entries, list) and all(isinstance(item, str) and '=' in item for item in entries),
            'invalid contained environment')
    values = {}
    for item in entries:
        key, value = item.split('=', 1)
        require(key not in values, 'duplicate environment variable')
        values[key] = value
    # Не логируем имена и значения неподтверждённых переменных.
    require(values == CONTAINER_ENV, 'unapproved image/container environment')


def validate_image(data, image_id):
    image = _one_object(data)
    require(image.get('Id') == image_id and image.get('Os') == 'linux', 'image mismatch')
    config = _mapping(image.get('Config'))
    validate_environment(config.get('Env'))
    require(_empty(config.get('Volumes')) and _empty(config.get('OnBuild')), 'unapproved image volume/trigger')
    require(config.get('Entrypoint') == [ENTRYPOINT], 'image entrypoint mismatch')
    require(_mapping(config.get('Labels')).get('org.algorithmmaster.protocol') == '1', 'image protocol mismatch')


def create_args(name, image_id):
    require(NAME_RE.fullmatch(name) is not None and IMAGE_RE.fullmatch(image_id) is not None, 'invalid fixed job identity')
    return ['container', 'create', '--pull=never', '--interactive', '--name', name,
            '--label', LABEL + '=1', '--label', LABEL + '.job=' + name,
            '--user=65532:65532', '--network=none', '--ipc=private', '--cgroupns=private',
            '--cap-drop=ALL', '--security-opt=no-new-privileges=true', '--read-only',
            '--workdir=/work', '--entrypoint=' + ENTRYPOINT,
            '--tmpfs=/work:' + TMPFS['/work'], '--tmpfs=/tmp:' + TMPFS['/tmp'],
            '--memory=512m', '--memory-swap=512m', '--cpus=0.75', '--pids-limit=64',
            '--ulimit=nofile=128:128', '--log-driver=none', '--no-healthcheck',
            image_id, '--protocol-v1']


def owned_identity(obj, name, cid=None):
    require(obj.get('Name') == '/' + name, 'container name mismatch')
    actual = obj.get('Id')
    require(isinstance(actual, str) and ID_RE.fullmatch(actual) and (cid is None or actual == cid), 'container ID mismatch')
    labels = _mapping(_mapping(obj.get('Config')).get('Labels'))
    require(labels.get(LABEL) == '1' and labels.get(LABEL + '.job') == name, 'container ownership mismatch')
    return actual


def validate_container(obj, name, cid, image_id):
    owned_identity(obj, name, cid)
    require(obj.get('Image') == image_id, 'container image mismatch')
    cfg = _mapping(obj.get('Config'))
    validate_environment(cfg.get('Env'))
    h = _mapping(obj.get('HostConfig'))
    state = _mapping(obj.get('State'))
    require(state.get('Status') == 'created' and state.get('Running') is False, 'unexpected state')
    require(cfg.get('User') == '65532:65532' and cfg.get('WorkingDir') == '/work' and
            cfg.get('Entrypoint') == [ENTRYPOINT] and cfg.get('Cmd') == ['--protocol-v1'] and
            cfg.get('OpenStdin') is True and cfg.get('Tty') is False, 'unexpected process config')
    require(_empty(cfg.get('Volumes')) and _empty(cfg.get('ExposedPorts')), 'unexpected image volume/ports')
    require(h.get('Privileged') is False and h.get('ReadonlyRootfs') is True and
            h.get('NetworkMode') == 'none' and h.get('IpcMode') == 'private' and
            h.get('CgroupnsMode') == 'private' and h.get('PidMode') in ('', 'private') and
            h.get('UTSMode') in ('', 'private') and h.get('UsernsMode') in ('', 'private') and
            h.get('Runtime') == 'runc', 'isolation mismatch')
    require(h.get('CapDrop') in (['ALL'], ['all']) and _empty(h.get('CapAdd')), 'capability mismatch')
    require(h.get('SecurityOpt') in (['no-new-privileges=true'], ['no-new-privileges']), 'security option mismatch')
    for key in ('Binds', 'Mounts', 'VolumesFrom', 'Devices', 'DeviceRequests', 'DeviceCgroupRules',
                'ExtraHosts', 'Links', 'PortBindings', 'GroupAdd', 'Dns', 'DnsOptions', 'DnsSearch', 'Sysctls'):
        require(_empty(h.get(key)), 'unexpected host resource mapping')
    require(h.get('PublishAllPorts') is False and h.get('AutoRemove') is False, 'unexpected lifecycle/ports')
    require(h.get('Tmpfs') == TMPFS, 'tmpfs mismatch')
    require(h.get('Memory') == MEMORY and h.get('MemorySwap') == MEMORY and
            h.get('NanoCpus') == NANO_CPUS and h.get('PidsLimit') == PIDS, 'resource limits mismatch')
    require(h.get('Ulimits') == [{'Name': 'nofile', 'Soft': 128, 'Hard': 128}], 'nofile limit mismatch')
    require(_mapping(h.get('LogConfig')).get('Type') == 'none', 'persistent container logging refused')
    require(_mapping(h.get('RestartPolicy')).get('Name') in ('no', ''), 'restart policy refused')
    for mount in obj.get('Mounts') or []:
        require(isinstance(mount, dict) and mount.get('Type') == 'tmpfs' and mount.get('Destination') in TMPFS,
                'unexpected mount')


@dataclass(frozen=True)
class Preview:
    status: str
    output: str = ''
    stderr: str = ''
    files: tuple = ()
    manual_review: bool = True
    execution_attempted: bool = False
    cleanup_confirmed: bool = False


class Worker:
    def __init__(self, config, capture=bounded_command):
        self.config = config
        self.capture = capture

    def _invoke(self, args, data=None, timeout=COMMAND_SECONDS):
        config = self.config
        argv = [str(config.docker_binary), '--config', str(config.empty_cli_config),
                '--host', 'unix://' + str(config.socket)] + args
        env = {'PATH': '/usr/bin:/bin', 'HOME': '/nonexistent', 'LANG': 'C.UTF-8'}
        result = self.capture(argv, data, env=env, timeout=timeout)
        require(not result.timeout and not result.limit and result.code == 0, 'local runtime command failed')
        return result.stdout

    def _listed(self):
        # Any previous owned jobs indicate cleanup uncertainty; block admission.
        data = self._invoke(['container', 'ls', '-a', '--filter', 'label=' + LABEL + '=1', '--format', '{{.ID}}', '--no-trunc'])
        ids = data.decode('ascii', 'strict').split()
        require(all(ID_RE.fullmatch(cid) for cid in ids), 'invalid container list')
        return ids

    def _preflight(self):
        validate_info(load_json(self._invoke(['info', '--format', '{{json .}}']), CAPTURE_LIMIT))
        require(not self._listed(), 'stale sandbox container: administrator review required')
        validate_image(self._invoke(['image', 'inspect', self.config.image_id]), self.config.image_id)

    def _inspect(self, name):
        return _one_object(self._invoke(['container', 'inspect', name]))

    def _cleanup(self, name, cid):
        try:
            ids = self._listed()
            if not ids:
                return cid is not None
            require(len(ids) == 1, 'unexpected sandbox container count')
            actual = owned_identity(self._inspect(name), name, cid)
            require(ids == [actual], 'cleanup identity mismatch')
            self._invoke(['container', 'rm', '-f', actual])
            return not self._listed()
        except (Denied, ProtocolError, OSError, UnicodeError, ValueError):
            return False

    def _run_locked(self, job):
        require(isinstance(job, Job), 'validated job required')
        data = job.wire()
        self._preflight()
        name = 'am-runner-' + uuid.uuid4().hex
        cid = None
        attempted = False
        outcome = None
        try:
            cid_text = self._invoke(create_args(name, self.config.image_id)).decode('ascii', 'strict').strip()
            require(ID_RE.fullmatch(cid_text) is not None, 'create identity mismatch')
            cid = cid_text
            validate_container(self._inspect(name), name, cid, self.config.image_id)
            attempted = True
            wire = self._invoke(['container', 'start', '--attach', '--interactive', cid], data, JOB_SECONDS)
            outcome = Outcome.from_wire(wire, job)
        except (Denied, ProtocolError, OSError, UnicodeError, ValueError, subprocess.SubprocessError):
            outcome = None
        finally:
            clean = self._cleanup(name, cid)
        if not clean or outcome is None:
            return Preview('infrastructure_error', execution_attempted=attempted, cleanup_confirmed=clean)
        return Preview(outcome.status, outcome.stdout, outcome.stderr, outcome.files, True, attempted, clean)

    def run(self, job):
        try:
            with exclusive(self.config) as fd:
                result = self._run_locked(job)
                if result.cleanup_confirmed:
                    os.ftruncate(fd, 0)
                    os.fsync(fd)
                return result
        except (Denied, ProtocolError, OSError, UnicodeError, ValueError, subprocess.SubprocessError):
            return Preview('sandbox_unavailable')


def run_approved(filename, job):
    """Публичный CLI-port: без конфигурации или на Windows не принимает задание."""
    try:
        config = Config.load(filename)
    except (Denied, ProtocolError, OSError, TypeError, ValueError):
        return Preview('sandbox_unavailable')
    return Worker(config).run(job)


def main():
    from dataclasses import asdict
    import argparse
    parser = argparse.ArgumentParser(description='Optional local preview; never grade')
    parser.add_argument('--approval', required=True)
    args = parser.parse_args()
    try:
        # Не читаем stdin с кодом до проверки утверждённой локальной конфигурации.
        config = Config.load(args.approval)
        job = Job.from_mapping(load_json(sys.stdin.buffer.read(MAX_WIRE + 1)))
        result = Worker(config).run(job)
    except (Denied, ProtocolError, OSError, ValueError):
        result = Preview('sandbox_unavailable')
    sys.stdout.write(json.dumps(asdict(result), ensure_ascii=True) + '\n')
    return 0 if result.status == 'success' else 1


if __name__ == '__main__':
    raise SystemExit(main())
