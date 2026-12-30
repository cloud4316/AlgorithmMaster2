"""Обработчик только для изолированного контейнера с временной ФС."""
import json,sys,subprocess,re,tempfile,os
from pathlib import Path

def execute(request):
    if os.getuid()==0 or not Path('/.dockerenv').exists():
        raise ValueError('Требуется контейнер без прав root.')
    os.chdir(tempfile.mkdtemp(dir='/tmp'))
    lang=request['lang']
    code=request['code']
    files=request['files']
    if len(files)>12:
        raise ValueError('Слишком много входных файлов.')
    for name,value in files.items():
        if not re.fullmatch(r'[\w-]{1,60}\.[A-Za-z0-9]{1,8}',name):
            raise ValueError('Недопустимое имя файла.')
        if value is not None:
            Path(name).write_text(value,encoding='utf8')
    args=[]
    if lang=='python':
        code=request['prelude']+'\n'+code if request.get('prelude') else code
        filename='main.py'
        command=['python3','-I','-B',filename]
    elif lang=='js':
        filename='main.js'
        command=['node','--max-old-space-size=96',filename]
    elif lang=='cpp':
        filename='main.cpp'
        args=['g++','-std=c++17',filename,'-o','program']
        command=['./program']
    elif lang=='java':
        match=re.search(r'\bpublic\s+class\s+([A-Za-z_]\w*)',code)
        cls=match[1] if match else 'Main'
        filename=cls+'.java'
        args=['javac','-J-Xmx128m',filename]
        command=['java','-Xmx128m','-XX:ActiveProcessorCount=1',cls]
    else:
        raise ValueError('Язык не поддерживается.')
    Path(filename).write_text(code,encoding='utf8')
    for cmd,stdin,seconds in [(args,'',10),(command,request['stdin'],5)]:
        if not cmd:
            continue
        with tempfile.TemporaryFile() as output:
            result=subprocess.run(cmd,input=stdin.encode(),stdout=output,stderr=subprocess.STDOUT,timeout=seconds)
            output.seek(0)
            text=output.read(10000).decode('utf8','replace')
        if result.returncode:
            return dict(status='error',output=text,error=text)
    saved={}
    for name in files:
        p=Path(name)
        if not p.is_symlink() and p.is_file():
            with p.open('rb') as f:
                saved[name]=f.read(10000).decode('utf8','replace')
    return dict(status='success',output=text,files=saved)

if __name__=='__main__':
    try:
        answer=execute(json.load(sys.stdin))
    except subprocess.TimeoutExpired:
        answer=dict(status='error',output='Время истекло.')
    except (KeyError,ValueError,OSError,TypeError):
        answer=dict(status='error',output='Не удалось обработать решение.')
    print(json.dumps(answer))
