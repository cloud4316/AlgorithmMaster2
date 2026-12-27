"""Экспериментальный Python-поднабор → WebAssembly без WASI и host eval/exec.

Только знаковые i64: присваивание, арифметика, сравнения, if/while,
print(x), int(input()). Это не общий интерпретатор Python и не автопроверка оценок.
"""
from __future__ import annotations

import ast
import hashlib
import importlib
import importlib.metadata
import json
from pathlib import Path
import re
import sys
import threading
from dataclasses import dataclass

SOURCE_MAX = 8192
AST_MAX = 256
DEPTH_MAX = 32
VAR_MAX = 24
INPUT_MAX = 4096
OUTPUT_MAX = 10_000
FUEL = 100_000
WALL_SECONDS = 1.0
I64_MIN = -(1 << 63)
I64_MAX = (1 << 63) - 1
NAME = re.compile(r'[A-Za-z][A-Za-z0-9_]{0,31}\Z')
INT_LINE = re.compile(r'[+-]?[0-9]{1,19}\Z')
WASMTIME_VERSION = '51.0.0'
DLL_SHA256 = 'f16bb1d2d866d927d62f39fc316a74eb1fbc16be6e203436872e99b30c57ab56'

# Все инструкции модуля формируются из фиксированных шаблонов; имена пользователя
# заменяются индексами locals, значения проверяются как signed i64 до вставки.
_WAT_HELPERS = r'''
  (func $add (param $a i64) (param $b i64) (result i64) (local $r i64)
    (local.set $r (i64.add (local.get $a) (local.get $b)))
    (if (i64.lt_s (i64.and (i64.xor (local.get $a) (local.get $r))
                           (i64.xor (local.get $b) (local.get $r))) (i64.const 0))
      (then unreachable))
    (local.get $r))
  (func $sub (param $a i64) (param $b i64) (result i64) (local $r i64)
    (local.set $r (i64.sub (local.get $a) (local.get $b)))
    (if (i64.lt_s (i64.and (i64.xor (local.get $a) (local.get $b))
                           (i64.xor (local.get $a) (local.get $r))) (i64.const 0))
      (then unreachable))
    (local.get $r))
  (func $mul (param $a i64) (param $b i64) (result i64) (local $r i64)
    (if (i64.eqz (local.get $b)) (then (return (i64.const 0))))
    (local.set $r (i64.mul (local.get $a) (local.get $b)))
    (if (i64.ne (i64.div_s (local.get $r) (local.get $b)) (local.get $a))
      (then unreachable))
    (local.get $r))
  (func $floordiv (param $a i64) (param $b i64) (result i64) (local $q i64) (local $r i64)
    (local.set $q (i64.div_s (local.get $a) (local.get $b)))
    (local.set $r (i64.rem_s (local.get $a) (local.get $b)))
    (if (i32.and (i64.ne (local.get $r) (i64.const 0))
                 (i64.lt_s (i64.xor (local.get $a) (local.get $b)) (i64.const 0)))
      (then (local.set $q (i64.sub (local.get $q) (i64.const 1)))))
    (local.get $q))
  (func $mod (param $a i64) (param $b i64) (result i64) (local $r i64)
    (local.set $r (i64.rem_s (local.get $a) (local.get $b)))
    (if (i32.and (i64.ne (local.get $r) (i64.const 0))
                 (i64.lt_s (i64.xor (local.get $a) (local.get $b)) (i64.const 0)))
      (then (local.set $r (i64.add (local.get $r) (local.get $b)))))
    (local.get $r))
'''


class Unsupported(ValueError):
    """Конструкция выходит за явно ограниченное учебное подмножество."""


def _constant(x: int) -> str:
    if type(x) is not int or not I64_MIN <= x <= I64_MAX:
        raise Unsupported('only signed 64-bit integer literals')
    return f'(i64.const {x})'


def _is_call(node, name, argc):
    return (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id == name and len(node.args) == argc and not node.keywords)


class Compiler:
    """Переводит строго проверенные AST-конструкции в фиксированные WAT-шаблоны."""

    def __init__(self):
        self.locals = {}
        self.labels = 0

    def compile(self, source: str) -> str:
        if not isinstance(source, str):
            raise Unsupported('source must be text')
        try:
            if len(source.encode('utf-8', 'strict')) > SOURCE_MAX or '\x00' in source:
                raise Unsupported('source budget exceeded')
            tree = ast.parse(source, mode='exec')
        except (SyntaxError, ValueError, UnicodeError, RecursionError, MemoryError) as exc:
            raise Unsupported('invalid or oversized syntax') from exc
        if sum(1 for _ in ast.walk(tree)) > AST_MAX:
            raise Unsupported('AST budget exceeded')
        self.locals = {}
        self.labels = 0
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                name = node.id
                if not NAME.fullmatch(name) or name in ('print', 'int', 'input'):
                    raise Unsupported('invalid variable name')
                if name not in self.locals:
                    self.locals[name] = len(self.locals)
                    if len(self.locals) > VAR_MAX:
                        raise Unsupported('too many variables')
        body = self._body(tree.body, 0)
        locals_wat = '\n'.join(f'(local $v{i} i64) (local $i{i} i32)' for i in self.locals.values())
        wat = ('(module\n(import "am" "read_i64" (func $read (result i64)))\n'
               '(import "am" "print_i64" (func $print (param i64)))\n' + _WAT_HELPERS +
               '\n(func (export "run")\n' + locals_wat + '\n' + body + '\n))')
        if len(wat) > 65_536:
            raise Unsupported('generated module budget exceeded')
        return wat

    @staticmethod
    def _depth(depth):
        if depth > DEPTH_MAX:
            raise Unsupported('nested syntax budget exceeded')

    def _body(self, statements, depth):
        self._depth(depth)
        return '\n'.join(self._statement(node, depth + 1) for node in statements)

    def _statement(self, node, depth):
        self._depth(depth)
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            idx = self.locals[node.targets[0].id]
            return f'(local.set $v{idx} {self._expr(node.value, depth + 1)}) (local.set $i{idx} (i32.const 1))'
        if isinstance(node, ast.Expr) and _is_call(node.value, 'print', 1):
            return f'(call $print {self._expr(node.value.args[0], depth + 1)})'
        if isinstance(node, ast.If):
            test = self._truth(node.test, depth + 1)
            return f'(if {test} (then {self._body(node.body, depth + 1)}) (else {self._body(node.orelse, depth + 1)}))'
        if isinstance(node, ast.While) and not node.orelse:
            idx = self.labels
            self.labels += 1
            test = self._truth(node.test, depth + 1)
            body = self._body(node.body, depth + 1)
            return (f'(block $done{idx} (loop $loop{idx} (br_if $done{idx} (i32.eqz {test})) '
                    f'{body} (br $loop{idx})))')
        if isinstance(node, ast.Pass):
            return 'nop'
        raise Unsupported(f'unsupported statement: {type(node).__name__}')

    def _truth(self, node, depth):
        return f'(i64.ne {self._expr(node, depth + 1)} (i64.const 0))'

    def _expr(self, node, depth):
        self._depth(depth)
        if isinstance(node, ast.Constant):
            return _constant(node.value)
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            if node.id not in self.locals:
                raise Unsupported('unknown variable')
            idx = self.locals[node.id]
            return f'(if (result i64) (local.get $i{idx}) (then (local.get $v{idx})) (else unreachable))'
        if _is_call(node, 'int', 1) and _is_call(node.args[0], 'input', 0):
            return '(call $read)'
        if isinstance(node, ast.UnaryOp):
            if isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant) and type(node.operand.value) is int:
                return _constant(-node.operand.value)
            val = self._expr(node.operand, depth + 1)
            if isinstance(node.op, ast.USub):
                return f'(call $sub (i64.const 0) {val})'
            if isinstance(node.op, ast.UAdd):
                return val
            if isinstance(node.op, ast.Not):
                return f'(i64.extend_i32_u (i64.eqz {val}))'
            raise Unsupported('unsupported unary operation')
        if isinstance(node, ast.BinOp):
            names = {ast.Add: 'add', ast.Sub: 'sub', ast.Mult: 'mul', ast.FloorDiv: 'floordiv', ast.Mod: 'mod'}
            name = names.get(type(node.op))
            if name is None:
                raise Unsupported('unsupported binary operation')
            return f'(call ${name} {self._expr(node.left, depth + 1)} {self._expr(node.right, depth + 1)})'
        if isinstance(node, ast.Compare) and len(node.ops) == len(node.comparators) == 1:
            names = {ast.Eq: 'eq', ast.NotEq: 'ne', ast.Lt: 'lt_s', ast.LtE: 'le_s', ast.Gt: 'gt_s', ast.GtE: 'ge_s'}
            name = names.get(type(node.ops[0]))
            if name is None:
                raise Unsupported('unsupported comparison')
            left = self._expr(node.left, depth + 1)
            right = self._expr(node.comparators[0], depth + 1)
            return f'(i64.extend_i32_u (i64.{name} {left} {right}))'
        raise Unsupported(f'unsupported expression: {type(node).__name__}')


@dataclass(frozen=True)
class PilotResult:
    status: str
    output: str = ''
    consumed_fuel: int = 0
    manual_review: bool = True
    engine: str = 'wasm-python-integer-subset'


def _parse_input(stdin):
    if not isinstance(stdin, str):
        raise Unsupported('input must be text')
    try:
        if len(stdin.encode('utf-8', 'strict')) > INPUT_MAX:
            raise Unsupported('input budget exceeded')
    except UnicodeError as exc:
        raise Unsupported('invalid input encoding') from exc
    values = []
    for line in stdin.splitlines():
        line = line.strip()
        if not INT_LINE.fullmatch(line):
            raise Unsupported('only one signed integer per input line')
        value = int(line)
        if not I64_MIN <= value <= I64_MAX:
            raise Unsupported('input outside signed i64')
        values.append(value)
    return iter(values)


def _runtime():
    # Windows x64 пилот использует единственный зафиксированный локальный wheel.
    # Проверка native DLL не заменяет проверку whole wheel при установке.
    root = Path(__file__).resolve().parents[2] / 'security_evidence' / 'wasmtime_runtime'
    dll = root / 'wasmtime' / 'win32-x86_64' / '_wasmtime.dll'
    if sys.platform != 'win32' or not dll.is_file():
        raise RuntimeError('pinned runtime unavailable')
    with dll.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != DLL_SHA256:
            raise RuntimeError('runtime integrity mismatch')
    if 'wasmtime' in sys.modules:
        existing = Path(sys.modules['wasmtime'].__file__).resolve()
        if not existing.is_relative_to(root.resolve()):
            raise RuntimeError('unexpected runtime loaded')
    sys.path.insert(0, str(root))
    try:
        module = importlib.import_module('wasmtime')
        dist = next(iter(importlib.metadata.distributions(path=[str(root)])), None)
        if dist is None or dist.metadata['Name'] != 'wasmtime' or dist.version != WASMTIME_VERSION:
            raise RuntimeError('runtime version mismatch')
        if not Path(module.__file__).resolve().is_relative_to(root.resolve()):
            raise RuntimeError('runtime origin mismatch')
        return module
    finally:
        sys.path.remove(str(root))


def run_pilot(source: str, stdin: str = '') -> PilotResult:
    """Ограниченный локальный предпросмотр. Результат никогда не является оценкой."""
    try:
        wat = Compiler().compile(source)
        inputs = _parse_input(stdin)
    except Unsupported:
        return PilotResult('unsupported')
    try:
        wasm = _runtime()
        config = wasm.Config()
        config.consume_fuel = True
        config.epoch_interruption = True
        config.wasm_threads = False
        engine = wasm.Engine(config)
        module = wasm.Module(engine, wat)
        if {(item.module, item.name) for item in module.imports} != {('am', 'read_i64'), ('am', 'print_i64')}:
            return PilotResult('infrastructure_error')
        if [item.name for item in module.exports] != ['run']:
            return PilotResult('infrastructure_error')
        store = wasm.Store(engine)
        store.set_limits(memory_size=0, table_elements=0, instances=1, tables=0, memories=0)
        store.set_fuel(FUEL)
        store.set_epoch_deadline(1)
        output = []
        output_bytes = 0
        stop_reason = None

        def read_i64():
            nonlocal stop_reason
            try:
                return next(inputs)
            except StopIteration:
                stop_reason = 'input_exhausted'
                raise wasm.Trap('input exhausted')

        def print_i64(value):
            nonlocal output_bytes, stop_reason
            item = str(value) + '\n'
            size = len(item.encode('ascii'))
            if output_bytes + size > OUTPUT_MAX:
                stop_reason = 'output_limit'
                raise wasm.Trap('output budget exceeded')
            output_bytes += size
            output.append(item)

        linker = wasm.Linker(engine)
        linker.define(store, 'am', 'read_i64', wasm.Func(store, wasm.FuncType([], [wasm.ValType.i64()]), read_i64))
        linker.define(store, 'am', 'print_i64', wasm.Func(store, wasm.FuncType([wasm.ValType.i64()], []), print_i64))
        # Нет set_wasi(), define_wasi(), preopen, host network, env, FS, arbitrary imports.
        instance = linker.instantiate(store, module)
        timer = threading.Timer(WALL_SECONDS, engine.increment_epoch)
        timer.daemon = True
        timer.start()
        try:
            instance.exports(store)['run'](store)
            status = 'success'
        except wasm.Trap as exc:
            # Не передаём stacktrace/пути/внутренние ошибки вызывающей стороне.
            if stop_reason:
                status = stop_reason
            elif store.get_fuel() == 0 or 'fuel' in str(exc).lower():
                status = 'fuel_limit'
            elif 'interrupt' in str(exc).lower():
                status = 'time_limit'
            else:
                status = 'runtime_error'
        finally:
            timer.cancel()
            timer.join()
        return PilotResult(status, ''.join(output), FUEL - store.get_fuel())
    except Exception:
        return PilotResult('infrastructure_error')


def main():
    """CLI только для локального пилота: один ограниченный JSON stdin, результат stdout."""
    from dataclasses import asdict
    from .protocol import load_json, ProtocolError
    try:
        value = load_json(sys.stdin.buffer.read(32_769), limit=32_768)
        if not isinstance(value, dict) or set(value) != {'source', 'stdin'}:
            raise ProtocolError('unexpected pilot fields')
        result = run_pilot(value['source'], value['stdin'])
    except ProtocolError:
        result = PilotResult('unsupported')
    sys.stdout.write(json.dumps(asdict(result), ensure_ascii=True) + '\n')
    return 0 if result.status == 'success' else 1


if __name__ == '__main__':
    raise SystemExit(main())
