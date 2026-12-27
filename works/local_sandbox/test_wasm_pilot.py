"""Проверки реального ограниченного Wasmtime-пилота; только синтетические программы."""
import unittest
from unittest.mock import patch
from . import wasm_pilot as p


class CompilerTests(unittest.TestCase):
    def test_allowed_module_imports(self):
        wat = p.Compiler().compile('x=int(input())\nif x>0: print(x)\nelse: print(-x)')
        self.assertEqual(wat.count('(import '), 2)
        self.assertIn('(import "am" "read_i64"', wat)
        self.assertIn('(import "am" "print_i64"', wat)
        for forbidden in ('(memory', 'wasi_snapshot_preview1', '(table', 'sock_', 'path_open'):
            self.assertNotIn(forbidden, wat)

    def test_reject_host_capability_requests_before_runtime(self):
        payloads = [
            'import os', 'from pathlib import Path', 'open("secret.txt")',
            'print(__import__("os").system("echo marker"))', 'print((1).__class__)',
            'print(eval("1+1"))', 'print(exec("x=1"))', 'print(getattr(1,"x"))',
            'print("host")', 'print([1][0])', 'print(lambda: 1)',
            'print(1.1)', 'print(2**30)', 'print(1<<2)', 'print(2/1)',
            'def f():\n return 1', 'with open("x"): pass', 'while 1:\n break',
            'for x in range(2): print(x)', 'x=1\nwhile x:\n x=0\nelse: print(1)',
            'try: print(1)\nexcept: pass', 'print(1); input()',
            'print(1,2)', 'print(1,end="x")', 'a=b=1', 'print(unknown)',
            'print((1<2<3))', 'print(1 and 2)', 'f=print',
            '(module (func))', 'print(True)', 'print(1_000_000_000_000_000_000_000)',
            'print('+'1+'*300+'1)', 'x=1\n'*2000,
        ]
        with patch.object(p, '_runtime', side_effect=AssertionError('runtime must not run')):
            for source in payloads:
                with self.subTest(source=source[:60]):
                    result = p.run_pilot(source)
                    self.assertEqual(result.status, 'unsupported')
                    self.assertTrue(result.manual_review)

    def test_input_validation(self):
        with patch.object(p, '_runtime', side_effect=AssertionError('runtime must not run')):
            for value in ('host.txt', 'x=1', '1.2', '1 2', '9999999999999999999', '1\n'*2049, '\x00'):
                with self.subTest(value=value[:50]):
                    self.assertEqual(p.run_pilot('print(int(input()))', value).status, 'unsupported')

    def test_runtime_unavailable_fails_closed(self):
        with patch.object(p, '_runtime', side_effect=RuntimeError('missing pinned runtime')):
            result = p.run_pilot('print(1)')
            self.assertEqual(result.status, 'infrastructure_error')
            self.assertEqual(result.output, '')
            self.assertTrue(result.manual_review)


class RealRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # No skip: this suite explicitly claims a real native runtime.
        p._runtime()

    def expect(self, source, output, stdin=''):
        result = p.run_pilot(source, stdin)
        self.assertEqual(result.status, 'success', source)
        self.assertEqual(result.output, output)
        self.assertGreater(result.consumed_fuel, 0)
        self.assertTrue(result.manual_review)

    def test_arithmetic_assignment_and_branch(self):
        self.expect('a=7\nb=3\nif a>b:\n print(a*b+b)\nelse:\n print(0)', '24\n')

    def test_loop_and_input(self):
        self.expect('n=int(input())\ns=0\nwhile n>0:\n s=s+n\n n=n-1\nprint(s)', '15\n', '5')

    def test_signed_integer_bounds(self):
        self.expect('print(-9223372036854775808)\nprint(9223372036854775807)', '-9223372036854775808\n9223372036854775807\n')

    def test_floor_div_and_mod_match_python_small_constants(self):
        pairs = [(-7, 3), (7, -3), (-7, -3), (7, 3), (0, -3), (1, -3)]
        source = '\n'.join(f'print({a}//({b}))\nprint({a}%({b}))' for a,b in pairs)
        expected = ''.join(f'{a//b}\n{a%b}\n' for a,b in pairs)
        self.expect(source, expected)

    def test_undefined_variable_traps(self):
        self.assertEqual(p.run_pilot('if 0:\n x=1\nprint(x)').status, 'runtime_error')

    def test_integer_overflow_is_not_wrapped(self):
        cases = ['9223372036854775807+1', '-9223372036854775808-1',
                 '4611686018427387904*2', '-9223372036854775808*(-1)',
                 '(-9223372036854775808)//(-1)', '1//0', '1%0', '-(-9223372036854775808)']
        for expression in cases:
            with self.subTest(expression=expression):
                result = p.run_pilot(f'print({expression})')
                self.assertEqual(result.status, 'runtime_error')
                self.assertEqual(result.output, '')

    def test_repeat_and_integer_comparison(self):
        src = 'a=int(input())\nprint(a==2)\nprint(not a)\nprint(+a)'
        self.expect(src, '1\n0\n2\n', '2')
        self.expect(src, '1\n0\n2\n', '2')

    def test_input_exhaustion(self):
        self.assertEqual(p.run_pilot('print(int(input()))').status, 'input_exhausted')

    def test_fuel_limit(self):
        result = p.run_pilot('while 1: pass')
        self.assertEqual(result.status, 'fuel_limit')
        self.assertEqual(result.consumed_fuel, p.FUEL)

    def test_output_budget(self):
        result = p.run_pilot('while 1: print(1)')
        self.assertEqual(result.status, 'output_limit')
        self.assertLessEqual(len(result.output.encode('utf-8')), p.OUTPUT_MAX)
        self.assertTrue(result.manual_review)


if __name__ == '__main__':
    unittest.main()
