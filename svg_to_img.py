# -*- coding: utf-8 -*-
"""
Converts all inline SVG blocks in TheoryLesson.content to <img> files.
Saves SVGs to media/diagrams/ and replaces content with <img src="/media/diagrams/...">.
"""
import os, sys, io, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'algorithm_site.settings')
import django; django.setup()
from works.models import TheoryLesson

DIAG_DIR = os.path.join('D:\\', 'ОАИП', 'media', 'diagrams')
os.makedirs(DIAG_DIR, exist_ok=True)

# Match the wrapper div that wraps each SVG diagram
DIV_PATTERN = re.compile(
    r'<div style="overflow-x:auto;margin:1\.2rem 0">'
    r'(<svg[\s\S]*?</svg>)'
    r'</div>',
    re.DOTALL
)

total_lessons = 0
total_svgs = 0

for lesson in TheoryLesson.objects.all().order_by('id'):
    content = lesson.content
    matches = list(DIV_PATTERN.finditer(content))
    if not matches:
        continue

    new_content = content
    offset = 0  # track shift as we replace

    for idx, m in enumerate(matches):
        svg_inner = m.group(1)  # just the <svg>...</svg>

        # Save SVG file
        filename = f'diag_{lesson.id}_{idx}.svg'
        filepath = os.path.join(DIAG_DIR, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n')
            f.write(svg_inner)

        # Build img tag
        img = (f'<img src="/media/diagrams/{filename}" '
               f'alt="diagram" '
               f'style="max-width:100%;height:auto;display:block;margin:1.2rem auto">')

        # Replace in content (accounting for offset)
        start = m.start() + offset
        end = m.end() + offset
        new_content = new_content[:start] + img + new_content[end:]
        offset += len(img) - (m.end() - m.start())

        total_svgs += 1

    lesson.content = new_content
    lesson.save()
    print(f'[OK] id={lesson.id:4d}  {len(matches)} svg  {lesson.title!r}')
    total_lessons += 1

print(f'\nГотово: {total_lessons} уроков, {total_svgs} SVG -> img файлов')
print(f'Файлы: {DIAG_DIR}')
