# -*- coding: utf-8 -*-
"""Fix SVG files where content exceeds viewBox height."""
import re, os

DIAG_DIR = r'D:\ОАИП\media\diagrams'

fixes = {
    'diag_6_0.svg':  ('viewBox="0 0 540 240"', 'viewBox="0 0 540 260"'),
    'diag_48_0.svg': ('viewBox="0 0 540 240"', 'viewBox="0 0 540 260"'),
    'diag_39_0.svg': ('viewBox="0 0 580 360"', 'viewBox="0 0 580 395"'),
}

for fname, (old_vb, new_vb) in fixes.items():
    fpath = os.path.join(DIAG_DIR, fname)
    with open(fpath, encoding='utf-8') as f:
        content = f.read()
    if old_vb not in content:
        print(f'SKIP {fname}: old viewBox not found')
        continue
    content = content.replace(old_vb, new_vb)
    with open(fpath, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f'Fixed {fname}: {old_vb} -> {new_vb}')
