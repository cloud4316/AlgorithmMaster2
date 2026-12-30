"""Подсчёт операторов Python по AST, без дублирования кода из блокнота."""
import ast
from pathlib import Path
from collections import Counter

def measure(path):
    tree=ast.parse(path.read_text(encoding="utf-8-sig"))
    excluded=(ast.Import,ast.ImportFrom,ast.FunctionDef,ast.AsyncFunctionDef,
              ast.ClassDef,ast.Global,ast.Nonlocal,ast.Pass)
    return sum(isinstance(node,ast.stmt) and not isinstance(node,excluded)
               and not (isinstance(node,ast.Expr) and isinstance(node.value,ast.Constant))
               for node in ast.walk(tree))

if __name__=="__main__":
    root=Path(__file__).parent
    groups=Counter()
    for path in sorted(root.rglob('*.py')):
        name=path.relative_to(root).as_posix()
        if name.startswith('ml_service/') and 'local' not in path.relative_to(root).parts and not path.name.startswith('test'):
            key='ML'
        elif name=='works/ai_checker.py':
            key='AI checker'
        elif name.startswith('works/') and '/' not in name[6:] and path.name!='tests.py':
            key='Platform'
        elif name=='main.py':
            key='Launcher'
        else:
            continue
        n=measure(path)
        groups[key]+=n
        print(name,n)
    print(dict(groups),'Total',sum(groups.values()))
