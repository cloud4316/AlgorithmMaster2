# -*- coding: utf-8 -*-
import os, sys
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'algorithm_site.settings')
import django
django.setup()
from works.models import TheoryLesson

ARROW = ('<defs><marker id="ah" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">'
         '<path d="M0,0 L0,6 L8,3 z" fill="#64748b"/></marker></defs>')


def svg(w, h, *parts):
    inner = ''.join(str(p) for p in parts)
    return (f'<div style="overflow-x:auto;margin:1.2rem 0">'
            f'<svg viewBox="0 0 {w} {h}" style="max-width:100%;height:auto;display:block;margin:0 auto;font-family:sans-serif">'
            f'{ARROW}{inner}</svg></div>')


def rect(x, y, w, h, fill, stroke='none', rx=8, tc='#1e293b', label='', fs=13):
    lines = label.split('\n')
    lh = fs + 5
    y0 = y + h // 2 - (lh * (len(lines) - 1)) // 2
    tspans = ''.join(
        f'<tspan x="{x+w//2}" dy="{0 if i == 0 else lh}">{l}</tspan>'
        for i, l in enumerate(lines))
    r = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
    t = (f'<text x="{x+w//2}" y="{y0}" text-anchor="middle" font-size="{fs}" '
         f'fill="{tc}" dominant-baseline="middle">{tspans}</text>')
    return r + t


def txt(x, y, text, fs=11, color='#475569', anchor='middle'):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{fs}" fill="{color}">{text}</text>'


def ellipse(cx, cy, rx, ry, fill, stroke, opacity=0.6):
    return (f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="1.5" fill-opacity="{opacity}"/>')


def arr(x1, y1, x2, y2, color='#64748b', dash=False):
    d = 'stroke-dasharray="5,4"' if dash else ''
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
            f'stroke-width="1.5" marker-end="url(#ah)" {d}/>')


# ── Диаграмма множеств ───────────────────────────────────────────────────────

def diag_set():
    W = 560
    parts = [txt(W//2, 18, 'Операции над множествами (A={1,2,3}, B={3,4,5})', 13, '#1e293b')]

    # union
    parts += [txt(80, 38, 'A | B  объединение', 11, '#0369a1'),
              ellipse(60, 78, 38, 28, '#3b82f6', '#0284c7'),
              ellipse(90, 78, 38, 28, '#3b82f6', '#0284c7'),
              txt(55, 78, 'A', 11, '#fff', 'middle'), txt(95, 78, 'B', 11, '#fff', 'middle'),
              txt(75, 118, '{1,2,3,4,5}', 10, '#475569')]

    # intersection
    parts += [txt(220, 38, 'A & B  пересечение', 11, '#15803d'),
              ellipse(200, 78, 38, 28, '#e2e8f0', '#94a3b8', 0.9),
              ellipse(240, 78, 38, 28, '#e2e8f0', '#94a3b8', 0.9),
              ellipse(220, 78, 20, 28, '#22c55e', '#16a34a', 0.85),
              txt(194, 78, 'A', 11, '#334155', 'middle'), txt(246, 78, 'B', 11, '#334155', 'middle'),
              txt(220, 118, '{3}', 10, '#475569')]

    # difference
    parts += [txt(370, 38, 'A - B  разность', 11, '#991b1b'),
              ellipse(355, 78, 38, 28, '#fca5a5', '#dc2626', 0.85),
              ellipse(395, 78, 38, 28, '#e2e8f0', '#94a3b8', 0.85),
              txt(348, 78, 'A', 11, '#991b1b', 'middle'), txt(400, 78, 'B', 11, '#334155', 'middle'),
              txt(365, 118, '{1,2}', 10, '#475569')]

    # symmetric diff
    parts += [txt(490, 38, 'A ^ B  сим.разн.', 11, '#854d0e'),
              ellipse(470, 78, 38, 28, '#fde68a', '#d97706', 0.85),
              ellipse(510, 78, 38, 28, '#fde68a', '#d97706', 0.85),
              ellipse(490, 78, 20, 28, '#e2e8f0', '#94a3b8', 0.9),
              txt(463, 78, 'A', 11, '#92400e', 'middle'), txt(517, 78, 'B', 11, '#92400e', 'middle'),
              txt(490, 118, '{1,2,4,5}', 10, '#475569')]

    # properties
    props = [('Нет дубликатов', '#e0f2fe', '#0284c7', '#0369a1'),
             ('Нет порядка', '#fef9c3', '#ca8a04', '#854d0e'),
             ('O(1) in', '#dcfce7', '#16a34a', '#15803d'),
             ('frozenset — неизм.', '#ede9fe', '#7c3aed', '#4c1d95')]
    pw, px0 = 120, (W - len(props) * 126) // 2
    for idx, (lbl, f, s, tc) in enumerate(props):
        parts.append(rect(px0 + idx * 126, 136, pw, 34, f, s, label=lbl, fs=11, tc=tc, rx=5))

    return svg(W, 184, *parts)


# ── Диаграмма итератора ───────────────────────────────────────────────────────

def diag_iterator():
    return svg(540, 270,
        txt(270, 18, 'Протокол итератора в Python', 14, '#1e293b'),
        rect(20, 36, 150, 56, '#e0f2fe', '#0284c7', label='Iterable\n(list, range, str)', fs=12, tc='#0369a1', rx=7),
        arr(170, 64, 220, 64),
        txt(195, 56, 'iter()', 10, '#475569'),
        rect(220, 36, 150, 56, '#dcfce7', '#16a34a', label='Iterator\n(хранит позицию)', fs=12, tc='#15803d', rx=7),
        arr(370, 64, 420, 64),
        txt(395, 56, 'next()', 10, '#475569'),
        rect(420, 36, 100, 56, '#fef9c3', '#ca8a04', label='Значения\nпо одному', fs=12, tc='#854d0e', rx=7),
        arr(470, 92, 470, 132, '#dc2626'),
        rect(390, 132, 130, 36, '#fee2e2', '#dc2626', label='StopIteration', fs=11, tc='#991b1b', rx=5),
        rect(20, 120, 340, 56, '#fff7ed', '#ea580c',
             label='for x in iterable:\n    # Python сам вызывает iter() и next()\n    # StopIteration -> выход', fs=11, tc='#9a3412', rx=8),
        rect(20, 192, 500, 64, '#f8fafc', '#e2e8f0',
             label='class Counter:\n    def __iter__(self): self.n=0; return self\n    def __next__(self):\n        if self.n>=5: raise StopIteration\n        self.n+=1; return self.n', fs=11, tc='#334155', rx=7),
    )


# ── Патч ─────────────────────────────────────────────────────────────────────

patches = [
    (37, '<h3>Операции над множествами</h3>', diag_set),
    (56, '<h3>Протокол итератора</h3>', diag_iterator),
]

UNIQUE_MARK = 'overflow-x:auto;margin:1.2rem 0'

for lid, header, fn in patches:
    lesson = TheoryLesson.objects.get(id=lid)
    # Check: is there already an SVG block right after this specific header?
    combined = header + '\n' + UNIQUE_MARK
    if combined in lesson.content or (header in lesson.content and lesson.content.count(UNIQUE_MARK) > 0):
        # More precise: check if SVG immediately follows this header
        idx = lesson.content.find(header)
        if idx != -1:
            snippet = lesson.content[idx:idx+len(header)+100]
            if 'svg' in snippet.lower():
                print(f'[SKIP] SVG уже после заголовка id={lid}')
                continue
    lesson.content = f'\n{header}\n{fn()}\n' + lesson.content
    lesson.save()
    print(f'[OK]   id={lid} {lesson.title!r}')

print('Готово')
