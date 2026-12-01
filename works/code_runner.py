import sys
import os
import shutil
import subprocess
import tempfile
import time
import requests as _requests
from .utils import is_valid_text, fix_corrupted_text

MAX_OUTPUT_SIZE = 10_000

# ── Wandbox API (облачный компилятор, fallback когда нет локальных тулов) ─────
# Бесплатно, без ключа. https://wandbox.org/
WANDBOX_URL = 'https://wandbox.org/api/compile.json'

WANDBOX_COMPILERS = {
    'cpp':  'gcc-head',
    'java': 'openjdk-jdk-21+35',
}

def run_via_wandbox(lang, code, input_data=None):
    """Запуск кода через бесплатный Wandbox API (без ключа)."""
    import re as _re
    compiler = WANDBOX_COMPILERS.get(lang)
    if not compiler:
        return {'status': 'error', 'output': f'Язык {lang} не поддерживается облачным компилятором.', 'via': 'wandbox'}

    send_code = code
    # Java: Wandbox называет файл prog.java, поэтому переименовываем public class
    if lang == 'java':
        m = _re.search(r'public\s+class\s+(\w+)', code)
        if m:
            cls = m.group(1)
            if cls != 'prog':
                # Заменяем только в объявлениях класса и конструкторах, но не в строках/комментариях
                send_code = _re.sub(
                    rf'(?<!["\'])(?:public\s+class|class|new)\s+{_re.escape(cls)}(?!["\'])',
                    lambda mo: mo.group(0).replace(cls, 'prog'),
                    code
                )

    payload = {'compiler': compiler, 'code': send_code}
    if input_data:
        payload['stdin'] = input_data

    try:
        resp = _requests.post(WANDBOX_URL, json=payload, timeout=20)
        resp.raise_for_status()
        data = resp.json()
        compiler_error = data.get('compiler_error', '')
        program_output = data.get('program_output', '')
        program_error  = data.get('program_error', '')
        status_code    = data.get('status', '0')

        if compiler_error:
            return {'status': 'error', 'output': compiler_error, 'via': 'wandbox'}
        output = program_output + program_error
        status = 'error' if str(status_code) != '0' else 'success'
        return {
            'status': status,
            'output': output.strip() or '(нет вывода)',
            'via': 'wandbox',
        }
    except _requests.exceptions.Timeout:
        return {'status': 'error', 'output': 'Превышено время ожидания облачного компилятора (20 с).', 'via': 'wandbox'}
    except _requests.exceptions.ConnectionError:
        return {'status': 'error', 'output': 'Нет соединения с облачным компилятором (wandbox.org). Проверьте интернет.', 'via': 'wandbox'}
    except Exception as e:
        return {'status': 'error', 'output': f'Ошибка облачного компилятора: {e}', 'via': 'wandbox'}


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

def _sandbox_env():
    """Минимальное окружение без секретов Django/сервера."""
    keep = ('SYSTEMROOT', 'SystemRoot', 'WINDIR', 'TEMP', 'TMP', 'PATH')
    env = {k: v for k, v in os.environ.items() if k in keep}
    env.update({'PYTHONIOENCODING': 'utf-8', 'PYTHONUTF8': '1'})
    return env


def run_python_code(code, input_data=None, files=None, prelude=''):
    """
    Run Python code and return the result.

    files   — {'grades.txt': 'содержимое', 'result.txt': None}: файлы во временной папке запуска;
              open() разрешён только для этих имён (None — файл не создаётся, но его можно записать).
              Итоговое содержимое файлов возвращается в result['files'].
    prelude — служебная первая строка (например, random.seed); номера строк в ошибках сдвигаются обратно.
    """
    if not is_valid_text(code):
        code = fix_corrupted_text(code)
    # \r\n в текстовом режиме на Windows станет \r\r\n — Python посчитает строки дважды
    code = code.replace('\r\n', '\n').replace('\r', '\n')
    files = files or {}
    # Проверяем именно тот текст, который будет запущен
    safe, reason = check_code_safety(code, allowed_files=tuple(files))
    if not safe:
        return {'status': 'error', 'output': f'Запрещено: {reason}', 'error': reason}

    run_dir = tempfile.mkdtemp(prefix='run_')
    for name, content in files.items():
        if content is not None:
            with open(os.path.join(run_dir, name), 'w', encoding='utf-8', newline='\n') as fh:
                fh.write(content)
    temp_file = os.path.join(run_dir, '_solution.py')
    with open(temp_file, 'w', encoding='utf-8', newline='\n') as f:
        f.write((prelude + '\n' if prelude else '') + code)

    def _finish(res):
        if prelude and res.get('status') == 'error':
            import re as _re
            for key in ('output', 'error'):
                if res.get(key):
                    # кадры служебной строки 1 убираем, остальные номера сдвигаем обратно
                    text = _re.sub(r'  File "[^"]*", line 1, in .*\n(?:    .*\n)*', '', res[key])
                    res[key] = _re.sub(r'line (\d+)', lambda m: f'line {max(1, int(m.group(1)) - 1)}', text)
        if files:
            res['files'] = {}
            for name in files:
                p = os.path.join(run_dir, name)
                if os.path.exists(p):
                    with open(p, encoding='utf-8', errors='replace') as fh:
                        res['files'][name] = fh.read(MAX_OUTPUT_SIZE)
        return res

    try:
        # -I: изолированный режим (без PYTHON* переменных, user site и каталога скрипта)
        # cwd — отдельная временная папка: относительные пути не ведут в проект
        process = subprocess.Popen(
            [sys.executable, '-I', '-X', 'utf8', temp_file],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding='utf-8',
            env=_sandbox_env(),
            cwd=run_dir,
        )

        stdout, stderr = process.communicate(input=input_data, timeout=5)
        stdout = stdout[:MAX_OUTPUT_SIZE]
        stderr = stderr[:MAX_OUTPUT_SIZE]

        if process.returncode != 0:
            return _finish({
                'status': 'error',
                'output': stderr,
                'error': stderr
            })

        return _finish({
            'status': 'success',
            'output': stdout
        })
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
        return {
            'status': 'error',
            'output': 'Execution timed out',
            'error': 'Execution timed out after 10 seconds'
        }
    except Exception as e:
        return {
            'status': 'error',
            'output': str(e),
            'error': str(e)
        }
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)

def run_java_code(code, input_data=None):
    """
    Run Java code and return the result
    """
    if not is_valid_text(code):
        code = fix_corrupted_text(code)
        
    # Extract class name from code (safe regex, prevents path traversal)
    import re as _re
    class_name = "Main"
    m = _re.search(r'public\s+class\s+(\w+)', code)
    if m:
        class_name = m.group(1)
    # Safety: class_name must be a valid identifier only
    if not _re.match(r'^\w+$', class_name):
        class_name = "Main"
    
    with tempfile.TemporaryDirectory() as temp_dir:
        java_file = os.path.join(temp_dir, f"{class_name}.java")
        
        with open(java_file, 'w', encoding='utf-8') as f:
            f.write(code)
        
        # Compile Java code — если нет javac, используем Wandbox
        if not shutil.which('javac'):
            return run_via_wandbox('java', code, input_data)
        compile_process = subprocess.run(
            ['javac', '-encoding', 'UTF-8', java_file],
            capture_output=True,
            text=True,
            encoding='utf-8',
        )

        if compile_process.returncode != 0:
            return {
                'status': 'error',
                'output': compile_process.stderr,
                'error': f"Compilation error: {compile_process.stderr}"
            }

        # Run Java code
        try:
            process = subprocess.Popen(
                ['java', '-Dfile.encoding=UTF-8', '-Dstdout.encoding=UTF-8', '-cp', temp_dir, class_name],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding='utf-8',
            )

            stdout, stderr = process.communicate(input=input_data, timeout=5)

            if process.returncode != 0:
                return {
                    'status': 'error',
                    'output': stderr,
                    'error': stderr
                }

            return {
                'status': 'success',
                'output': stdout
            }
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
            return {
                'status': 'error',
                'output': 'Execution timed out',
                'error': 'Execution timed out after 10 seconds'
            }
        except Exception as e:
            return {
                'status': 'error',
                'output': str(e),
                'error': str(e)
            }

def run_cpp_code(code, input_data=None):
    """
    Run C++ code and return the result
    """
    if not is_valid_text(code):
        code = fix_corrupted_text(code)
        
    # Если g++ не установлен — используем Wandbox
    if not shutil.which('g++') and not shutil.which('g++.exe'):
        return run_via_wandbox('cpp', code, input_data)

    with tempfile.TemporaryDirectory() as temp_dir:
        cpp_file = os.path.join(temp_dir, "main.cpp")
        exe_file = os.path.join(temp_dir, "main.exe")

        with open(cpp_file, 'w', encoding='utf-8') as f:
            f.write(code)

        # Compile C++ code
        compile_process = subprocess.run(
            ['g++', cpp_file, '-o', exe_file, '-finput-charset=UTF-8', '-fexec-charset=UTF-8'],
            capture_output=True,
            text=True,
            encoding='utf-8',
        )

        if compile_process.returncode != 0:
            return {
                'status': 'error',
                'output': compile_process.stderr,
                'error': f"Compilation error: {compile_process.stderr}"
            }

        # Run C++ code
        try:
            env_cpp = {**os.environ, 'PYTHONIOENCODING': 'utf-8'}
            process = subprocess.Popen(
                [exe_file],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding='utf-8',
                env=env_cpp,
            )

            stdout, stderr = process.communicate(input=input_data, timeout=5)

            if process.returncode != 0:
                return {
                    'status': 'error',
                    'output': stderr,
                    'error': stderr
                }

            return {
                'status': 'success',
                'output': stdout
            }
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
            return {
                'status': 'error',
                'output': 'Execution timed out',
                'error': 'Execution timed out after 10 seconds'
            }
        except Exception as e:
            return {
                'status': 'error',
                'output': str(e),
                'error': str(e)
            }

JS_FORBIDDEN = {'require', 'process', '__dirname', '__filename', 'fs', 'child_process', 'net', 'http', 'https', 'os', 'eval', 'Function',
                'module', 'import', 'globalThis', 'global', 'fetch', 'WebSocket', 'constructor', 'Worker'}

def run_javascript_code(code, input_data=None):
    """
    Run JavaScript code using Node.js and return the result
    """
    if not is_valid_text(code):
        code = fix_corrupted_text(code)
    # Basic safety: block dangerous Node.js APIs
    import re as _re
    for banned in JS_FORBIDDEN:
        # Check as whole word to avoid false positives
        if _re.search(rf'\b{_re.escape(banned)}\b', code):
            return {'status': 'error', 'output': f'Запрещено: использование {banned} не разрешено.', 'error': banned}

    # Проверяем наличие node; если нет — понятная ошибка вместо WinError 2
    import shutil as _shutil
    if not _shutil.which('node'):
        return {'status': 'error', 'output': 'Node.js не установлен на сервере. Обратись к преподавателю.', 'error': 'node not found'}

    with tempfile.NamedTemporaryFile(suffix='.js', delete=False, mode='w', encoding='utf-8') as f:
        f.write(code)
        temp_file = f.name

    try:
        # --permission: Node запрещает fs (кроме самого скрипта), child_process и worker
        process = subprocess.Popen(
            ['node', '--permission', f'--allow-fs-read={temp_file}', temp_file],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding='utf-8',
            env=_sandbox_env(),
            cwd=tempfile.gettempdir(),
        )

        stdout, stderr = process.communicate(input=input_data, timeout=5)
        stdout = stdout[:MAX_OUTPUT_SIZE]
        stderr = stderr[:MAX_OUTPUT_SIZE]

        if process.returncode != 0:
            return {
                'status': 'error',
                'output': stderr,
                'error': stderr
            }

        return {
            'status': 'success',
            'output': stdout
        }
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
        return {
            'status': 'error',
            'output': 'Execution timed out',
            'error': 'Execution timed out after 10 seconds'
        }
    except Exception as e:
        return {
            'status': 'error',
            'output': str(e),
            'error': str(e)
        }
    finally:
        if os.path.exists(temp_file):
            os.unlink(temp_file)