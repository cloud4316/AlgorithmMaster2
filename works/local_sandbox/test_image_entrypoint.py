"""Synthetic image entrypoint tests. No host child program is started."""
import unittest
from unittest.mock import patch
from . import image_entrypoint as e
from .protocol import Job


def job(language='python', files=None):
    return Job.from_mapping({'language':language,'code':'synthetic only','stdin':'5\n',
                             'files': files or {},'prelude':''})


class EntryPointTests(unittest.TestCase):
    def test_windows_host_refused_before_file_or_process(self):
        with patch.object(e.sys,'platform','win32'), patch.object(e,'_write_file',side_effect=AssertionError), patch.object(e,'_run_process',side_effect=AssertionError):
            with self.assertRaises(RuntimeError):
                e.execute(job())

    def test_fixed_language_commands_no_shell(self):
        for lang,expect in [('python','/usr/bin/python3'),('javascript','/usr/bin/node'),
                            ('cpp','/usr/bin/g++'),('c','/usr/bin/gcc'),('java','/usr/bin/javac')]:
            with self.subTest(lang=lang), patch.object(e,'_write_file') as write, patch.object(e,'_run_process',return_value=('success','5\n','')) as run, patch.object(e,'_execution_guard'):
                result=e.execute(job(lang))
                self.assertEqual(result['status'],'success')
                self.assertEqual(run.call_args_list[0].args[0][0],expect)
                self.assertNotIn('synthetic only',str(run.call_args_list))
                self.assertEqual(run.call_args_list[-1].args[1],b'5\n')
                self.assertEqual(write.call_count,1)

    def test_compile_error_refuses_launch(self):
        with patch.object(e,'_execution_guard'), patch.object(e,'_write_file'), patch.object(e,'_run_process',return_value=('student_execution_error','','compile error')) as run:
            out=e.execute(job('cpp'))
            self.assertEqual(out['status'],'student_execution_error')
            self.assertEqual(run.call_count,1)

    def test_only_declared_file_names_read_and_no_output_on_failure(self):
        with patch.object(e,'_execution_guard'), patch.object(e,'_write_file') as write, patch.object(e,'_run_process',return_value=('success','ok','')), patch.object(e,'_read_file',return_value='output') as read:
            result=e.execute(job(files={'in.txt':'input','out.txt':None}))
            self.assertEqual(result['files'],{'in.txt':'output','out.txt':'output'})
            self.assertEqual({x.args[0] for x in read.call_args_list},{'in.txt','out.txt'})
            self.assertEqual({x.args[0] for x in write.call_args_list},{'in.txt','submission.py'})
        with patch.object(e,'_execution_guard'), patch.object(e,'_write_file'), patch.object(e,'_run_process',return_value=('timeout','','')), patch.object(e,'_read_file',side_effect=AssertionError):
            result=e.execute(job(files={'out.txt':None}))
            self.assertEqual(result['files'],{})


if __name__ == '__main__':
    unittest.main()
