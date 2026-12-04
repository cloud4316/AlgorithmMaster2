# -*- coding: utf-8 -*-
"""Add xmlns to all SVG files so they render correctly via <img> tag."""
import os, re

DIAG_DIR = r'D:\ОАИП\media\diagrams'

fixed = 0
for fname in os.listdir(DIAG_DIR):
    if not fname.endswith('.svg'):
        continue
    fpath = os.path.join(DIAG_DIR, fname)
    with open(fpath, encoding='utf-8') as f:
        content = f.read()

    if 'xmlns=' in content:
        continue  # already fixed

    # Add xmlns to the <svg ...> opening tag
    new_content = re.sub(
        r'<svg\b',
        '<svg xmlns="http://www.w3.org/2000/svg"',
        content,
        count=1
    )

    with open(fpath, 'w', encoding='utf-8') as f:
        f.write(new_content)
    fixed += 1

print(f'Fixed {fixed} SVG files')
