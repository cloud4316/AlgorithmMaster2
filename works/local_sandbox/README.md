# Локальная безопасная проверка: два независимых направления

Дата проверки: 27.12.2026. Только новая рабочая копия ВКР. Ни одна оценка студентов не изменяется. Штатный `works.code_runner.execution_available()` по-прежнему возвращает False: на текущем сервере **полная песочница не аттестована**, внешнего fallback нет, решения требуют ручной проверки. Ни один из описанных предпросмотров не является основанием для оценки.

## 1. Реально запущенный Windows-пилот (ограниченный Python → WebAssembly)

Это не универсальный Python. Компилятор разбирает AST (не выполняет Python-код), допускает только простой целочисленный учебный поднабор и генерирует фиксированные WAT-шаблоны. Никакой строки исходника не выполняется через `eval`, `exec`, shell, Python interpreter или произвольно загруженный WASM. Имена переменных заменяются внутренними числовыми индексами. Поддержано:

- целочисленные литералы signed i64, присваивания `x=...` и чтение инициализированных переменных;
- `+`, `-`, `*`, `//`, `%`; signed overflow/division by zero → отказ, а не арифметика с переполнением;
- одно сравнение `==`, `!=`, `<`, `<=`, `>`, `>=`, `not`, `if`/`else`, `while` без else, `pass`;
- `int(input())` читает одну строку с целым signed i64, `print(x)` выводит одно число с newline; сравнения отображаются как 0/1;
- остальные конструкции (`import`, атрибуты, строки, файлы, произвольные вызовы, функции, коллекции, `exec`, `eval`, float, `**`, выход к ОС) отклоняются до вызова runtime. При неподдерживаемом коде — ручная проверка, не «неверный ответ».

Заданный WASM-модуль импортирует только `am.read_i64` и `am.print_i64`. **WASI вообще не подключается**: нет сетевых, файловых, процессных capabilities, preopen, host environment или доступа к рабочей БД. Настройки: max 8 KiB UTF-8 исходника, 256 AST-узлов, глубина 32, 24 переменные; max 4 KiB input; 100 000 fuel, epoch interruption 1 сек (для исполнения guest, компиляция ограничена размером AST); memory/tables 0, stdout 10 000 bytes. Проверяются точные import/export модуля. Вывод/ошибка — локально, `manual_review=true` всегда. Это ограниченный демонстрационный стенд с проверенными случаями, не сертификат безопасности нативного Wasmtime и не утверждение о полной семантике Python.

### Поставка Windows x64

Используется официальный пакет The Wasmtime Project Developers на PyPI (51.0.0, Windows x64). SHA-256 опубликованного wheel `e33711a78d289f98cb2302d494eed1f3498585dbdb8c6d86dbfe0c99b6b4bd4c`; при установке проверен pip `--require-hashes`, затем проверен SHA-256 установленной DLL `_wasmtime.dll` `f16bb1d2d866d927d62f39fc316a74eb1fbc16be6e203436872e99b30c57ab56` (21 301 248 bytes). Пакет находится только локально внутри `security_evidence/wasmtime_runtime`, не публикуется. Версия и хеш DLL проверяются при каждом запуске. Для чистой установки в новой копии (Windows x64, Python 3.12, только в пустой target; не выполнять на машине с рабочей БД):

```powershell
py -3.12 -B -m pip --disable-pip-version-check install --index-url https://pypi.org/simple --no-cache-dir --no-deps --only-binary=:all: --require-hashes --target security_evidence/wasmtime_runtime -r works/local_sandbox/requirements-wasm-windows.txt
```

Сеть используется лишь для заранее утверждённого получения пакета с проверкой SHA, не при выполнении заданий. Не заменять версию/пакет без повторного аудита. После установки:

```powershell
py -3.12 -B -m unittest works.local_sandbox.test_wasm_pilot -v
'{"source":"n=int(input())\ns=0\nwhile n>0:\n s=s+n\n n=n-1\nprint(s)","stdin":"5"}' | py -3.12 -B -m works.local_sandbox.wasm_pilot
```

Ожидается `status: success`, `output: 15\n`, `manual_review: true`. Без установленного runtime по-прежнему доступны валидатор и тесты отказа `py -3.12 -B -m unittest works.local_sandbox.test_wasm_pilot.CompilerTests -v`; реальный runtime check не считается пройденным, если пакет отсутствует. `run_pilot` — локальный CLI/API для предварительной демонстрации, не подключён к оценкам или HTTP.

## 2. Контейнерный адаптер (проектный, mock; реальное исполнение не подтверждено)

`container_worker.py`, `protocol.py`, `image_entrypoint.py`, `Dockerfile` формируют отдельный opt-in worker для заранее проверенной выделенной Linux VM. На исходной Windows машине `docker` и `podman` в PATH отсутствуют. WSL не запускался и не настраивался. Установка Docker/образов или изменение ОС в рамках текущей работы не выполнялись.

Обязательный допуск — отдельная Linux VM со **свежим образом, без shared folders/секретов приложения/студенческой БД**, отдельная непривилегированная учётная запись, approved rootless Docker daemon (локальный unix socket владельца), builtin seccomp, cgroup v2 + systemd с фактическим делегированием CPU/RAM/PID. Docker rootless имеет ограничения (в том числе AppArmor не поддерживается согласно официальной документации), поэтому нельзя считать наличие контейнера эквивалентом VM/security boundary. Верификация VM и образа — отдельный gate. Протокол доверяет только локальной root-owned approval записи; запись подтверждает административное решение, не является автоматической аттестацией VM.

Образ должен быть заранее подготовлен ответственным за безопасность в изолированной VM, offline и без динамической загрузки, из проверенной immutable base с `/usr/bin/python3`, `/usr/bin/gcc`, `/usr/bin/g++`, `/usr/bin/java`, `/usr/bin/javac`, `/usr/bin/node`. `Dockerfile` — исходник для такой сборки, base не включён, самостоятельно не pull. Проверить образ, SBOM, отсутствие любых чувствительных данных, VOLUME, открытых портов/healthcheck/недоверенных триггеров/настроек. Образ также обязан иметь точно заданные статические переменные окружения (PATH, LANG, HOME, TMPDIR, PYTHONIOENCODING из Dockerfile), без любых дополнительных/унаследованных переменных; inspect проверяет как образ, так и созданный контейнер. Подключать только exact immutable image ID `sha256:<64 lowercase hex>` с нужной меткой protocol=1 и fixed `/opt/am-runner/entrypoint.py`.

`container_worker` проверяет `Config.load()` **до чтения пользовательского кода**. Необходимы отдельная Linux VM и root-owned файл с точными полями `version` (1), `approved` (true), `dedicated_vm_verified` (true), `docker_binary` (доверенный `/usr/bin/docker` или `/usr/local/bin/docker`) и `approved_image_id` (не tag). Файл должен быть обычным, без symlink, uid 0, не writable группой/остальными. Не принимать `approved=true` без реального аудита. Директория `/run/user/<uid>` доступна только владельцу, `docker.sock` локальный приватный rootless сокет пользователя, отдельный пустой приватный `am-runner-empty-config` используется для Docker CLI. Удалённые contexts и env пользователя не наследуются. Не запускать на Windows, рабочем сервере или с privileged daemon, не ослаблять требования при несовместимых inspect fields.

Worker не принимает команды, пути/volume, параметры container/URL из пользовательского запроса. Только JSON `language, code, stdin, files, prelude`. Языки Python/C/C++/Java/JS, фиксированные команды и имена source files; входные имена файлов ASCII, без `/`, `\\`, `..`, symlink; ограничения числа и байтов входа/выхода. Перед start проверяется daemon config, image inspect, actual container inspect: exact identity, read-only rootfs, no-network, no host mounts/ports/devices, non-root 65532, all capabilities dropped, no-new-privileges, private IPC/cgroup/PID, tmpfs, CPU 0.75, RAM/swap 512 MiB, PID 64, nofile 128, no logs/no healthcheck/no auto restart. Студенческий код передаётся по stdin только после inspect. Host CLI `shell=False`, bounded streams, deadline; внутренняя обработка `shell=False`, compiler/runtime timeouts; каталог `/work` tmpfs, `/tmp` noexec; output file read only regular files in requested list. Не допускается запуск image entrypoint на Windows/обычном хосте (location/uid/mount guard — предохранитель, а не граница безопасности).

Удаление контейнера только после проверки exact name/label/id собственного job; завершение не выдаёт успех, пока точный cleanup не подтверждён. Межпроцессный lock с durable in-flight marker на отдельной VM предотвращает повторный запуск после неизвестного завершения/зависания. При карантине ответственный администратор должен проверить daemon и все собственные jobs, отсутствие оставшихся процессов, и только потом сбросить marker. Автоматическое удаление иных контейнеров запрещено. Протокол не является защищённым от подделки результата со стороны guest в том же uid/namespace: перед автоматическими оценками нужен отдельный supervisor/разделение UID, полноценная проверка integrity и защиты.

### Проверка статуса

```powershell
py -3.12 -B -m unittest works.local_sandbox.test_container_worker works.local_sandbox.test_image_entrypoint -v
```

19 тестов mock/protocol/entrypoint проходят; контейнеров не запускали, реальное исполнение пяти языков и фактические границы VM **не проверены**. Допуск в учебную систему только после независимых real tests на утверждённом host: изоляция от сети/ФС/секретов, PID/memory/CPU/output/time, реальные compiler toolchains, файлы, ошибки, завершение всех потомков и оценивание без подмены grade. Не подключать `run_approved` к production без этих проверок. См. также локальный план `security_evidence/LOCAL_RUNNER_PLAN.md`.

## Официальные источники

- Wasmtime Developers, PyPI 51.0.0: https://pypi.org/project/wasmtime/51.0.0/ (поставка и опубликованный SHA-256 Windows x64 wheel).
- Wasmtime Store API: https://docs.wasmtime.dev/api/wasmtime/struct.Store.html (fuel, epoch interruption, store limits).
- Docker Engine rootless: https://docs.docker.com/engine/security/rootless/ ; ограничения: https://docs.docker.com/engine/security/rootless/troubleshoot/#known-limitations ; делегирование ресурсов: https://docs.docker.com/engine/security/rootless/tips/ .
- Docker Engine security: https://docs.docker.com/engine/security/ ; seccomp: https://docs.docker.com/engine/security/seccomp/ ; container run options: https://docs.docker.com/reference/cli/docker/container/run/ .

Никаких глобальных настроек или изменений реальных данных не выполнялось. Существующий безопасный отказ и 20 исходных тестов `works.test_secure_runner`/`works.test_secure_runner_integration` остаются прежними.
