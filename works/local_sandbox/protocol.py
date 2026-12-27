"""Строгий контракт runner protocol v1. Не граница изоляции сама по себе."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

MAX_CODE = 32_768
MAX_INPUT = 16_384
MAX_FILE = 8_192
MAX_FILES = 8
MAX_TOTAL_FILES = 32_768
MAX_OUTPUT = 10_000
MAX_WIRE = 128_000
LANGUAGES = frozenset({'python', 'cpp', 'c', 'java', 'javascript'})
_RESERVED = frozenset({'submission.py', 'submission.cpp', 'submission.c', 'Main.java', 'submission.js', 'program'})
_FILENAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z')


class ProtocolError(ValueError):
    """Неподдерживаемый/слишком большой запрос либо ответ."""


def _text(value: Any, limit: int, field: str) -> str:
    if not isinstance(value, str):
        raise ProtocolError(f'{field}: expected text')
    try:
        data = value.encode('utf-8', 'strict')
    except UnicodeError as exc:
        raise ProtocolError(f'{field}: invalid unicode') from exc
    if '\x00' in value or len(data) > limit:
        raise ProtocolError(f'{field}: invalid size or NUL')
    return value


def _file_name(name: Any) -> str:
    if not isinstance(name, str) or not _FILENAME.fullmatch(name) or '..' in name:
        raise ProtocolError('invalid filename')
    if name in _RESERVED:
        raise ProtocolError('reserved filename')
    return name


def _unique_pairs(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ProtocolError('duplicate JSON key')
        out[key] = value
    return out


def load_json(data: bytes, limit: int = MAX_WIRE):
    if not isinstance(data, bytes) or len(data) > limit:
        raise ProtocolError('invalid wire length')
    try:
        return json.loads(data.decode('utf-8', 'strict'), object_pairs_hook=_unique_pairs,
                          parse_constant=lambda _: (_ for _ in ()).throw(ProtocolError('nonfinite JSON value')))
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ProtocolError('invalid JSON') from exc


@dataclass(frozen=True)
class Job:
    language: str
    code: str
    stdin: str
    files: tuple[tuple[str, str | None], ...]
    prelude: str

    @classmethod
    def from_mapping(cls, value: Any) -> 'Job':
        if not isinstance(value, dict) or set(value) != {'language', 'code', 'stdin', 'files', 'prelude'}:
            raise ProtocolError('unexpected job fields')
        language = value['language']
        if not isinstance(language, str) or language not in LANGUAGES:
            raise ProtocolError('unsupported language')
        code = _text(value['code'], MAX_CODE, 'code')
        if not code.strip():
            raise ProtocolError('empty source')
        prelude = _text(value['prelude'], 2048, 'prelude')
        if prelude and language != 'python':
            raise ProtocolError('prelude only for python')
        stdin = _text(value['stdin'], MAX_INPUT, 'stdin')
        files = value['files']
        if not isinstance(files, dict) or len(files) > MAX_FILES:
            raise ProtocolError('invalid files')
        entries = []
        total = 0
        for name, contents in files.items():
            name = _file_name(name)
            if contents is not None:
                contents = _text(contents, MAX_FILE, 'file')
                total += len(contents.encode('utf-8'))
            entries.append((name, contents))
        if total > MAX_TOTAL_FILES:
            raise ProtocolError('file budget exceeded')
        return cls(language, code, stdin, tuple(entries), prelude)

    def wire(self) -> bytes:
        data = json.dumps({'language': self.language, 'code': self.code, 'stdin': self.stdin,
                           'files': dict(self.files), 'prelude': self.prelude}, ensure_ascii=False,
                          separators=(',', ':')).encode('utf-8')
        if len(data) > MAX_WIRE:
            raise ProtocolError('job wire budget exceeded')
        return data


@dataclass(frozen=True)
class Outcome:
    status: str
    stdout: str
    stderr: str
    files: tuple[tuple[str, str], ...]

    @classmethod
    def from_wire(cls, data: bytes, job: Job) -> 'Outcome':
        value = load_json(data)
        if not isinstance(value, dict) or set(value) != {'version', 'status', 'stdout', 'stderr', 'files'}:
            raise ProtocolError('unexpected outcome fields')
        if type(value['version']) is not int or value['version'] != 1:
            raise ProtocolError('unexpected protocol version')
        status = value['status']
        if status not in ('success', 'student_execution_error', 'timeout', 'resource_limit'):
            raise ProtocolError('unexpected status')
        stdout = _text(value['stdout'], MAX_OUTPUT, 'stdout')
        stderr = _text(value['stderr'], MAX_OUTPUT, 'stderr')
        files = value['files']
        allowed = {name for name, _ in job.files}
        if not isinstance(files, dict) or not set(files).issubset(allowed):
            raise ProtocolError('unexpected output files')
        entries = [(_file_name(name), _text(contents, MAX_FILE, 'output file'))
                   for name, contents in files.items()]
        if sum(len(text.encode('utf-8')) for _, text in entries) > MAX_TOTAL_FILES:
            raise ProtocolError('output file budget exceeded')
        return cls(status, stdout, stderr, tuple(entries))
