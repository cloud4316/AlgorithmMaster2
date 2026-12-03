"""Диаграммы IDEF0 (AS IS и TO BE). Запуск: python docs/idef0/build_diagrams.py  (нужен matplotlib)."""
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

OUT = Path(__file__).parent
W, H = 160, 100


class Sheet:
    def __init__(self, node, title):
        self.fig, self.ax = plt.subplots(figsize=(16, 10), dpi=150)
        self.ax.set_xlim(0, W)
        self.ax.set_ylim(0, H)
        self.ax.axis('off')
        self.fig.subplots_adjust(0, 0, 1, 1)
        self.ax.add_patch(Rectangle((1, 1), W - 2, H - 2, fill=False, lw=0.8))
        self.ax.plot([1, W - 1], [6, 6], color='black', lw=0.8)
        self.text(3, 3.5, f'Узел: {node}', ha='left')
        self.text(W / 2, 3.5, title, ha='center')

    def text(self, x, y, s, ha='center', va='center', size=9.5, **kw):
        self.ax.text(x, y, s, ha=ha, va=va, fontsize=size, linespacing=1.25, **kw)

    def box(self, x, y, w, h, name, num, size=11):
        self.ax.add_patch(Rectangle((x, y), w, h, facecolor='white', edgecolor='black', lw=1.8, zorder=3))
        self.text(x + w / 2, y + h / 2 + 0.8, name, size=size, fontweight='bold', zorder=4)
        self.text(x + w - 1, y + 1.6, num, ha='right', size=9, zorder=4)

    def arrow(self, *pts):
        for (x1, y1), (x2, y2) in zip(pts[:-2], pts[1:-1]):
            self.ax.plot([x1, x2], [y1, y2], color='black', lw=1.1)
        self.ax.annotate('', xy=pts[-1], xytext=pts[-2], zorder=2,
                         arrowprops=dict(arrowstyle='-|>', color='black', lw=1.1, shrinkA=0, shrinkB=0))

    def save(self, name):
        for ext in ('png', 'svg'):
            self.fig.savefig(OUT / f'{name}.{ext}')
        plt.close(self.fig)


def context(name, title, activity, inputs, controls, outputs, mechanisms):
    s = Sheet('A-0', title)
    bx, by, bw, bh = 48, 36, 64, 32
    s.box(bx, by, bw, bh, activity, 'A0', size=13)
    for i, t in enumerate(controls):
        x = bx + bw * (i + 0.5) / len(controls)
        lx = W * (i + 0.5) / len(controls)
        s.text(lx, 93, t)
        s.arrow((lx, 89), (lx, 80 - 2 * (i % 2)), (x, 80 - 2 * (i % 2)), (x, by + bh))
    for i, t in enumerate(mechanisms):
        x = bx + bw * (i + 0.5) / len(mechanisms)
        lx = W * (i + 0.5) / len(mechanisms)
        s.text(lx, 11, t)
        s.arrow((lx, 15), (lx, 25 + 2 * (i % 2)), (x, 25 + 2 * (i % 2)), (x, by))
    for items, x1, x2, tx, ha in ((inputs, 1, bx, 3, 'left'), (outputs, bx + bw, W - 1, W - 3, 'right')):
        for i, t in enumerate(items):
            y = by + bh * (len(items) - i - 0.5) / len(items)
            s.arrow((x1, y), (x2, y))
            s.text(tx, y + 0.8, t, ha=ha, va='bottom')
    s.save(name)


def decomposition(name, title, blocks, inputs, controls, mechanisms, links, outputs, feedback,
                  bw, bh, x0, dx, y0, dy):
    s = Sheet('A0', title)
    boxes = [(x0 + i * dx, y0 - i * dy) for i in range(len(blocks))]
    for i, ((x, y), label) in enumerate(zip(boxes, blocks)):
        s.box(x, y, bw, bh, label, f'A{i + 1}', size=10)

    def spread(i, items):
        used = [k for k, (_, targets) in enumerate(items) if i in targets]
        return {k: boxes[i][0] + bw * (j + 1) / (len(used) + 1) for j, k in enumerate(used)}

    for items, label_y, edge_y, bus_y, step, top in (
            (controls, 95.5, 92.5, 90, -2.2, True), (mechanisms, 8.5, 11, 13, 2.2, False)):
        for k, (label, targets) in enumerate(items):
            lx = W * (k + 0.5) / len(items)
            y = bus_y + step * k
            drops = [spread(i, items)[k] for i in targets]
            s.text(lx, label_y, label)
            s.ax.plot([lx, lx], [edge_y, y], color='black', lw=1.1)
            s.ax.plot([min(drops + [lx]), max(drops + [lx])], [y, y], color='black', lw=1.1)
            for i in targets:
                x = spread(i, items)[k]
                end = boxes[i][1] + bh if top else boxes[i][1]
                s.arrow((x, y), (x, end))

    for label, i, frac in inputs:
        y = boxes[i][1] + bh * frac
        s.arrow((1, y), (boxes[i][0], y))
        s.text(2.5, y + 0.6, label, ha='left', va='bottom', size=9)

    for i, label in enumerate(links):
        (x, y), (nx, ny) = boxes[i], boxes[i + 1]
        mid = x + bw + (nx - x - bw) * 0.18
        s.arrow((x + bw, y + bh * 0.4), (mid, y + bh * 0.4), (mid, ny + bh * 0.6), (nx, ny + bh * 0.6))
        s.text(mid + 0.6, ny + bh * 0.6 + 0.6, label, ha='left', va='bottom', size=8.5, zorder=5)

    for label, i, frac in outputs:
        y = boxes[i][1] + bh * frac
        s.arrow((boxes[i][0] + bw, y), (W - 1, y))
        s.text(W - 2, y + 0.5, label, ha='right', va='bottom', size=8.5)

    label, src, dst = feedback
    (sx, sy), (tx, ty) = boxes[src], boxes[dst]
    up = ty + bh + 4
    out_x, in_x = sx + bw + 2.5, tx + bw * 0.92
    s.arrow((sx + bw, sy + bh * 0.82), (out_x, sy + bh * 0.82), (out_x, up), (in_x, up), (in_x, ty + bh))
    s.text(in_x + 1, up + 0.5, label, ha='left', va='bottom', size=9)
    s.save(name)


ACTIVITY = 'Организовать практическое\nобучение по дисциплинам\nпрограммно-технического\nпрофиля'
CONTROLS = ['Рабочие программы', 'Фонды оценочных\nсредств', 'График учебного\nпроцесса']

context('1-1_context_as_is', 'Контекстная диаграмма (модель AS IS)', ACTIVITY,
        ['Учебные материалы', 'Списки групп'], CONTROLS,
        ['Проверенные работы\nс замечаниями', 'Оценки в журнале', 'Сведения\nоб успеваемости'],
        ['Преподаватель', 'Обучающиеся', 'Вычислительная\nтехника'])

decomposition(
    '1-2_decomposition_as_is', 'Декомпозиция процесса (модель AS IS)',
    ['Выдать\nзадание', 'Выполнить\nработу', 'Проверить\nработу\nвручную', 'Учесть\nрезультат'],
    inputs=[('Учебные материалы', 0, 0.6), ('Списки групп', 3, 0.25)],
    controls=[(CONTROLS[0], [0]), (CONTROLS[1], [0, 2]), (CONTROLS[2], [0, 1, 3])],
    mechanisms=[('Преподаватель', [0, 2, 3]), ('Обучающиеся', [1]), ('Вычислительная техника', [1, 2, 3])],
    links=['задание', 'выполненная\nработа', 'результат\nпроверки'],
    outputs=[('Проверенные работы\nс замечаниями', 2, 0.15),
             ('Оценки\nв журнале', 3, 0.65), ('Сведения об\nуспеваемости', 3, 0.15)],
    feedback=('замечания на доработку', 2, 1),
    bw=21, bh=13, x0=20, dx=33, y0=64, dy=14)

decomposition(
    '2-1_decomposition_to_be', 'Декомпозиция процесса (модель TO BE)',
    ['Подготовить\nзадание\nи контрольные\nсредства', 'Выполнить\nи сдать работу\nв системе',
     'Провести\nбыструю\nзащиту', 'Проверить\nрешение\nавтоматически', 'Подтвердить\nи учесть\nрезультат'],
    inputs=[('Учебные материалы', 0, 0.6), ('Списки групп', 4, 0.2)],
    controls=[(CONTROLS[0], [0]), (CONTROLS[1], [0, 2, 3]), (CONTROLS[2], [0, 1, 4]),
              ('Требования 152-ФЗ\nо персональных данных', [1])],
    mechanisms=[('КИС «AlgorithmMaster»', [0, 1, 2, 3, 4]), ('Преподаватель', [0, 4]),
                ('Обучающиеся', [1, 2]), ('Локальная языковая\nмодель (Ollama)', [0, 3])],
    links=['задание,\nтесты,\nвопросы', 'решение', 'решение,\nответы', 'балл и\nразбор'],
    outputs=[('Проверенные\nработы с\nзамечаниями', 3, 0.15), ('Оценки\nв журнале', 4, 0.65),
             ('Аналитика\nуспеваемости', 4, 0.15)],
    feedback=('замечания на доработку', 3, 1),
    bw=18, bh=12, x0=17, dx=28, y0=68, dy=11.5)
