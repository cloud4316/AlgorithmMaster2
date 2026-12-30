"""Локальная проверка Docker на стенде без студенческих решений."""
import os
import json
from ml_service import isolated_runner as runner

def main():
    os.environ['ALGORITHM_RUNNER'] = 'docker'
    cases = [
        ('Python', runner.run_python_code, 'print(42)'),
        ('JavaScript', runner.run_javascript_code, 'console.log(42)'),
        ('Java', runner.run_java_code, 'public class Main {public static void main(String[] args){System.out.println(42);}}'),
        ('C++', runner.run_cpp_code, '#include <iostream>\nint main(){std::cout << 42;}'),
    ]
    for name, run, source in cases:
        answer = run(source)
        if answer['status'] != 'success' or answer['output'].strip() != '42':
            raise SystemExit(f'{name}: {answer}')
        print(name, 'OK')
    limits = runner._isolated('python', """import os,json
from pathlib import Path
cg=Path('/sys/fs/cgroup')
print(json.dumps([os.getuid(),os.listdir('/sys/class/net'),int((cg/'memory.max').read_text()),int((cg/'pids.max').read_text())]))""")
    if limits['status'] != 'success':
        raise SystemExit('Для проверки лимитов необходим cgroup v2. '+str(limits))
    uid, interfaces, memory, processes = json.loads(limits['output'])
    if uid == 0 or set(interfaces) != {'lo'} or memory > 512*1024**2 or processes > 64:
        raise SystemExit('Параметры контейнера не соответствуют ожидаемым.')
    print('Сеть, пользователь, память и число процессов проверены.')
    timeout = runner._isolated('python', 'import time; time.sleep(7)')
    if timeout.get('status') != 'error' or timeout.get('output') != 'Время истекло.':
        raise SystemExit('Не подтверждено ограничение времени.')
    print('Ограничение времени проверено.')

if __name__ == '__main__':
    main()
