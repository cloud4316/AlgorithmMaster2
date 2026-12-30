import sys
import os
import shutil
import subprocess
import tempfile
import time
import requests as _requests
from works.utils import is_valid_text, fix_corrupted_text

MAX_OUTPUT_SIZE = 10_000


# Белый список: всё, чего тут нет (pathlib, sqlite3, nt, urllib, asyncio...), запрещено
ALLOWED_IMPORTS = {"math", "cmath", "random", "string", "time", "datetime", "calendar",
                   "collections", "itertools", "functools", "operator", "statistics",
                   "decimal", "fractions", "numbers", "re", "copy", "heapq", "bisect",
                   "array", "typing", "dataclasses", "enum", "textwrap", "unicodedata",
                   "json", "abc", "pprint"}

FORBIDDEN_NAMES = {'exec', 'eval', '__import__', 'compile', 'open', 'breakpoint',
                   'globals', 'locals', 'vars', 'dir', 'getattr', 'setattr',
                   'delattr', 'hasattr', 'help', '__builtins__', '__loader__', '__spec__'}

# Подстроки, дающие доступ к фреймам/внутренностям интерпретатора (в т.ч. через str.format)
FORBIDDEN_STRINGS = {'__builtins__', '__class__', '__subclasses__', '__globals__',
                     '__code__', '__closure__', 'func_globals', '__dict__',
                     'mro()', '__mro__', '__base__', '__bases__', '__traceback__',
                     '__getattribute__', '__reduce', 'gi_frame', 'gi_code', 'cr_frame',
                     'ag_frame', 'tb_frame', 'f_builtins', 'f_globals', 'f_locals', 'f_back'}

# Dunder-атрибуты, нужные в обычных классах; остальные __xxx__ через точку запрещены
ALLOWED_DUNDER_ATTRS = {'__init__', '__str__', '__repr__', '__name__', '__doc__', '__len__',
                        '__eq__', '__ne__', '__lt__', '__le__', '__gt__', '__ge__', '__hash__',
                        '__add__', '__sub__', '__mul__', '__iter__', '__next__', '__contains__',
                        '__getitem__', '__setitem__', '__call__', '__post_init__'}

def check_code_safety(code, allowed_files=()):
    """Возвращает (is_safe, reason).

    allowed_files — имена файлов, которые разрешено открыть через open('имя', ...)
    строковым литералом (файлы лежат в отдельной временной папке запуска).
    """
    import ast as _ast
    # Блокируем паттерны, обходящие AST-проверку через строки
    for forbidden in FORBIDDEN_STRINGS:
        if forbidden in code:
            return False, f"Запрещённая конструкция: {forbidden}"
    try:
        tree = _ast.parse(code)
    except SyntaxError:
        return True, ""  # синтакс-ошибки поймает выполнение

    # open('grades.txt') с литералом из allowed_files — единственное разрешённое использование open
    allowed_open = set()
    for node in _ast.walk(tree):
        if isinstance(node, _ast.Call) and isinstance(node.func, _ast.Name) and node.func.id == 'open':
            arg = node.args[0] if node.args else None
            if isinstance(arg, _ast.Constant) and arg.value in allowed_files:
                allowed_open.add(id(node))
                allowed_open.add(id(node.func))
            elif allowed_files:
                return False, ("open() можно вызывать только с именем файла в кавычках: "
                               + ", ".join(f"open('{n}')" for n in allowed_files))

    for node in _ast.walk(tree):
        if id(node) in allowed_open:
            continue
        if isinstance(node, (_ast.Import, _ast.ImportFrom)):
            if isinstance(node, _ast.Import):
                names = [a.name.split(".")[0] for a in node.names]
            else:
                names = [node.module.split(".")[0] if node.module and not node.level else ""]
            for name in names:
                if name not in ALLOWED_IMPORTS:
                    return False, f"Запрещённый модуль: {name or 'относительный импорт'}"
        if isinstance(node, _ast.Attribute) and node.attr.startswith('__') \
                and node.attr not in ALLOWED_DUNDER_ATTRS:
            return False, f"Запрещённый атрибут: {node.attr}"
        # Запрещённые имена в вызовах функций
        if isinstance(node, _ast.Call):
            func = node.func
            fname = ''
            if isinstance(func, _ast.Name):
                fname = func.id
            elif isinstance(func, _ast.Attribute):
                fname = func.attr
            if fname in FORBIDDEN_NAMES:
                return False, f"Запрещённая функция: {fname}"
        # Запрещённые имена в обращениях к переменным
        if isinstance(node, _ast.Name) and node.id in FORBIDDEN_NAMES:
            return False, f"Запрещённое имя: {node.id}"
        # Запрещённые имена атрибутов (getattr обход)
        if isinstance(node, _ast.Attribute) and node.attr in FORBIDDEN_NAMES:
            return False, f"Запрещённый атрибут: {node.attr}"
        # Блокируем строки с именами опасных функций (передача через getattr/строку)
        if isinstance(node, _ast.Constant) and isinstance(node.value, str):
            if node.value in FORBIDDEN_NAMES:
                return False, f"Запрещённая строка-имя: {node.value}"
    return True, ""

# Выполнение только в локальном одноразовом контейнере. Если движок
# недоступен, приложение не запускает решение средствами хоста.
import json
import re
import uuid

def _error(text):
    return {'status':'error','output':text,'error':text}

def _isolated(lang,code,input_data=None,files=None,prelude=''):
    if os.getenv('ALGORITHM_RUNNER')!='docker':
        return _error('Исполнение отключено. Для проверки требуется отдельный локальный контейнер.')
    if not shutil.which('docker'):
        return _error('Docker не найден.')
    if os.environ.get('DOCKER_HOST') or os.environ.get('DOCKER_CONTEXT'):
        return _error('Для выполнения разрешён только стандартный локальный Docker.')
    payload=json.dumps(dict(lang=lang,code=code,stdin=input_data or '',files=files or {},prelude=prelude),ensure_ascii=False).encode()
    if len(payload)>262144:
        return _error('Превышено ограничение 256 КБ.')
    name='algorithm-'+uuid.uuid4().hex
    cli=['docker','--context','default']
    cmd=cli+['run','--rm','--pull=never','-i','--name',name,'--network=none',
        '--user=65534:65534','--read-only','--cap-drop=ALL','--security-opt=no-new-privileges',
        '--pids-limit=64','--memory=512m','--memory-swap=512m','--cpus=1',
        '--ulimit','fsize=1048576:1048576','--tmpfs','/tmp:rw,nosuid,nodev,exec,size=64m,mode=1777',
        'algorithm-runner:local']
    try:
        proc=subprocess.run(cmd,input=payload,capture_output=True,timeout=22)
        if proc.returncode:
            return _error('Проверьте Docker и локальный образ algorithm-runner:local.')
        result=json.loads(proc.stdout)
        if result.get('status') in ('success','error'):
            return result
    except subprocess.TimeoutExpired:
        try:
            subprocess.run(cli+['rm','-f',name],capture_output=True,timeout=5)
        except (OSError,subprocess.TimeoutExpired):
            pass
        return _error('Превышено время выполнения контейнера.')
    except (OSError,ValueError):
        pass
    return _error('Нет ответа от изолированного обработчика.')

def run_python_code(code,input_data=None,files=None,prelude=''):
    safe,reason=check_code_safety(code,allowed_files=tuple(files or {}))
    if not safe:
        return _error(str(reason))
    return _isolated('python',code,input_data,files,prelude)

def run_java_code(code,input_data=None):
    return _isolated('java',code,input_data)

def run_cpp_code(code,input_data=None):
    if re.search(r'\bsystem\s*\(',code):
        return _error('Системные вызовы запрещены.')
    return _isolated('cpp',code,input_data)

def run_javascript_code(code,input_data=None):
    return _isolated('js',code,input_data)
