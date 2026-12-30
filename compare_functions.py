"""Сравнить верхнеуровневые функции двух версий по AST. Авторство не определяется."""
import argparse
import ast
from pathlib import Path


def functions(path):
    module = ast.parse(path.read_text(encoding="utf-8-sig"))
    result = {}
    for node in module.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name in result:
                raise ValueError(f'Повторяющееся имя функции: {node.name}')
            result[node.name] = node
    return result


def count(node):
    exclude = (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.AsyncFunctionDef,
               ast.ClassDef, ast.Global, ast.Nonlocal, ast.Pass)
    return sum(1 for child in ast.walk(node)
               if isinstance(child, ast.stmt) and not isinstance(child, exclude)
               and not (isinstance(child, ast.Expr) and isinstance(child.value, ast.Constant)))


def compare(original, current):
    old = functions(original)
    new = functions(current)
    rows = []
    for name, node in old.items():
        other = new.get(name)
        if other is None or ast.dump(node) != ast.dump(other):
            continue
        rows.append((name, node.lineno, node.end_lineno, count(node)))
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('original', type=Path)
    parser.add_argument('current', type=Path)
    args = parser.parse_args()
    matches = compare(args.original, args.current)
    print('Функция | Начало | Конец | Операторов')
    for row in matches:
        print(*row, sep=' | ')
    print('Совпадающих функций:', len(matches))
    print('Операторов в них:', sum(row[-1] for row in matches))
