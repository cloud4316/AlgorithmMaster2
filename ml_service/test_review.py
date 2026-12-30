import sqlite3,tempfile,hashlib,io,os
from pathlib import Path
from unittest.mock import patch
from django.test import SimpleTestCase
from .snapshot import extract,features
from .train_model import read,ROOT
from . import isolated_runner as runner

class ReviewTests(SimpleTestCase):
    def test_only_earlier(self):
        from datetime import datetime,timedelta
        t=datetime(2026,1,1)
        rows=list(features([(1,5,t,'correct','easy',10),(2,5,t,'incorrect','easy',10),
            (1,5,t+timedelta(minutes=30),'incorrect','easy',10)]))
        self.assertIsNone(rows[1][7])
        self.assertEqual(rows[2][4:8],[2,1,30.,0.])

    def test_readonly(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'sample.sqlite3'
            db=sqlite3.connect(path)
            db.executescript("""
              create table works_solution(id integer,student_id integer,work_id integer,submitted_at text,status text);
              create table works_practicalwork(id integer,language text,difficulty text,max_score integer);
              insert into works_practicalwork values(5,'python','easy',10);
              insert into works_practicalwork values(6,'java','medium',20);
              insert into works_solution values(71,101,5,'2026-01-01','checking');
              insert into works_solution values(72,101,6,'2026-01-01','correct');
            """)
            db.executemany('insert into works_solution values(?,?,5,?,?)',
                [(i,101+i%6,f'2026-03-01 10:{i:02}:00','correct' if i%2 else 'incorrect') for i in range(60)])
            db.commit()
            db.close()
            before=path.read_bytes()
            data=read(io.StringIO(extract(path)))
            self.assertEqual(len(data),60)
            self.assertEqual(data.group_id.max(),6)
            self.assertEqual(before,path.read_bytes())

    def test_bad_values(self):
        frame=read(ROOT/'data.csv')
        for field,value in [('max_score',-1),('difficulty',4),('attempt_no',0),
                            ('minutes_since_prev_attempt',-5),('prev_attempt_correct',.3)]:
            copy=frame.copy()
            copy.loc[0,field]=value
            with self.assertRaises(ValueError):
                read(io.StringIO(copy.to_csv(index=False,sep=';')))

    def test_off(self):
        with patch.dict(os.environ,{'ALGORITHM_RUNNER':'off'}),patch('subprocess.run') as call:
            for fn in [runner.run_python_code,runner.run_cpp_code,runner.run_java_code,runner.run_javascript_code]:
                self.assertEqual(fn('1')['status'],'error')
            call.assert_not_called()

    def test_no_engine(self):
        with patch.dict(os.environ,{'ALGORITHM_RUNNER':'docker'}),patch('shutil.which',return_value=None):
            self.assertEqual(runner.run_cpp_code('int main(){}')['status'],'error')

    def test_container_flags(self):
        with patch.dict(os.environ,{'ALGORITHM_RUNNER':'docker'},clear=True),patch('shutil.which',return_value='docker'),patch('subprocess.run') as call:
            call.return_value.returncode=0
            call.return_value.stdout=b'{"status":"success","output":"ok"}'
            self.assertEqual(runner.run_python_code('print(1)')['status'],'success')
            cmd=call.call_args.args[0]
            for option in ['--network=none','--read-only','--cap-drop=ALL','--pull=never','--user=65534:65534']:
                self.assertIn(option,cmd)

    def test_platform_uses_isolation(self):
        from works import code_runner
        for name in ('run_cpp_code', 'run_java_code', 'run_javascript_code', 'run_python_code'):
            self.assertIs(getattr(code_runner, name), getattr(runner, name))

    def test_no_external_fallback(self):
        from works import code_runner
        with patch.dict(os.environ, {'ALGORITHM_RUNNER':'docker'}), patch('shutil.which',return_value=None), patch('requests.sessions.Session.request') as remote:
            for fn in (code_runner.run_cpp_code, code_runner.run_java_code):
                self.assertEqual(fn('')['status'], 'error')
            remote.assert_not_called()
